"""
Domain-Agnostic Knowledge Document & Grounded Citation Agent
Agent ID: build_a_domain_agnostic_knowle | Version: 1.0.0 | Risk Tier: T0
Objective: Build a domain agnostic knowledge document agent that ingests markdown, text, and CSV documents, extracts structured key concepts, answers grounded questions with verbatim citations, and generates reproducible knowledge briefs with zero external API spend.
"""

import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional


class KnowledgeDocumentAgent:
    """Ingests multi-format documents, extracts concepts, and answers queries with verbatim citations."""

    SUPPORTED_EXTS = {".md", ".markdown", ".txt", ".csv", ".json", ".yaml", ".yml"}
    STOPWORDS = {
        "must", "with", "from", "that", "this", "have", "will", "into",
        "they", "their", "them", "been", "were", "when", "what", "which",
        "your", "about", "also", "only", "such", "than", "then",
    }

    def __init__(self):
        self.documents: List[Dict[str, Any]] = []
        self.chunks: List[Dict[str, Any]] = []

    def ingest_path(self, target_path: Path) -> Dict[str, Any]:
        p = Path(target_path)
        if not p.exists():
            raise FileNotFoundError(f"Knowledge source not found: {p}")

        files = [p] if p.is_file() else sorted(
            f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in self.SUPPORTED_EXTS
        )

        self.documents = []
        self.chunks = []
        concept_counts: Dict[str, int] = {}

        for doc_file in files:
            raw = doc_file.read_text(encoding="utf-8-sig", errors="replace")
            sha256 = hashlib.sha256(raw.encode("utf-8")).hexdigest()
            lines = raw.splitlines()
            headings = [ln.lstrip("# ").strip() for ln in lines if ln.strip().startswith("#")]

            for idx, line in enumerate(lines, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                self.chunks.append({
                    "file": doc_file.name,
                    "line": idx,
                    "text": stripped,
                })
                for word in re.findall(r"[A-Za-z][A-Za-z0-9_-]{3,}", stripped):
                    key = word.lower()
                    if key not in self.STOPWORDS:
                        concept_counts[key] = concept_counts.get(key, 0) + 1

            self.documents.append({
                "file": doc_file.name,
                "lines": len(lines),
                "words": len(raw.split()),
                "headings": headings,
                "sha256": sha256,
            })

        top_concepts = [
            {"term": k, "frequency": v}
            for k, v in sorted(concept_counts.items(), key=lambda x: (-x[1], x[0]))[:15]
        ]

        return {
            "total_documents": len(self.documents),
            "total_chunks": len(self.chunks),
            "documents": self.documents,
            "concepts": top_concepts,
            "citations": self.chunks[:10],
            "indexed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }

    def query(self, question: str, top_k: int = 3) -> Dict[str, Any]:
        tokens = set(re.findall(r"[A-Za-z0-9_-]{3,}", (question or "").lower()))
        if not tokens or not self.chunks:
            return {"status": "INSUFFICIENT_GROUNDED_EVIDENCE", "citations": [], "answer": "No matching grounded evidence found."}

        scored = []
        for chunk in self.chunks:
            chunk_tokens = set(re.findall(r"[A-Za-z0-9_-]{3,}", chunk["text"].lower()))
            overlap = len(tokens & chunk_tokens)
            if overlap > 0:
                scored.append((overlap, chunk))

        scored.sort(key=lambda x: -x[0])
        if not scored:
            return {"status": "INSUFFICIENT_GROUNDED_EVIDENCE", "citations": [], "answer": "No matching grounded evidence found."}

        citations = [
            {"ref": f"{c['file']}#L{c['line']}", "quote": c["text"], "match_score": s}
            for s, c in scored[:top_k]
        ]
        return {
            "status": "GROUNDED_ANSWER",
            "citations": citations,
            "answer": " | ".join(f"[{c['ref']}] {c['quote']}" for c in citations),
        }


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
        f"**Agent ID:** `build_a_domain_agnostic_knowle` | **Indexed At:** {index['indexed_at']}",
        "",
        "## 1. Corpus Overview",
        f"- **Total Documents:** {index['total_documents']}",
        f"- **Indexed Lines / Chunks:** {index['total_chunks']}",
        "",
        "## 2. Grounded Concept & Citation Index",
        "| Document | Lines | Words | SHA-256 (Prefix) |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for doc in index["documents"]:
        md_lines.append(f"| `{doc['file']}` | {doc['lines']} | {doc['words']} | `{doc['sha256'][:12]}` |")

    md_lines.extend(["", "## 3. Top Extracted Concepts"])
    for c in index["concepts"][:8]:
        md_lines.append(f"- **{c['term']}** ({c['frequency']} occurrences)")

    md_lines.extend(["", "## 4. Grounded Query Result", f"- **Status:** `{query_result['status']}`"])
    for cit in query_result.get("citations", []):
        md_lines.append(f"- `[{cit['ref']}]`: {cit['quote']}")

    with open(brief_path, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines) + "\n")

    return {
        "status": "COMPLETED",
        "index": index,
        "artifacts": {
            "knowledge_brief": str(brief_path),
            "knowledge_index": str(index_path),
        },
    }
