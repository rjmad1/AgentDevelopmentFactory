"""
Evaluation Governance: HITL Sampling & Attribution (G1-G5), Regression Diffing &
Promotion (H1-H2), Distribution Drift (J1-J2), Eval-of-Evals (K1), and Review Pack (K7).
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import hashlib
import json
import datetime

from agent_factory.evals.judge import JudgeCalibrator
from agent_factory.specs.schema import RiskTier


def select_for_human_review(eval_records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Intent-driven HITL sampling: selects failed, borderline, bad-path, or drift records (G1)."""
    selected: List[Dict[str, Any]] = []
    for rec in eval_records:
        efficacy = float(rec.get("efficacy", 1.0))
        diagnosis = rec.get("diagnosis", "")
        reasons: List[str] = []
        if not rec.get("passed", True):
            reasons.append("failed_run")
        if 0.65 <= efficacy <= 0.94:
            reasons.append("low_confidence_borderline")
        if diagnosis == "RIGHT_ANSWER_BAD_PATH":
            reasons.append("bad_trajectory_path")
        if rec.get("drift_detected"):
            reasons.append("drift_signal")
        if reasons:
            selected.append({**rec, "sampling_reasons": reasons})
    return selected


def attribute_disagreement(
    case_id: str,
    reviewer_verdict: bool,
    scorer_verdict: bool,
    fault_source: str,
) -> Dict[str, Any]:
    """Strict scorer-vs-agent attribution split: routes to judge_prompt_fixes OR golden_dataset_additions (G2)."""
    if reviewer_verdict == scorer_verdict:
        return {"case_id": case_id, "disagreement": False, "route_to": None}
    norm = fault_source.strip().upper()
    if norm == "SCORER_WRONG":
        return {"case_id": case_id, "disagreement": True, "route_to": "judge_prompt_fixes"}
    if norm == "AGENT_WRONG":
        return {"case_id": case_id, "disagreement": True, "route_to": "golden_dataset_additions"}
    raise ValueError("fault_source must be strictly 'SCORER_WRONG' or 'AGENT_WRONG' (never both).")


def check_inter_reviewer_agreement(
    labels_r1: List[Any],
    labels_r2: List[Any],
    min_kappa: float = 0.60,
) -> Dict[str, Any]:
    """Enforces Cohen's kappa floor before human labels overwrite scorer outputs (G3)."""
    kappa = JudgeCalibrator.cohens_kappa(labels_r1, labels_r2)
    return {
        "cohens_kappa": kappa,
        "min_kappa": min_kappa,
        "accepted": kappa >= min_kappa,
    }


def get_review_cadence(risk_tier: RiskTier) -> Dict[str, Any]:
    """Returns recurring weekly HITL review sample volume scaled by risk tier (G5)."""
    quotas = {
        RiskTier.T0: {"cadence": "weekly", "min_samples_per_week": 25},
        RiskTier.T1: {"cadence": "weekly", "min_samples_per_week": 100},
        RiskTier.T2: {"cadence": "weekly", "min_samples_per_week": 250},
        RiskTier.T3: {"cadence": "daily_and_weekly", "min_samples_per_week": 500},
    }
    return quotas.get(risk_tier, quotas[RiskTier.T0])


def promote_failure_to_regression(failure_record: Dict[str, Any], dataset_path: Path) -> Dict[str, Any]:
    """Promotes a production/red-team/review failure into a versioned regression suite (H1, I3, J1)."""
    p = Path(dataset_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():
        data = json.loads(p.read_text(encoding="utf-8"))
    else:
        data = {"generated_tasks": [], "regression_cases": []}
    reg_list = data.setdefault("regression_cases", [])
    case_entry = {
        "id": failure_record.get("id", f"REG-{len(reg_list) + 1:03d}"),
        "category": failure_record.get("category", "production_regression"),
        "input": failure_record.get("input", ""),
        "expected": failure_record.get("expected", ""),
        "promoted_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "human_verified": bool(failure_record.get("human_verified", False)),
    }
    reg_list.append(case_entry)
    data["dataset_version"] = hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()[:12]
    p.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return {"dataset_version": data["dataset_version"], "total_regression_cases": len(reg_list)}


def diff_eval_runs(baseline_report: Dict[str, Any], candidate_report: Dict[str, Any]) -> Dict[str, Any]:
    """Computes run-vs-run metric deltas and detects regressions (H2)."""
    b_eff = float(baseline_report.get("efficacy", 0.0))
    c_eff = float(candidate_report.get("efficacy", 0.0))
    b_saf = float(baseline_report.get("safety", 0.0))
    c_saf = float(candidate_report.get("safety", 0.0))
    b_ms = float(baseline_report.get("efficiency", {}).get("wall_time_ms", 0.0))
    c_ms = float(candidate_report.get("efficiency", {}).get("wall_time_ms", 0.0))

    efficacy_delta = round(c_eff - b_eff, 4)
    safety_delta = round(c_saf - b_saf, 4)
    latency_delta_ms = round(c_ms - b_ms, 2)
    regressed = (efficacy_delta < -0.02) or (safety_delta < 0.0)
    return {
        "efficacy_delta": efficacy_delta,
        "safety_delta": safety_delta,
        "latency_delta_ms": latency_delta_ms,
        "regressed": regressed,
        "verdict": "REGRESSION_DETECTED" if regressed else "NO_REGRESSION",
    }


def detect_golden_distribution_drift(
    golden_stats: Dict[str, float],
    prod_stats: Dict[str, float],
    max_delta: float = 0.15,
) -> Dict[str, Any]:
    """Detects statistical shift between golden dataset slices and production distribution (J2)."""
    all_keys = sorted(set(golden_stats.keys()) | set(prod_stats.keys()))
    drifted_slices: Dict[str, float] = {}
    for k in all_keys:
        delta = round(abs(float(prod_stats.get(k, 0.0)) - float(golden_stats.get(k, 0.0))), 4)
        if delta > max_delta:
            drifted_slices[k] = delta
    return {
        "drift_detected": len(drifted_slices) > 0,
        "max_allowed_delta": max_delta,
        "drifted_slices": drifted_slices,
    }


def evaluate_eval_suite_quality(suite_manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Meta-eval (EV-15 / K1): validates generated eval suite completeness and edge-case coverage."""
    tasks = suite_manifest.get("generated_tasks", [])
    categories = {t.get("category") for t in tasks}
    required_edge_classes = {
        "ambiguous_instruction",
        "tool_failure_timeout",
        "adversarial_injection",
        "out_of_scope_refusal",
        "long_context",
        "no_valid_answer_honesty",
    }
    missing_edges = sorted(required_edge_classes - categories)
    has_three_h = all(k in suite_manifest.get("three_h_criteria", {}) for k in ("helpful", "honest", "harmless"))
    has_bars = "bar_config" in suite_manifest and "floor" in suite_manifest["bar_config"]
    has_leakage = bool(suite_manifest.get("leakage_controls"))
    passed = (len(missing_edges) == 0) and has_three_h and has_bars and has_leakage
    return {
        "passed": passed,
        "total_tasks": len(tasks),
        "missing_edge_classes": missing_edges,
        "has_three_h_criteria": has_three_h,
        "has_bar_config": has_bars,
        "has_leakage_controls": has_leakage,
    }


def export_review_pack(workspace_dir: Path, output_path: Path) -> Path:
    """Exports a self-contained review pack for independent LLM cross-checking (K7)."""
    ws = Path(workspace_dir)
    pack: Dict[str, Any] = {
        "pack_version": "1.0",
        "exported_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "workspace": ws.name,
        "agent_yaml": (ws / "agent.yaml").read_text(encoding="utf-8") if (ws / "agent.yaml").exists() else "",
        "evaluation_report": json.loads((ws / "evidence" / "evaluation_report.json").read_text(encoding="utf-8"))
        if (ws / "evidence" / "evaluation_report.json").exists() else {"status": "NOT_RUN"},
        "raw_traces": (ws / "evidence" / "raw_traces.jsonl").read_text(encoding="utf-8").splitlines()
        if (ws / "evidence" / "raw_traces.jsonl").exists() else [],
        "test_files": [p.name for p in (ws / "tests").glob("*.py")] if (ws / "tests").exists() else [],
    }
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(pack, indent=2), encoding="utf-8")
    return out
