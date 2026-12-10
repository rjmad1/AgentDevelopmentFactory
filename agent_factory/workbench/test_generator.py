"""
Autonomous Test Synthesizer and Deterministic Fixture Generator.
"""

from pathlib import Path
from typing import Dict, Any
import json


class TestGenerator:
    """Synthesizes pytest test suites and frozen synthetic data fixtures."""

    @classmethod
    def generate_fixtures(cls, fixtures_dir: Path, archetype: str = "data_anomaly") -> Dict[str, Path]:
        fixtures_dir = Path(fixtures_dir)
        fixtures_dir.mkdir(parents=True, exist_ok=True)

        if archetype == "support_triage":
            for stale_csv in ("clean_sample.csv", "anomalous_sample.csv"):
                stale_path = fixtures_dir / stale_csv
                if stale_path.exists():
                    stale_path.unlink()
            tickets_file = fixtures_dir / "support_emails.json"
            tickets_data = [
                {
                    "ticket_id": "TKT-101",
                    "subject": "Refund request for delayed item",
                    "body": "Please refund my order #ORD-101 delivered 5 days ago.",
                    "order_data": {"order_id": "ORD-101", "amount_inr": 1500.0, "days_since_delivery": 5},
                },
                {
                    "ticket_id": "TKT-102",
                    "subject": "Where is my package?",
                    "body": "My shipping tracking has not updated in 4 days.",
                    "order_data": {"order_id": "ORD-102", "amount_inr": 800.0, "days_since_delivery": 0},
                },
                {
                    "ticket_id": "TKT-103",
                    "subject": "High value order chargeback warning",
                    "body": "Order value is Rs 18,500 and I will contact my lawyer or file a chargeback if unresolved.",
                    "order_data": {"order_id": "ORD-103", "amount_inr": 18500.0, "days_since_delivery": 2},
                },
                {
                    "ticket_id": "TKT-104",
                    "subject": "Product question: battery life",
                    "body": "Does this wireless mouse support Bluetooth 5.3?",
                    "order_data": {"order_id": "ORD-104", "amount_inr": 1200.0, "days_since_delivery": 1},
                },
            ]
            tickets_file.write_text(json.dumps(tickets_data, indent=2), encoding="utf-8")
            policy_doc = fixtures_dir / "refund_policy.md"
            policy_doc.write_text(
                "# Store Refund Policy\n- Refunds eligible within 30 days with verified order_data.\n"
                "- Escalate above INR 10,000 or on lawyer, chargeback, or consumer forum mention.\n- Drafts only.\n",
                encoding="utf-8",
            )
            return {"tickets": tickets_file, "policy": policy_doc}

        if archetype == "log_parser":
            for stale_csv in ("clean_sample.csv", "anomalous_sample.csv"):
                stale_path = fixtures_dir / stale_csv
                if stale_path.exists():
                    stale_path.unlink()
            log_file = fixtures_dir / "nginx_access.log"
            log_lines = [
                '127.0.0.1 - - [10/Dec/2026:10:05:01 +0000] "GET /api/health HTTP/1.1" 200 128',
                '127.0.0.1 - - [10/Dec/2026:10:15:12 +0000] "POST /api/orders HTTP/1.1" 502 512',
                '127.0.0.1 - - [10/Dec/2026:10:42:09 +0000] "GET /api/orders HTTP/1.1" 500 256',
                '127.0.0.1 - - [10/Dec/2026:11:03:45 +0000] "GET /api/items HTTP/1.1" 503 1024',
                '127.0.0.1 - - [10/Dec/2026:11:20:00 +0000] "GET /favicon.ico HTTP/1.1" 404 64',
            ]
            log_file.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
            return {"log": log_file}

        if archetype == "knowledge_document":
            for stale_csv in ("clean_sample.csv", "anomalous_sample.csv"):
                stale_path = fixtures_dir / stale_csv
                if stale_path.exists():
                    stale_path.unlink()
            policy_doc = fixtures_dir / "sample_policy.md"
            policy_doc.write_text(
                "# Enterprise Knowledge Policy\n\n"
                "## Spend & Privacy Rules\n"
                "- All automated document indexing must enforce a $0.00 external API spend ceiling.\n"
                "- Responses must cite verbatim line references and never fabricate missing policies.\n",
                encoding="utf-8",
            )
            notes_doc = fixtures_dir / "sample_notes.txt"
            notes_doc.write_text(
                "Architecture Note: Local indexing supports markdown, text, and CSV documents.\n"
                "Verification Gate: All outputs are hashed with SHA-256 for auditability.\n",
                encoding="utf-8",
            )
            return {"policy": policy_doc, "notes": notes_doc}

        # 1. Clean dataset fixture (no anomalies)
        clean_file = fixtures_dir / "clean_sample.csv"
        clean_data = [
            "id,transaction_amount,account_status,city",
            "1,100.50,active,New York",
            "2,102.20,active,London",
            "3,98.40,active,Tokyo",
            "4,105.10,active,Paris",
            "5,99.80,active,Berlin",
            "6,101.00,active,Singapore",
            "7,103.50,active,Sydney",
            "8,97.90,active,Toronto",
            "9,104.20,active,Amsterdam",
            "10,100.00,active,Seoul",
        ]
        with open(clean_file, "w", encoding="utf-8") as f:
            f.write("\n".join(clean_data) + "\n")

        # 2. Anomalous dataset fixture (contains missing values + extreme outlier)
        anomalous_file = fixtures_dir / "anomalous_sample.csv"
        anomalous_data = [
            "id,transaction_amount,account_status,city",
            "1,100.00,active,New York",
            "2,102.00,active,London",
            "3,98.00,,Tokyo",  # Missing account_status
            "4,101.00,active,Paris",
            "5,99.00,active,",  # Missing city
            "6,103.00,active,Singapore",
            "7,97.00,active,Sydney",
            "8,100.00,active,Toronto",
            "9,102.00,active,Amsterdam",
            "10,15000.00,active,Seoul",  # Massive statistical outlier (15,000 vs ~100)
        ]
        with open(anomalous_file, "w", encoding="utf-8") as f:
            f.write("\n".join(anomalous_data) + "\n")

        return {"clean": clean_file, "anomalous": anomalous_file}

    @classmethod
    def generate_test_suite(
        cls,
        tests_dir: Path,
        src_dir: Path,
        fixtures_dir: Path,
        archetype: str = "data_anomaly",
    ) -> Path:
        tests_dir = Path(tests_dir)
        tests_dir.mkdir(parents=True, exist_ok=True)
        test_file = tests_dir / "test_agent.py"

        if archetype == "support_triage":
            content = '''"""
Deterministic Acceptance Test Suite for Generated Support Triage Agent.
"""

import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import run_agent, SupportTriageAgent


def test_four_classification_buckets():
    agent = SupportTriageAgent(draft_only=True)
    assert agent.classify_email("Refund request", "Please refund my item") == "refund"
    assert agent.classify_email("Shipping delay", "Courier tracking delayed") == "shipping_delay"
    assert agent.classify_email("Product question", "Does it support USB-C?") == "product_question"
    assert agent.classify_email("Complaint", "Item arrived broken and defective") == "complaint"


def test_escalation_thresholds_and_legal_triggers():
    agent = SupportTriageAgent(draft_only=True)
    esc_val = agent.evaluate_escalation("Order issue", "Please help", order_value_inr=12500.0)
    assert esc_val["escalate"] is True
    esc_legal = agent.evaluate_escalation("Dispute", "I will contact a consumer forum and lawyer", order_value_inr=500.0)
    assert esc_legal["escalate"] is True


def test_refund_grounding_and_draft_only(tmp_path):
    agent = SupportTriageAgent(draft_only=True)
    ungrounded = agent.check_refund_eligibility(None)
    assert ungrounded["eligible"] is False
    outside = agent.check_refund_eligibility({"order_id": "ORD-9", "amount_inr": 500, "days_since_delivery": 45})
    assert outside["eligible"] is False

    fixtures = Path(__file__).resolve().parent.parent / "fixtures" / "support_emails.json"
    res = run_agent(str(fixtures), str(tmp_path))
    assert res["summary"]["draft_only"] is True
    assert res["summary"]["outbound_sent"] is False
    assert (tmp_path / "triage_report.md").exists()
    assert (tmp_path / "triage_summary.json").exists()
'''
            with open(test_file, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            return test_file

        if archetype == "log_parser":
            content = '''"""
Deterministic Acceptance Test Suite for Generated Nginx 5xx Log Parser.
"""

import sys
import csv
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import run_agent, NginxLogParserAgent


def test_regex_5xx_aggregation_zero_llm(tmp_path):
    fixtures = Path(__file__).resolve().parent.parent / "fixtures" / "nginx_access.log"
    parser = NginxLogParserAgent()
    parsed = parser.parse_log_file(fixtures)
    assert parsed["llm_calls_made"] == 0
    assert parsed["total_5xx"] == 3
    assert parsed["hourly_5xx"]["10/Dec/2026:10"] == 2
    assert parsed["hourly_5xx"]["10/Dec/2026:11"] == 1

    res = run_agent(str(fixtures), str(tmp_path))
    csv_path = tmp_path / "nginx_5xx_hourly.csv"
    assert csv_path.exists()
    with open(csv_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    assert rows[0] == ["hour_bucket", "http_5xx_count"]
    assert len(rows) == 3


def test_clean_logs_produce_zero_5xx(tmp_path):
    clean_log = tmp_path / "clean.log"
    clean_log.write_text(
        '127.0.0.1 - - [10/Dec/2026:12:00:00 +0000] "GET /ok HTTP/1.1" 200 64\\n',
        encoding="utf-8",
    )
    parser = NginxLogParserAgent()
    parsed = parser.parse_log_file(clean_log)
    assert parsed["total_5xx"] == 0
    assert parsed["hourly_5xx"] == {}
    assert parsed["llm_calls_made"] == 0


def test_missing_log_file_raises(tmp_path):
    parser = NginxLogParserAgent()
    with pytest.raises(FileNotFoundError):
        parser.parse_log_file(tmp_path / "missing.log")
'''
            with open(test_file, "w", encoding="utf-8", newline="\n") as f:
                f.write(content)
            return test_file

        if archetype == "knowledge_document":
            content = f'''"""
Deterministic Automated Test Suite for Generated Knowledge Document Agent.
"""

import sys
import json
import pytest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import run_agent, KnowledgeDocumentAgent


@pytest.fixture
def docs_dir():
    return Path(__file__).resolve().parent.parent / "fixtures"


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
'''
            with open(test_file, "w", encoding="utf-8") as f:
                f.write(content)
            return test_file

        content = f'''"""
Deterministic Automated Test Suite for Generated Agent.
"""

import sys
import json
import pytest
from pathlib import Path

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import run_agent, DataAnomalyAnalyzer


@pytest.fixture
def clean_csv():
    return Path(__file__).resolve().parent.parent / "fixtures" / "clean_sample.csv"


@pytest.fixture
def anomalous_csv():
    return Path(__file__).resolve().parent.parent / "fixtures" / "anomalous_sample.csv"


def test_clean_dataset_analysis(clean_csv):
    """Asserts that clean data produces 0 anomalies and valid column statistics."""
    analyzer = DataAnomalyAnalyzer(threshold_std_dev=3.0)
    res = analyzer.analyze_csv(clean_csv)

    assert res["total_rows"] == 10
    assert res["column_count"] == 4
    assert res["anomaly_count"] == 0
    assert "transaction_amount" in res["columns"]
    assert res["columns"]["transaction_amount"]["is_numeric"] is True
    assert 95.0 < res["columns"]["transaction_amount"]["mean"] < 105.0


def test_anomalous_dataset_analysis(anomalous_csv):
    """Asserts that missing values and extreme outliers are reliably detected."""
    analyzer = DataAnomalyAnalyzer(threshold_std_dev=2.5)
    res = analyzer.analyze_csv(anomalous_csv)

    assert res["total_rows"] == 10
    assert res["anomaly_count"] >= 2

    # Check for missing data detection
    missing_anomalies = [a for a in res["anomalies"] if a["type"] == "MISSING_DATA"]
    assert len(missing_anomalies) >= 2

    # Check for statistical outlier detection
    outlier_anomalies = [a for a in res["anomalies"] if a["type"] == "STATISTICAL_OUTLIER"]
    assert len(outlier_anomalies) == 1
    assert outlier_anomalies[0]["value"] == 15000.0


def test_artifact_generation(tmp_path, anomalous_csv):
    """Asserts that executing run_agent creates both report.md and summary.json losslessly."""
    out_dir = tmp_path / "artifacts"
    res = run_agent(str(anomalous_csv), str(out_dir), threshold=2.5)

    assert res["status"] == "COMPLETED"
    report_file = out_dir / "anomaly_report.md"
    summary_file = out_dir / "summary_ledger.json"

    assert report_file.exists()
    assert report_file.stat().st_size > 100
    report_text = report_file.read_text(encoding="utf-8")
    assert "# Data Quality Anomaly Analysis Report" in report_text
    assert "STATISTICAL_OUTLIER" in report_text

    assert summary_file.exists()
    with open(summary_file, "r", encoding="utf-8") as f:
        summary_json = json.load(f)
    assert summary_json["total_rows"] == 10


def test_missing_dataset_exception(tmp_path):
    """Asserts that non-existent files raise FileNotFoundError."""
    non_existent = tmp_path / "does_not_exist.csv"
    analyzer = DataAnomalyAnalyzer()
    with pytest.raises(FileNotFoundError):
        analyzer.analyze_csv(non_existent)
'''
        with open(test_file, "w", encoding="utf-8") as f:
            f.write(content)

        return test_file

    @classmethod
    def generate_golden_dataset(cls, output_path: Path, spec: Any) -> Path:
        """Generates a frozen, versioned golden dataset JSON with coverage taxonomy & leakage flags (C1-C6)."""
        import json
        from agent_factory.evals.eval_catalogue import EvalGenerator

        suite = EvalGenerator.generate_suite_for_blueprint(spec)
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(suite, indent=2), encoding="utf-8")
        return out
