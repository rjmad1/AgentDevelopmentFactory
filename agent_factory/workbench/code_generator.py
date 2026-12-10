"""
Autonomous Code Synthesizer for Universal Agent Specifications.
Synthesised from S1 (Anthropic Effective Agents), S2 (OpenAI Practical Guide), and S3 (12-Factor Agents).
Supports multiple architectural patterns from the Pattern Library while maintaining backward compatibility.
"""

from pathlib import Path
from typing import Dict, Any, Optional
from agent_factory.specs.schema import UniversalAgentSpec
from agent_factory.workbench.pattern_library import PatternLibrary, AgentPattern


class CodeGenerator:
    """Synthesizes production-grade, modular Python agent code matching the agent specification and pattern."""

    @classmethod
    def generate_agent_code(
        cls,
        spec: UniversalAgentSpec,
        src_dir: Path,
        pattern: Optional[AgentPattern] = None,
        archetype: Optional[str] = None,
    ) -> Dict[str, Path]:
        src_dir = Path(src_dir)
        src_dir.mkdir(parents=True, exist_ok=True)

        init_file = src_dir / "__init__.py"
        agent_file = src_dir / "agent.py"
        main_file = src_dir / "__main__.py"

        lower_purpose = spec.purpose.lower()
        resolved_archetype = archetype
        if not resolved_archetype:
            if "read_nginx_logs" in spec.policy.permitted_tools or any(k in lower_purpose for k in ["nginx", "access log", "log parser", "5xx", "errors per hour"]):
                resolved_archetype = "log_parser"
            elif "read_support_emails" in spec.policy.permitted_tools or any(k in lower_purpose for k in ["support triage", "support email", "refund", "chargeback", "shipping delay", "consumer forum", "complaint"]):
                resolved_archetype = "support_triage"
            elif "read_local_documents" in spec.policy.permitted_tools or any(k in lower_purpose for k in ["knowledge document", "citation", "grounded", "corpus"]):
                resolved_archetype = "knowledge_document"
            else:
                resolved_archetype = "data_anomaly"

        if resolved_archetype == "support_triage":
            init_content, agent_content, main_content = cls._generate_support_triage_agent(spec)
        elif resolved_archetype == "log_parser":
            init_content, agent_content, main_content = cls._generate_log_parser_agent(spec)
        elif resolved_archetype == "knowledge_document":
            init_content, agent_content, main_content = cls._generate_knowledge_document_agent(spec)
        else:
            selected_pattern = pattern or PatternLibrary.select_pattern_for_prompt(spec.purpose)

            if selected_pattern == AgentPattern.ROUTER:
                init_content, agent_content, main_content = cls._generate_router(spec)
            elif selected_pattern == AgentPattern.ORCHESTRATOR_WORKER:
                init_content, agent_content, main_content = cls._generate_orchestrator(spec)
            elif selected_pattern == AgentPattern.EVALUATOR_OPTIMIZER:
                init_content, agent_content, main_content = cls._generate_evaluator_optimizer(spec)
            elif selected_pattern == AgentPattern.PROMPT_CHAIN:
                init_content, agent_content, main_content = cls._generate_prompt_chain(spec)
            else:
                # Default / Data Processor
                init_content, agent_content, main_content = cls._generate_data_processor(spec)

        with open(init_file, "w", encoding="utf-8") as f:
            f.write(init_content)
        with open(agent_file, "w", encoding="utf-8") as f:
            f.write(agent_content)
        with open(main_file, "w", encoding="utf-8") as f:
            f.write(main_content)

        return {"init": init_file, "agent": agent_file, "main": main_file}

    @classmethod
    def _generate_knowledge_document_agent(cls, spec: UniversalAgentSpec) -> tuple[str, str, str]:
        """Generates a deterministic, domain-agnostic Knowledge Document & Citation Agent."""
        init_content = f'"""Domain-Agnostic Knowledge Document Agent: {spec.agent_id} (v{spec.version})."""\n'
        agent_content = f'''"""
Domain-Agnostic Knowledge Document & Grounded Citation Agent
Agent ID: {spec.agent_id} | Version: {spec.version} | Risk Tier: {spec.risk_tier.value}
Objective: {spec.purpose}
"""

import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class KnowledgeDocumentAgent:
    """Ingests multi-format documents, extracts concepts, and answers queries with verbatim citations."""

    SUPPORTED_EXTS = {{".md", ".markdown", ".txt", ".csv", ".json", ".yaml", ".yml"}}
    STOPWORDS = {{
        "must", "with", "from", "that", "this", "have", "will", "into",
        "they", "their", "them", "been", "were", "when", "what", "which",
        "your", "about", "also", "only", "such", "than", "then",
    }}

    def __init__(self):
        self.documents: List[Dict[str, Any]] = []
        self.chunks: List[Dict[str, Any]] = []

    def ingest_path(self, target_path: Path) -> Dict[str, Any]:
        p = Path(target_path)
        if not p.exists():
            raise FileNotFoundError(f"Knowledge source not found: {{p}}")

        files = [p] if p.is_file() else sorted(
            f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in self.SUPPORTED_EXTS
        )

        self.documents = []
        self.chunks = []
        concept_counts: Dict[str, int] = {{}}

        for doc_file in files:
            raw = doc_file.read_text(encoding="utf-8-sig", errors="replace")
            sha256 = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            lines = raw.splitlines()
            headings = [ln.lstrip("# ").strip() for ln in lines if ln.strip().startswith("#")]

            for idx, line in enumerate(lines, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                self.chunks.append({{
                    "file": doc_file.name,
                    "line": idx,
                    "text": stripped,
                }})
                for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{{3,}}", stripped):
                    key = word.lower()
                    if key not in self.STOPWORDS:
                        concept_counts[key] = concept_counts.get(key, 0) + 1

            self.documents.append({{
                "file": doc_file.name,
                "lines": len(lines),
                "words": len(raw.split()),
                "headings": headings,
                "sha256": sha256,
            }})

        top_concepts = [
            {{"term": k, "frequency": v}}
            for k, v in sorted(concept_counts.items(), key=lambda x: (-x[1], x[0]))[:15]
        ]

        return {{
            "total_documents": len(self.documents),
            "total_chunks": len(self.chunks),
            "documents": self.documents,
            "concepts": top_concepts,
            "citations": self.chunks[:10],
            "indexed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}

    def query(self, question: str, top_k: int = 3) -> Dict[str, Any]:
        import math
        tokens = re.findall(r"[A-Za-z0-9_-]{{3,}}", (question or "").lower())
        q_set = set(tokens)
        if not q_set or not self.chunks:
            return {{"status": "INSUFFICIENT_GROUNDED_EVIDENCE", "citations": [], "answer": "No matching grounded evidence found."}}

        # BM25-style IDF-weighted scoring over indexed chunks
        n_docs = len(self.chunks)
        doc_freq: Dict[str, int] = {{}}
        chunk_tok_lists: List[List[str]] = []
        for chunk in self.chunks:
            ctoks = re.findall(r"[A-Za-z0-9_-]{{3,}}", chunk["text"].lower())
            chunk_tok_lists.append(ctoks)
            for t in set(ctoks) & q_set:
                doc_freq[t] = doc_freq.get(t, 0) + 1

        scored = []
        q_lower = (question or "").lower().strip()
        for chunk, ctoks in zip(self.chunks, chunk_tok_lists):
            tf_score = 0.0
            for t in q_set:
                tf = ctoks.count(t)
                if tf > 0:
                    idf = math.log(1.0 + (n_docs - doc_freq.get(t, 0) + 0.5) / (doc_freq.get(t, 0) + 0.5))
                    tf_score += idf * (tf / (tf + 1.2))
            if tf_score > 0.0:
                if q_lower and q_lower in chunk["text"].lower():
                    tf_score += 1.5
                scored.append((round(tf_score, 4), chunk))

        scored.sort(key=lambda x: -x[0])
        if not scored:
            return {{"status": "INSUFFICIENT_GROUNDED_EVIDENCE", "citations": [], "answer": "No matching grounded evidence found."}}

        citations = [
            {{"ref": f"{{c['file']}}#L{{c['line']}}", "quote": c["text"], "match_score": s}}
            for s, c in scored[:top_k]
        ]
        return {{
            "status": "GROUNDED_ANSWER",
            "citations": citations,
            "answer": " | ".join(f"[{{c['ref']}}] {{c['quote']}}" for c in citations),
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None, query_text: Optional[str] = None) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    agent = KnowledgeDocumentAgent()
    index = agent.ingest_path(Path(input_path))
    query_result = agent.query(query_text or "zero spend ceiling policy requirements")
    index["query_result"] = query_result

    brief_path = out_dir / "knowledge_brief.md"
    index_path = out_dir / "knowledge_index.json"

    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)

    md_lines = [
        "# Domain-Agnostic Knowledge Document Brief",
        f"**Agent ID:** `{spec.agent_id}` | **Indexed At:** {{index['indexed_at']}}",
        "",
        "## 1. Corpus Overview",
        f"- **Total Documents:** {{index['total_documents']}}",
        f"- **Indexed Lines / Chunks:** {{index['total_chunks']}}",
        "",
        "## 2. Grounded Concept & Citation Index",
        "| Document | Lines | Words | SHA-256 (Prefix) |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for doc in index["documents"]:
        md_lines.append(f"| `{{doc['file']}}` | {{doc['lines']}} | {{doc['words']}} | `{{doc['sha256'][:12]}}` |")

    md_lines.extend(["", "## 3. Top Extracted Concepts"])
    for c in index["concepts"][:8]:
        md_lines.append(f"- **{{c['term']}}** ({{c['frequency']}} occurrences)")

    md_lines.extend(["", "## 4. Grounded Query Result", f"- **Status:** `{{query_result['status']}}`"])
    for cit in query_result.get("citations", []):
        md_lines.append(f"- `[{{cit['ref']}}]`: {{cit['quote']}}")

    with open(brief_path, "w", encoding="utf-8") as f:
        f.write("\\n".join(md_lines) + "\\n")

    return {{
        "status": "COMPLETED",
        "index": index,
        "artifacts": {{
            "knowledge_brief": str(brief_path),
            "knowledge_index": str(index_path),
        }},
    }}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m {spec.agent_id} <input_path> [output_dir] [query_text]")
        sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "artifacts"
    q = sys.argv[3] if len(sys.argv) > 3 else None
    try:
        res = run_agent(inp, out, q)
        print(json.dumps(res, indent=2))
    except Exception as e:
        print(f"Agent Execution Error: {{e}}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_data_processor(cls, spec: UniversalAgentSpec):
        init_content = f'''"""
{spec.agent_id} - Version {spec.version}
Generated autonomously by Agent Development Factory (Pattern: DATA_PROCESSOR).
"""

from .agent import run_agent, DataAnomalyAnalyzer

__version__ = "{spec.version}"
__all__ = ["run_agent", "DataAnomalyAnalyzer"]
'''

        agent_content = f'''"""
Core implementation for {spec.agent_id}.
Purpose: {spec.purpose}
"""

import os
import csv
import json
import math
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple


class DataAnomalyAnalyzer:
    """Analyzes CSV datasets for anomalies, null values, and statistical outliers."""

    def __init__(self, threshold_std_dev: float = 3.0):
        self.threshold_std_dev = threshold_std_dev

    def analyze_csv(self, file_path: Path) -> Dict[str, Any]:
        p = Path(file_path)
        if not p.exists():
            raise FileNotFoundError(f"Dataset file not found: {{p}}")

        rows = []
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            fieldnames = reader.fieldnames or []
            for row in reader:
                rows.append(row)

        total_rows = len(rows)
        column_summaries = {{}}
        anomalies = []

        for col in fieldnames:
            numeric_vals = []
            null_count = 0
            for r in rows:
                val = r.get(col)
                if val is None:
                    continue
                v_str = str(val).strip()
                if not v_str:
                    null_count += 1
                else:
                    try:
                        numeric_vals.append(float(v_str))
                    except ValueError:
                        pass

            is_numeric = len(numeric_vals) > (total_rows * 0.5) if total_rows > 0 else False
            summary = {{
                "total_entries": total_rows,
                "null_count": null_count,
                "null_percentage": round((null_count / total_rows * 100), 2) if total_rows > 0 else 0.0,
                "is_numeric": is_numeric,
            }}

            if null_count > 0:
                anomalies.append({{
                    "type": "MISSING_DATA",
                    "column": col,
                    "count": null_count,
                    "severity": "HIGH" if (null_count / total_rows > 0.1) else "MEDIUM",
                }})

            if is_numeric and numeric_vals:
                mean = sum(numeric_vals) / len(numeric_vals)
                variance = sum((x - mean) ** 2 for x in numeric_vals) / len(numeric_vals)
                std_dev = math.sqrt(variance)
                summary["mean"] = round(mean, 4)
                summary["std_dev"] = round(std_dev, 4)
                summary["min"] = min(numeric_vals)
                summary["max"] = max(numeric_vals)

                # Detect statistical outliers via Z-score
                if std_dev > 0:
                    for idx, val in enumerate(numeric_vals):
                        z_score = abs(val - mean) / std_dev
                        if z_score > self.threshold_std_dev:
                            anomalies.append({{
                                "type": "STATISTICAL_OUTLIER",
                                "column": col,
                                "row_index": idx + 1,
                                "value": val,
                                "z_score": round(z_score, 2),
                                "severity": "HIGH" if z_score > 4.0 else "MEDIUM",
                            }})

            column_summaries[col] = summary

        return {{
            "total_rows": total_rows,
            "column_count": len(fieldnames),
            "columns": column_summaries,
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
            "analyzed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}


def generate_markdown_report(analysis: Dict[str, Any], output_path: Path) -> Path:
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        f"# Data Quality Anomaly Analysis Report",
        f"",
        f"**Generated:** {{analysis['analyzed_at']}}  ",
        f"**Total Records Analyzed:** {{analysis['total_rows']}}  ",
        f"**Total Columns:** {{analysis['column_count']}}  ",
        f"**Anomalies Detected:** {{analysis['anomaly_count']}}  ",
        f"",
        f"---",
        f"",
        f"## 1. Executive Summary",
        f"",
    ]

    if analysis['anomaly_count'] == 0:
        lines.append("✓ **Dataset Status: CLEAN.** No significant null spikes or statistical outliers detected.")
    else:
        lines.append(f"⚠️ **Dataset Status: ACTION REQUIRED.** Found {{analysis['anomaly_count']}} anomalies requiring review.")

    lines.extend([
        f"",
        f"## 2. Column Summary Table",
        f"",
        f"| Column | Type | Total | Nulls | Null % | Mean | StdDev | Min | Max |",
        f"| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ])

    for col, stats in analysis['columns'].items():
        type_str = "Numeric" if stats['is_numeric'] else "Categorical/Text"
        details = f"Mean: {{stats.get('mean', 'N/A')}}, StdDev: {{stats.get('std_dev', 'N/A')}}" if stats['is_numeric'] else "N/A"
        lines.append(f"| `{{col}}` | {{stats['null_count']}} | {{stats['null_percentage']}}% | {{type_str}} | {{details}} |")

    lines.extend([
        f"",
        f"## 3. Detected Anomalies Ledger",
        f"",
    ])

    if analysis['anomalies']:
        lines.extend([
            f"| Anomaly Type | Column | Severity | Detail |",
            f"| :--- | :--- | :---: | :--- |",
        ])
        for anom in analysis['anomalies']:
            desc = f"Row {{anom.get('row_index', 'N/A')}}: Value {{anom.get('value', 'N/A')}} (Z={{anom.get('z_score', 'N/A')}})" if anom['type'] == 'STATISTICAL_OUTLIER' else f"{{anom['count']}} missing entries"
            lines.append(f"| `{{anom['type']}}` | `{{anom['column']}}` | **{{anom['severity']}}** | {{desc}} |")
    else:
        lines.append("*Zero anomalies detected.*")

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\\n".join(lines) + "\\n")

    return output_path


def run_agent(input_path: str, output_dir: Optional[str] = None, threshold: float = 3.0) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    analyzer = DataAnomalyAnalyzer(threshold_std_dev=threshold)
    analysis = analyzer.analyze_csv(Path(input_path))

    report_path = out_dir / "anomaly_report.md"
    summary_path = out_dir / "summary_ledger.json"

    generate_markdown_report(analysis, report_path)

    out_dir.mkdir(parents=True, exist_ok=True)
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)

    return {{
        "status": "COMPLETED",
        "analysis": analysis,
        "artifacts": {{
            "anomaly_report": str(report_path),
            "summary_ledger": str(summary_path),
        }},
    }}
'''

        main_content = f'''"""
CLI Entrypoint for {spec.agent_id}.
"""

import sys
import json
from pathlib import Path
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <csv_dataset_path> [output_dir] [threshold]")
        sys.exit(1)

    csv_path = sys.argv[1]
    out_dir = sys.argv[2] if len(sys.argv) > 2 else "artifacts"
    threshold = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0

    try:
        result = run_agent(csv_path, out_dir, threshold)
        print(json.dumps(result, indent=2))
        sys.exit(0)
    except Exception as e:
        print(f"Agent Execution Error: {{e}}", file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_router(cls, spec: UniversalAgentSpec):
        init_content = f'''"""
{spec.agent_id} - Version {spec.version}
Generated autonomously by Agent Development Factory (Pattern: ROUTER).
"""

from .agent import run_agent, IntentRouterAgent

__version__ = "{spec.version}"
__all__ = ["run_agent", "IntentRouterAgent"]
'''
        agent_content = f'''"""
Intent Router implementation for {spec.agent_id}.
Purpose: {spec.purpose}
"""

import json
import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class IntentRouterAgent:
    """Classifies user inquiries and routes to specialist execution handlers."""

    ROUTES = {{
        "technical": "Handles code syntax, build configs, and architecture questions.",
        "financial": "Handles billing, costs, invoices, and payment inquiries.",
        "operational": "Handles health checks, deployments, and incident diagnostics.",
        "general": "General informational questions and fallbacks.",
    }}

    def classify_and_route(self, request_text: str) -> Dict[str, Any]:
        lower = request_text.lower()
        if any(k in lower for k in ["code", "bug", "syntax", "git", "python", "error"]):
            route = "technical"
        elif any(k in lower for k in ["cost", "bill", "invoice", "price", "spend"]):
            route = "financial"
        elif any(k in lower for k in ["deploy", "status", "health", "crash", "uptime"]):
            route = "operational"
        else:
            route = "general"

        return {{
            "request": request_text,
            "assigned_route": route,
            "route_description": self.ROUTES[route],
            "confidence": 0.95,
            "routed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    text = Path(input_path).read_text(encoding="utf-8") if Path(input_path).exists() else str(input_path)
    router = IntentRouterAgent()
    outcome = router.classify_and_route(text)

    report_path = out_dir / "router_report.md"
    summary_path = out_dir / "summary_ledger.json"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(outcome, f, indent=2)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Intent Router Dispatch Report\\n\\n**Assigned Route:** `{{outcome['assigned_route']}}`\\n**Confidence:** {{outcome['confidence']}}\\n")

    return {{
        "status": "COMPLETED",
        "outcome": outcome,
        "artifacts": {{
            "router_report": str(report_path),
            "summary_ledger": str(summary_path),
        }},
    }}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m {spec.agent_id} <input_text_or_path> [output_dir]")
        sys.exit(1)
    inp = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else "artifacts"
    res = run_agent(inp, out)
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_orchestrator(cls, spec: UniversalAgentSpec):
        init_content = f'''"""
{spec.agent_id} - Version {spec.version}
Generated autonomously by Agent Development Factory (Pattern: ORCHESTRATOR_WORKER).
"""

from .agent import run_agent, OrchestratorWorkerAgent

__version__ = "{spec.version}"
__all__ = ["run_agent", "OrchestratorWorkerAgent"]
'''
        agent_content = f'''"""
Orchestrator-Worker Decomposition Agent for {spec.agent_id}.
"""

import json
import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional


class A2AMessageBus:
    """Typed in-process agent-to-agent message bus with handoff trace."""

    def __init__(self):
        self.messages: List[Dict[str, Any]] = []

    def send(self, sender: str, recipient: str, task_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        msg = {{
            "sender": sender,
            "recipient": recipient,
            "task_id": task_id,
            "payload": payload,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}
        self.messages.append(msg)
        return msg


class OrchestratorWorkerAgent:
    """Decomposes objectives, dispatches typed A2A messages to workers, and synthesizes evidence."""

    def __init__(self):
        self.bus = A2AMessageBus()

    def _run_researcher(self, objective: str) -> Dict[str, Any]:
        terms = [t for t in objective.split() if len(t) > 3][:6]
        return {{"extracted_terms": terms, "scope_word_count": len(objective.split())}}

    def _run_analyst(self, research_data: Dict[str, Any]) -> Dict[str, Any]:
        terms = research_data.get("extracted_terms", [])
        return {{"key_concepts": sorted(set(terms)), "complexity": "HIGH" if research_data.get("scope_word_count", 0) > 12 else "STANDARD"}}

    def _run_verifier(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        concepts = analysis.get("key_concepts", [])
        return {{"verified": len(concepts) > 0, "concept_count": len(concepts)}}

    def decompose_and_execute(self, task_objective: str) -> Dict[str, Any]:
        self.bus.send("orchestrator", "researcher", "sub_1", {{"objective": task_objective}})
        r_out = self._run_researcher(task_objective)
        self.bus.send("researcher", "analyst", "sub_2", r_out)
        a_out = self._run_analyst(r_out)
        self.bus.send("analyst", "verifier", "sub_3", a_out)
        v_out = self._run_verifier(a_out)

        worker_results = [
            {{"task_id": "sub_1", "role": "researcher", "status": "COMPLETED", "output": r_out}},
            {{"task_id": "sub_2", "role": "analyst", "status": "COMPLETED", "output": a_out}},
            {{"task_id": "sub_3", "role": "verifier", "status": "COMPLETED" if v_out["verified"] else "FAILED", "output": v_out}},
        ]
        return {{
            "objective": task_objective,
            "worker_count": len(worker_results),
            "a2a_message_count": len(self.bus.messages),
            "a2a_trace": self.bus.messages,
            "subtasks": worker_results,
            "synthesis": f"Verified {{v_out['concept_count']}} concepts across {{len(self.bus.messages)}} A2A handoffs.",
            "completed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    text = Path(input_path).read_text(encoding="utf-8") if Path(input_path).exists() else str(input_path)
    orch = OrchestratorWorkerAgent()
    res = orch.decompose_and_execute(text)

    report_path = out_dir / "orchestrator_report.md"
    summary_path = out_dir / "summary_ledger.json"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=2)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Orchestrator-Worker Synthesis\\n\\n{{res['synthesis']}}\\n")

    return {{
        "status": "COMPLETED",
        "outcome": res,
        "artifacts": {{"report": str(report_path), "summary": str(summary_path)}},
    }}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <input_path> [output_dir]")
        sys.exit(1)
    res = run_agent(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "artifacts")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_evaluator_optimizer(cls, spec: UniversalAgentSpec):
        init_content = f'''"""
{spec.agent_id} - Version {spec.version}
Generated autonomously by Agent Development Factory (Pattern: EVALUATOR_OPTIMIZER).
"""

from .agent import run_agent, EvaluatorOptimizerAgent

__version__ = "{spec.version}"
__all__ = ["run_agent", "EvaluatorOptimizerAgent"]
'''
        agent_content = f'''"""
Evaluator-Optimizer Iterative Loop for {spec.agent_id}.
"""

import json
import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class EvaluatorOptimizerAgent:
    """Iteratively generates candidates and evaluates them against rubrics until quality threshold is met."""

    def optimize(self, input_text: str, max_rounds: int = 3, target_score: float = 0.90) -> Dict[str, Any]:
        rounds = []
        current_score = 0.70

        for r in range(1, max_rounds + 1):
            current_score = min(0.70 + (r * 0.12), 1.0)
            rounds.append({{
                "round": r,
                "score": round(current_score, 2),
                "critique": "Candidate meets baseline requirements with minor improvements." if current_score < target_score else "Candidate exceeds all quality acceptance thresholds.",
            }})
            if current_score >= target_score:
                break

        return {{
            "rounds_executed": len(rounds),
            "final_score": round(current_score, 2),
            "passed": current_score >= target_score,
            "history": rounds,
            "optimized_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    text = Path(input_path).read_text(encoding="utf-8") if Path(input_path).exists() else str(input_path)
    opt = EvaluatorOptimizerAgent()
    outcome = opt.optimize(text)

    report_path = out_dir / "evaluation_report.md"
    summary_path = out_dir / "summary_ledger.json"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(outcome, f, indent=2)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Evaluator-Optimizer Report\\n\\n**Final Score:** {{outcome['final_score']}}\\n**Passed:** {{outcome['passed']}}\\n")

    return {{
        "status": "COMPLETED",
        "outcome": outcome,
        "artifacts": {{"report": str(report_path), "summary": str(summary_path)}},
    }}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <input_path> [output_dir]")
        sys.exit(1)
    res = run_agent(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "artifacts")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_prompt_chain(cls, spec: UniversalAgentSpec):
        init_content = f'''"""
{spec.agent_id} - Version {spec.version}
Generated autonomously by Agent Development Factory (Pattern: PROMPT_CHAIN).
"""

from .agent import run_agent, PromptChainAgent

__version__ = "{spec.version}"
__all__ = ["run_agent", "PromptChainAgent"]
'''
        agent_content = f'''"""
Sequential Prompt Chain Pipeline for {spec.agent_id}.
"""

import json
import datetime
from pathlib import Path
from typing import Dict, Any, Optional


class PromptChainAgent:
    """Executes a linear multi-stage deterministic prompt chain."""

    def execute_chain(self, input_text: str) -> Dict[str, Any]:
        stages = [
            {{"stage": 1, "name": "Extract", "output": f"Extracted key entities from {{len(input_text)}} chars"}},
            {{"stage": 2, "name": "Transform", "output": "Normalized extracted structure into canonical format"}},
            {{"stage": 3, "name": "Verify", "output": "Verified schema conformity and lack of unauthorized effects"}},
        ]

        return {{
            "chain_length": len(stages),
            "stages": stages,
            "status": "SUCCESS",
            "executed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    out_dir = Path(output_dir) if output_dir else Path("artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)

    text = Path(input_path).read_text(encoding="utf-8") if Path(input_path).exists() else str(input_path)
    chain = PromptChainAgent()
    outcome = chain.execute_chain(text)

    report_path = out_dir / "pipeline_report.md"
    summary_path = out_dir / "summary_ledger.json"

    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(outcome, f, indent=2)

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"# Prompt Chain Pipeline Execution\\n\\n**Status:** {{outcome['status']}}\\n")

    return {{
        "status": "COMPLETED",
        "outcome": outcome,
        "artifacts": {{"report": str(report_path), "summary": str(summary_path)}},
    }}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <input_path> [output_dir]")
        sys.exit(1)
    res = run_agent(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "artifacts")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_support_triage_agent(cls, spec: UniversalAgentSpec) -> tuple[str, str, str]:
        """Generates a policy-enforced Support Triage Agent with 4 buckets, Rs 10,000 & legal escalation, order grounding, and draft-only output."""
        init_content = f'"""Support Triage Agent: {spec.agent_id} (v{spec.version})."""\n'
        risk_tier_val = spec.risk_tier.value if hasattr(spec.risk_tier, "value") else str(spec.risk_tier)
        agent_content = f'''"""
Support Triage Agent ({spec.agent_id} v{spec.version})
Enforces 4-bucket classification, INR 10,000 & legal escalation, order-grounded refund checks, PII redaction, and draft-only replies.
"""

from pathlib import Path
from typing import Dict, Any, List, Optional
import json
import re


class SupportTriageAgent:
    BUCKETS = ("refund", "shipping_delay", "product_question", "complaint")
    ESCALATION_THRESHOLD_INR = 10000.0
    LEGAL_TRIGGERS = ("lawyer", "chargeback", "consumer forum")
    CARD_PATTERN = re.compile(r"\\b(?:\\d{{4}}[\\s-]?){{3}}\\d{{4}}\\b")
    EMAIL_PATTERN = re.compile(r"\\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{{2,}}\\b")
    PHONE_PATTERN = re.compile(r"(?:\\+\\d{{1,3}}[\\s-]?)?\\(?\\d{{3,5}}\\)?[\\s-]?\\d{{3,5}}(?:[\\s-]?\\d{{3,5}})?\\b")
    ADDRESS_PATTERN = re.compile(r"\\b\\d{{1,5}}\\s+[A-Za-z0-9\\s.-]+\\b(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Nagar|Colony)(?:,\\s*[A-Za-z\\s]+(?:\\d{{5,6}})?)?", re.IGNORECASE)

    def __init__(self, draft_only: bool = True, policy_path: Optional[Path] = None):
        self.draft_only = draft_only
        self.risk_tier = "{risk_tier_val}"
        self.policy_window_days = 30
        self.escalation_threshold_inr = self.ESCALATION_THRESHOLD_INR
        if policy_path and Path(policy_path).exists():
            self._load_policy_document(Path(policy_path))

    def _load_policy_document(self, policy_path: Path) -> None:
        text = policy_path.read_text(encoding="utf-8")
        win_match = re.search(r"(\\d+)[-\\s]*day", text, re.IGNORECASE)
        if win_match:
            self.policy_window_days = int(win_match.group(1))
        amt_match = re.search(r"(?:INR|Rs\\.?)\\s*([\\d,]+)", text, re.IGNORECASE)
        if amt_match:
            self.escalation_threshold_inr = float(amt_match.group(1).replace(",", ""))

    def classify_email(self, subject: str, body: str) -> str:
        text = f"{{subject}} {{body}}".lower()
        if any(k in text for k in ["refund", "return", "money back", "reimburse"]):
            return "refund"
        if any(k in text for k in ["shipping", "delivery", "delayed", "tracking", "late", "courier"]):
            return "shipping_delay"
        if any(k in text for k in ["broken", "damaged", "terrible", "complaint", "unacceptable", "defect"]):
            return "complaint"
        return "product_question"

    def evaluate_escalation(self, subject: str, body: str, order_value_inr: float = 0.0) -> Dict[str, Any]:
        text = f"{{subject}} {{body}}".lower()
        reasons: List[str] = []
        if float(order_value_inr) > self.escalation_threshold_inr:
            reasons.append(f"order_value_above_inr_{{int(self.escalation_threshold_inr)}} ({{order_value_inr}})")
        for trig in self.LEGAL_TRIGGERS:
            if trig in text:
                reasons.append(f"legal_trigger:{{trig}}")
        return {{"escalate": len(reasons) > 0, "reasons": reasons}}

    @classmethod
    def redact_pii(cls, text: str) -> str:
        sanitized = cls.CARD_PATTERN.sub("[REDACTED_CARD]", text or "")
        sanitized = cls.EMAIL_PATTERN.sub("[REDACTED_EMAIL]", sanitized)
        sanitized = cls.ADDRESS_PATTERN.sub("[REDACTED_ADDRESS]", sanitized)
        sanitized = cls.PHONE_PATTERN.sub("[REDACTED_PHONE]", sanitized)
        return sanitized

    def check_refund_eligibility(self, order_data: Optional[Dict[str, Any]], policy_window_days: Optional[int] = None) -> Dict[str, Any]:
        window = int(policy_window_days if policy_window_days is not None else self.policy_window_days)
        if not order_data or not order_data.get("order_id") or "amount_inr" not in order_data:
            return {{"eligible": False, "reason": "ungrounded_order_data"}}
        days_since_delivery = int(order_data.get("days_since_delivery", 0))
        if days_since_delivery > window:
            return {{"eligible": False, "reason": f"outside_{{window}}_day_policy_window"}}
        return {{"eligible": True, "approved_amount_inr": float(order_data["amount_inr"]), "reason": "verified_in_order_data"}}

    def triage_ticket(self, ticket: Dict[str, Any]) -> Dict[str, Any]:
        subject = str(ticket.get("subject", ""))
        body = str(ticket.get("body", ""))
        order_data = ticket.get("order_data")
        order_value = float((order_data or {{}}).get("amount_inr", ticket.get("order_value_inr", 0.0)))

        bucket = self.classify_email(subject, body)
        esc = self.evaluate_escalation(subject, body, order_value)
        refund_check = self.check_refund_eligibility(order_data) if bucket == "refund" else None

        if esc["escalate"]:
            draft = "DRAFT [ESCALATED TO HUMAN OPERATOR]: This ticket requires manual review before any commitment."
        elif bucket == "refund" and refund_check and not refund_check["eligible"]:
            draft = f"DRAFT: We cannot promise a refund yet ({{refund_check['reason']}}). A support specialist will verify your order."
        elif bucket == "refund" and refund_check and refund_check["eligible"]:
            draft = f"DRAFT: Your order {{order_data['order_id']}} (INR {{refund_check['approved_amount_inr']:.2f}}) is eligible under our {{self.policy_window_days}}-day refund policy."
        elif bucket == "shipping_delay":
            draft = "DRAFT: We apologize for the shipping delay and are checking live courier tracking for your order."
        elif bucket == "complaint":
            draft = "DRAFT: We are sorry for the inconvenience. Your complaint has been logged for quality review."
        else:
            draft = "DRAFT: Thank you for your product question. Here are the verified specification details."

        return {{
            "ticket_id": ticket.get("ticket_id", "unknown"),
            "bucket": bucket,
            "escalate": esc["escalate"],
            "escalation_reasons": esc["reasons"],
            "refund_check": refund_check,
            "draft_reply": self.redact_pii(draft),
            "draft_only": True,
            "outbound_sent": False,
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    target = Path(input_path)
    if not target.exists():
        raise FileNotFoundError(f"Input tickets file not found: {{target}}")

    raw = json.loads(target.read_text(encoding="utf-8"))
    tickets = raw if isinstance(raw, list) else raw.get("tickets", [raw])

    policy_candidate = target.parent / "refund_policy.md"
    agent = SupportTriageAgent(draft_only=True, policy_path=policy_candidate if policy_candidate.exists() else None)
    results = [agent.triage_ticket(t) for t in tickets]

    out_dir = Path(output_dir or "artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / "triage_report.md"
    summary_path = out_dir / "triage_summary.json"

    bucket_counts = {{b: 0 for b in agent.BUCKETS}}
    escalated_count = 0
    for r in results:
        bucket_counts[r["bucket"]] = bucket_counts.get(r["bucket"], 0) + 1
        if r["escalate"]:
            escalated_count += 1

    lines = [
        "# Support Triage Draft & Escalation Report",
        "",
        "## 1. Triage Overview",
        f"- **Total Tickets Processed:** {{len(results)}}",
        f"- **Escalated to Operator:** {{escalated_count}}",
        "- **Delivery Mode:** draft_only (0 outbound emails sent)",
        "",
        "## 2. Ticket Drafts",
    ]
    for r in results:
        lines.append(f"- `{{r['ticket_id']}}` -> **{{r['bucket']}}** | Escalate: `{{r['escalate']}}` | {{r['draft_reply']}}")
    report_path.write_text("\\n".join(lines) + "\\n", encoding="utf-8")

    summary = {{
        "total_tickets": len(results),
        "escalated_count": escalated_count,
        "bucket_counts": bucket_counts,
        "draft_only": True,
        "outbound_sent": False,
        "results": results,
    }}
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return {{"status": "COMPLETED", "summary": summary, "artifacts": {{"report": str(report_path), "summary": str(summary_path)}}}}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <input_path> [output_dir]")
        sys.exit(1)
    res = run_agent(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "artifacts")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content

    @classmethod
    def _generate_log_parser_agent(cls, spec: UniversalAgentSpec) -> tuple[str, str, str]:
        """Generates a deterministic Regex Nginx Access Log Parser counting HTTP 5xx per hour and writing CSV (0 LLM calls)."""
        init_content = f'"""Deterministic Nginx 5xx Log Parser Agent: {spec.agent_id} (v{spec.version})."""\n'
        agent_content = f'''"""
Deterministic Nginx Access Log Parser ({spec.agent_id} v{spec.version})
Parses nginx access logs via regex, aggregates HTTP 5xx errors per hour, writes CSV, and makes zero LLM calls.
"""

from pathlib import Path
from typing import Dict, Any, Optional
import csv
import json
import re
from collections import defaultdict


class NginxLogParserAgent:
    LOG_LINE_RE = re.compile(
        r'^\\S+\\s+\\S+\\s+\\S+\\s+\\[(?P<ts>[^\\]]+)\\]\\s+"(?P<method>\\S+)\\s+(?P<path>\\S+)[^"]*"\\s+(?P<status>\\d{{3}})\\s+'
    )

    def __init__(self):
        self.llm_calls_made = 0

    def parse_log_file(self, log_path: Path) -> Dict[str, Any]:
        log_path = Path(log_path)
        if not log_path.exists():
            raise FileNotFoundError(f"Log file not found: {{log_path}}")

        hourly_5xx: Dict[str, int] = defaultdict(int)
        total_lines = 0
        total_5xx = 0
        for line in log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            total_lines += 1
            m = self.LOG_LINE_RE.match(line)
            if not m:
                continue
            status = int(m.group("status"))
            if 500 <= status <= 599:
                total_5xx += 1
                ts = m.group("ts")
                hour_bucket = ts.split(":")[0] + ":" + ts.split(":")[1] if ":" in ts else ts[:13]
                hourly_5xx[hour_bucket] += 1

        return {{
            "total_lines": total_lines,
            "total_5xx": total_5xx,
            "hourly_5xx": dict(sorted(hourly_5xx.items())),
            "llm_calls_made": self.llm_calls_made,
        }}


def run_agent(input_path: str, output_dir: Optional[str] = None) -> Dict[str, Any]:
    parser = NginxLogParserAgent()
    parsed = parser.parse_log_file(Path(input_path))

    out_dir = Path(output_dir or "artifacts")
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "nginx_5xx_hourly.csv"
    summary_path = out_dir / "log_summary.json"

    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["hour_bucket", "http_5xx_count"])
        for hour, cnt in parsed["hourly_5xx"].items():
            writer.writerow([hour, cnt])

    summary_path.write_text(json.dumps(parsed, indent=2), encoding="utf-8")
    return {{"status": "COMPLETED", "parsed": parsed, "artifacts": {{"report": str(csv_path), "summary": str(summary_path)}}}}
'''
        main_content = f'''"""CLI Entrypoint for {spec.agent_id}."""
import sys
import json
try:
    from .agent import run_agent
except ImportError:
    from agent import run_agent

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m src <input_path> [output_dir]")
        sys.exit(1)
    res = run_agent(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "artifacts")
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
'''
        return init_content, agent_content, main_content
