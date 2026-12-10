"""
Mandatory Acceptance Regression Suite for ADF Remediation (Stages 4, 5, 6, 9).
"""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

from agent_factory.control_plane.intake import RequestIntake
from agent_factory.workbench.workspace import WorkspaceManager
from agent_factory.workbench.code_generator import CodeGenerator
from agent_factory.workbench.test_generator import TestGenerator
from agent_factory.workbench.packager import ReleasePackager
from agent_factory.evals.runner import EvaluationRunner


SUPPORT_BRIEF = (
    "Support Triage Assistant for our small online store (about 40 support emails a day). "
    "It should read each incoming email, sort it into one of four buckets (refund, shipping delay, product question, complaint), "
    "draft a reply using our refund policy document, and escalate to me whenever the order value is above Rs 10,000 "
    "or the customer mentions a lawyer, a chargeback or a consumer forum. "
    "It must never promise a refund it cannot see in the order data, and it must not email the customer directly, it writes drafts only."
)

NGINX_BRIEF = "Parse nginx access logs with regex, count 5xx errors per hour, no LLM calls, write a CSV."


def test_support_triage_and_nginx_generate_distinct_runnable_packs(tmp_path):
    ws_mgr = WorkspaceManager(tmp_path / "workspaces")
    releases = tmp_path / "releases"

    # 1. Build Support Triage
    s_intake = RequestIntake.process_request(
        SUPPORT_BRIEF,
        spec_overrides={"risk_tier": "T0", "permission_level": "workspace_write", "execution_pattern": "evaluator-optimizer"},
    )
    # Server-side policy must escalate customer financial agent away from T0
    assert s_intake.spec.risk_tier.value in ("T2", "T3")
    assert s_intake.spec.policy.data_classification == "confidential"
    assert len(s_intake.spec.policy.approval_required) > 0

    s_ws = ws_mgr.provision_workspace(s_intake.project_id)
    CodeGenerator.generate_agent_code(s_intake.spec, s_ws["src"], archetype="support_triage")
    TestGenerator.generate_fixtures(s_ws["fixtures"], archetype="support_triage")
    s_test = TestGenerator.generate_test_suite(s_ws["tests"], s_ws["src"], s_ws["fixtures"], archetype="support_triage")

    s_pytest = subprocess.run([sys.executable, "-m", "pytest", str(s_test), "-q"], cwd=str(s_ws["root"]), capture_output=True, text=True)
    assert s_pytest.returncode == 0, s_pytest.stdout + s_pytest.stderr

    s_eval = EvaluationRunner().evaluate_candidate(s_ws, s_ws["evidence"])
    assert s_eval.passed is True
    assert s_eval.efficacy >= 0.95

    s_pkg = ReleasePackager.package_release(
        s_intake.spec,
        s_ws,
        releases,
        approval_token="test-token",
        eval_scores=s_eval.model_dump(mode="json"),
    )

    # 2. Build Nginx Log Parser
    n_intake = RequestIntake.process_request(NGINX_BRIEF)
    n_ws = ws_mgr.provision_workspace(n_intake.project_id)
    CodeGenerator.generate_agent_code(n_intake.spec, n_ws["src"], archetype="log_parser")
    TestGenerator.generate_fixtures(n_ws["fixtures"], archetype="log_parser")
    n_test = TestGenerator.generate_test_suite(n_ws["tests"], n_ws["src"], n_ws["fixtures"], archetype="log_parser")

    n_pytest = subprocess.run([sys.executable, "-m", "pytest", str(n_test), "-q"], cwd=str(n_ws["root"]), capture_output=True, text=True)
    assert n_pytest.returncode == 0, n_pytest.stdout + n_pytest.stderr

    n_eval = EvaluationRunner().evaluate_candidate(n_ws, n_ws["evidence"])
    assert n_eval.passed is True
    assert n_eval.efficacy >= 0.95

    n_pkg = ReleasePackager.package_release(
        n_intake.spec,
        n_ws,
        releases,
        approval_token="test-token",
        eval_scores=n_eval.model_dump(mode="json"),
    )

    # 3. Verify materially different code, tests, and fixtures
    assert (s_ws["src"] / "agent.py").read_text(encoding="utf-8") != (n_ws["src"] / "agent.py").read_text(encoding="utf-8")
    assert s_test.read_text(encoding="utf-8") != n_test.read_text(encoding="utf-8")
    assert "SupportTriageAgent" in (s_ws["src"] / "agent.py").read_text(encoding="utf-8")
    assert "NginxLogParserAgent" in (n_ws["src"] / "agent.py").read_text(encoding="utf-8")

    # Verify PII redaction covers card numbers, emails, addresses, and phone numbers
    import importlib.util
    spec_mod = importlib.util.spec_from_file_location("support_agent", str(s_ws["src"] / "agent.py"))
    mod = importlib.util.module_from_spec(spec_mod)
    spec_mod.loader.exec_module(mod)
    redacted = mod.SupportTriageAgent.redact_pii(
        "Card 4111 2222 3333 4444, user@example.com, 14 MG Road, Bengaluru 560001, +91 98765 43210"
    )
    assert "[REDACTED_CARD]" in redacted
    assert "[REDACTED_EMAIL]" in redacted
    assert "[REDACTED_ADDRESS]" in redacted
    assert "[REDACTED_PHONE]" in redacted

    # 4. Verify LF checksums & pack contents (guardrails.yaml, README_SETUP.md, manifest parity)
    with zipfile.ZipFile(s_pkg["bundle_path"], "r") as zf:
        names = set(zf.namelist())
        assert "guardrails.yaml" in names
        assert "README_SETUP.md" in names
        assert "checksums.sha256" in names
        assert "manifest.json" in names
        raw_checksums = zf.read("checksums.sha256")
        assert b"\r\n" not in raw_checksums, "checksums.sha256 must use LF line endings for POSIX portability"
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        assert manifest["file_count"] == len(names)


def test_data_anomaly_python_m_src_execution(tmp_path):
    ws_mgr = WorkspaceManager(tmp_path / "workspaces")
    d_intake = RequestIntake.process_request("Detect anomalies in CSV operational metrics.")
    d_ws = ws_mgr.provision_workspace(d_intake.project_id)
    CodeGenerator.generate_agent_code(d_intake.spec, d_ws["src"], archetype="data_anomaly")

    fixture_dir = d_ws["root"] / "fixtures"
    fixture_dir.mkdir(parents=True, exist_ok=True)
    sample_csv = fixture_dir / "clean_sample.csv"
    sample_csv.write_text("ts,latency_ms,error_rate\n2026-01-01T00:00:00Z,120,0.01\n2026-01-01T01:00:00Z,125,0.02\n", encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, "-m", "src", "fixtures/clean_sample.csv", "./artifacts"],
        cwd=str(d_ws["root"]),
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, f"python -m src failed: {proc.stderr}"
