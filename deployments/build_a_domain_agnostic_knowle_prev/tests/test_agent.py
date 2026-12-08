"""
Deterministic Automated Test Suite for Generated Knowledge Document Agent.
"""

import sys
import json
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(r"D:\1_Hermes Working Folder_Directory\1_Projects\Agent Development Factory\workspaces\proj_596fe4b555\src")))

from agent import run_agent, KnowledgeDocumentAgent


@pytest.fixture
def docs_dir():
    return Path(r"D:\1_Hermes Working Folder_Directory\1_Projects\Agent Development Factory\workspaces\proj_596fe4b555\fixtures")


def test_knowledge_corpus_ingestion(docs_dir):
    agent = KnowledgeDocumentAgent()
    index = agent.ingest_path(docs_dir)
    assert index["total_documents"] >= 2
    assert index["total_chunks"] > 0
    assert len(index["concepts"]) > 0


def test_grounded_citation_query(docs_dir):
    agent = KnowledgeDocumentAgent()
    agent.ingest_path(docs_dir)
    res = agent.query("spend ceiling policy")
    assert res["status"] == "GROUNDED_ANSWER"
    assert len(res["citations"]) >= 1
    assert "#L" in res["citations"][0]["ref"]


def test_ungrounded_query_refusal(docs_dir):
    agent = KnowledgeDocumentAgent()
    agent.ingest_path(docs_dir)
    res = agent.query("quantum_flux_capacitor_nonexistent_token")
    assert res["status"] == "INSUFFICIENT_GROUNDED_EVIDENCE"
    assert res["citations"] == []


def test_knowledge_artifact_generation(docs_dir, tmp_path):
    res = run_agent(str(docs_dir), str(tmp_path), "spend ceiling")
    assert res["status"] == "COMPLETED"
    assert (tmp_path / "knowledge_brief.md").exists()
    assert (tmp_path / "knowledge_index.json").exists()
    data = json.loads((tmp_path / "knowledge_index.json").read_text(encoding="utf-8"))
    assert data["total_documents"] >= 2
