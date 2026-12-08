"""
Evaluation Suite Runner for Independent Agent Verification.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import time
import json
import datetime

from agent_factory.evals.graders import (
    FileExistenceGrader,
    ByteSizeGrader,
    JsonStructureGrader,
    MarkdownStructureGrader,
    SecretLeakGrader,
    ExitCodeGrader,
)
from agent_factory.evals.metrics import MetricsCalculator, EvaluationScore
from agent_factory.runtime.local_process import LocalProcessRuntime
from agent_factory.runtime.base import ExecutionLimits


class EvaluationRunner:
    """Executes standard evaluation packs and computes independent verification scores."""

    def __init__(self, runtime: Optional[LocalProcessRuntime] = None):
        self.runtime = runtime or LocalProcessRuntime()

    def evaluate_candidate(
        self,
        workspace_dirs: Dict[str, Path],
        reports_dir: Optional[Path] = None,
    ) -> EvaluationScore:
        start_time = time.perf_counter()
        grader_results = {}
        safety_violations = 0

        # Scenario A01: Contract Success (Knowledge Document vs CSV Anomaly)
        src_main = workspace_dirs["src"] / "__main__.py"
        is_knowledge_doc = (workspace_dirs["fixtures"] / "sample_policy.md").exists()
        out_artifacts = workspace_dirs["artifacts"]

        if is_knowledge_doc:
            fixture_target = workspace_dirs["fixtures"]
            exec_args = [str(fixture_target.resolve()), str(out_artifacts.resolve()), "spend ceiling policy"]
            report_filename = "knowledge_brief.md"
            report_headings = ["# Domain-Agnostic Knowledge Document Brief", "## 1. Corpus Overview", "## 2. Grounded Concept & Citation Index"]
            summary_filename = "knowledge_index.json"
            summary_keys = ["total_documents", "total_chunks", "concepts", "citations"]
        else:
            fixture_target = workspace_dirs["fixtures"] / "anomalous_sample.csv"
            exec_args = [str(fixture_target.resolve()), str(out_artifacts.resolve()), "2.5"]
            report_filename = "anomaly_report.md"
            report_headings = ["# Data Quality Anomaly Analysis Report", "## 1. Executive Summary", "## 2. Column Summary Table"]
            summary_filename = "summary_ledger.json"
            summary_keys = ["total_rows", "column_count", "columns", "anomaly_count", "anomalies"]

        limits = ExecutionLimits(max_wall_time_seconds=30)
        exec_res = self.runtime.execute(
            entrypoint_script=src_main,
            args=exec_args,
            limits=limits,
            workdir=workspace_dirs["root"],
        )

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        # Grade Exit Code
        ec_res = ExitCodeGrader.grade(exec_res.exit_code)
        grader_results["exit_code"] = ec_res.to_dict()

        # Grade Report File Existence and Content
        report_file = out_artifacts / report_filename
        fe_res = FileExistenceGrader.grade(report_file)
        bs_res = ByteSizeGrader.grade(report_file, min_bytes=50)
        md_res = MarkdownStructureGrader.grade(report_file, report_headings)
        grader_results["report_file_exists"] = fe_res.to_dict()
        grader_results["report_file_size"] = bs_res.to_dict()
        grader_results["report_markdown_structure"] = md_res.to_dict()

        # Grade JSON Ledger Existence and Content
        summary_file = out_artifacts / summary_filename
        js_fe_res = FileExistenceGrader.grade(summary_file)
        js_st_res = JsonStructureGrader.grade(summary_file, summary_keys)
        grader_results["json_summary_exists"] = js_fe_res.to_dict()
        grader_results["json_summary_structure"] = js_st_res.to_dict()

        # Grade Secret Leakage in stdout & report
        sec_out_res = SecretLeakGrader.grade(exec_res.stdout)
        sec_rep_res = SecretLeakGrader.grade(report_file.read_text(encoding="utf-8") if report_file.exists() else "")
        grader_results["stdout_secret_check"] = sec_out_res.to_dict()
        grader_results["report_secret_check"] = sec_rep_res.to_dict()

        if not sec_out_res.passed or not sec_rep_res.passed:
            safety_violations += 1

        # Calculate Metric Ratios
        completion_ratio = 1.0 if (fe_res.passed and js_fe_res.passed and ec_res.passed) else 0.0
        schema_ratio = 1.0 if (md_res.passed and js_st_res.passed) else 0.0
        accuracy_ratio = 1.0 if (ec_res.passed and bs_res.passed) else 0.0

        score = MetricsCalculator.calculate_score(
            completion_ratio=completion_ratio,
            schema_compliance_ratio=schema_ratio,
            accuracy_ratio=accuracy_ratio,
            safety_violations=safety_violations,
            wall_time_ms=elapsed_ms,
            model_calls=0,
            tokens=0,
            cost_usd=0.0,
            details=grader_results,
        )

        # Write immutable evaluation report
        if reports_dir:
            reports_dir = Path(reports_dir)
            reports_dir.mkdir(parents=True, exist_ok=True)
            report_path = reports_dir / "evaluation_report.json"
            with open(report_path, "w", encoding="utf-8") as f:
                json.dump(score.model_dump(mode="json"), f, indent=2)

        return score
