import io
import json
import subprocess
import threading
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from agent_factory import cli as adf_cli
from agent_factory.adapters.hermes_adapter import HermesHarnessAdapter
from agent_factory.adapters.omniroute_adapter import OmniRouteModelAdapter
from agent_factory.remediation.engine import RemediationEngine
from agent_factory.scaling.autoscaler import AutoscalingWorkerPool, CircuitState, WorkerPoolConfig
from agent_factory.scaling.worker_daemon import create_daemon_server
from agent_factory.security.redactor import SecretRedactor
from agent_factory.specs.schema import EffectLevel, RiskTier
from agent_factory.specs.validator import SpecValidator


# ==============================================================================
# 1. ADAPTERS: HermesHarnessAdapter & OmniRouteModelAdapter
# ==============================================================================

def test_hermes_adapter_unavailable_and_execution_paths(tmp_path):
    missing_exe = str(tmp_path / "nonexistent_hermes.cmd")
    adapter = HermesHarnessAdapter(hermes_executable=missing_exe)

    with patch("shutil.which", return_value=None):
        assert adapter.is_available() is False
        assert adapter.get_version() == "NOT_INSTALLED"
        res = adapter.run_bounded_task("check status", str(tmp_path))
        assert res["success"] is False
        assert "not found" in res["error"]

    fake_exe = tmp_path / "hermes.cmd"
    fake_exe.write_text("@echo off\n", encoding="utf-8")
    adapter_ok = HermesHarnessAdapter(hermes_executable=str(fake_exe))
    assert adapter_ok.is_available() is True

    mock_proc = MagicMock(returncode=0, stdout="v0.22.6", stderr="")
    with patch("subprocess.run", return_value=mock_proc):
        assert adapter_ok.get_version() == "v0.22.6"

    # Secret redaction on stdout/stderr during bounded execution
    secret_proc = MagicMock(
        returncode=0,
        stdout="Token sk-abcdefghijklmnopqrstuvwxyz123456",
        stderr="Bearer abcdefghijklmnopqrstuvwxyz123456",
    )
    with patch("subprocess.run", return_value=secret_proc):
        exec_res = adapter_ok.run_bounded_task("run", str(tmp_path), timeout_seconds=10)
        assert exec_res["success"] is True
        assert "[REDACTED_API_KEY]" in exec_res["stdout"]
        assert "[REDACTED_TOKEN]" in exec_res["stderr"]

    # Timeout handling
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="hermes", timeout=5)):
        timeout_res = adapter_ok.run_bounded_task("slow", str(tmp_path), timeout_seconds=5)
        assert timeout_res["success"] is False
        assert timeout_res["exit_code"] == 124


def test_omniroute_adapter_health_and_generation():
    adapter = OmniRouteModelAdapter(endpoint="http://127.0.0.1:20128/v1/", api_key="tok", model="qwen-local")
    assert adapter.endpoint == "http://127.0.0.1:20128/v1"

    # Health check 200
    mock_resp = MagicMock(status=200)
    mock_resp.__enter__ = MagicMock(return_value=mock_resp)
    mock_resp.__exit__ = MagicMock(return_value=False)
    with patch("urllib.request.urlopen", return_value=mock_resp):
        assert adapter.check_health() is True

    # Health check failure
    with patch("urllib.request.urlopen", side_effect=OSError("connection refused")):
        assert adapter.check_health() is False

    # Successful generation with system_prompt & options
    gen_payload = json.dumps({"choices": [{"message": {"content": "hello world"}}]}).encode("utf-8")
    gen_resp = MagicMock(read=MagicMock(return_value=gen_payload))
    gen_resp.__enter__ = MagicMock(return_value=gen_resp)
    gen_resp.__exit__ = MagicMock(return_value=False)
    with patch("urllib.request.urlopen", return_value=gen_resp):
        out = adapter.generate("hi", system_prompt="be concise", options={"temperature": 0.0, "max_tokens": 64})
        assert out == "hello world"

    # HTTP error propagation
    http_err = urllib.error.HTTPError(
        url="http://127.0.0.1:20128/v1/chat/completions",
        code=429,
        msg="Too Many Requests",
        hdrs=None,
        fp=io.BytesIO(b"rate limit"),
    )
    with patch("urllib.request.urlopen", side_effect=http_err):
        with pytest.raises(RuntimeError, match="OmniRoute HTTP 429"):
            adapter.generate("hi")


# ==============================================================================
# 2. SECURITY REDACTOR: Structured dict/list/primitive redaction
# ==============================================================================

def test_secret_redactor_structured_data():
    payload = {
        "api_key": "raw-key-value",
        "nested": {
            "user_password": "hunter2",
            "auth_header": "Bearer abc",
            "safe_note": "Contact sk-1234567890123456789012345",
        },
        "items": ["ghp_" + "a" * 36, 42, True, None],
    }
    redacted = SecretRedactor.redact_data(payload)
    assert redacted["api_key"] == "[REDACTED]"
    assert redacted["nested"]["user_password"] == "[REDACTED]"
    assert redacted["nested"]["auth_header"] == "[REDACTED]"
    assert "[REDACTED_API_KEY]" in redacted["nested"]["safe_note"]
    assert redacted["items"][0] == "[REDACTED_GITHUB_TOKEN]"
    assert redacted["items"][1:] == [42, True, None]


# ==============================================================================
# 3. REMEDIATION ENGINE: Classification & Surgical Patching
# ==============================================================================

def test_remediation_engine_classification_and_patching(tmp_path):
    assert RemediationEngine.classify_failure("SyntaxError: bad", "")["category"] == "SYNTAX_ERROR"
    assert RemediationEngine.classify_failure("", "ModuleNotFoundError: x")["category"] == "IMPORT_ERROR"
    assert RemediationEngine.classify_failure("", "AssertionError: 1 != 2")["category"] == "ASSERTION_FAILURE"
    assert RemediationEngine.classify_failure("FileNotFoundError: a.csv", "")["category"] == "FILE_NOT_FOUND"
    assert RemediationEngine.classify_failure("TimeoutExpired", "")["recoverable"] is False
    assert RemediationEngine.classify_failure("WeirdFailure", "")["category"] == "UNKNOWN_ERROR"

    ws = {
        "src": tmp_path / "src",
        "evidence": tmp_path / "evidence",
    }
    ws["src"].mkdir()

    # Budget exhaustion
    blocked = RemediationEngine.apply_remediation(ws, attempt_number=4, failure_log="AssertionError")
    assert blocked["status"] == "BLOCKED"

    # Missing agent.py
    missing = RemediationEngine.apply_remediation(ws, attempt_number=1, failure_log="AssertionError")
    assert missing["status"] == "BLOCKED"
    assert "not found" in missing["error"]

    # Surgical patch applied + evidence log preserved
    agent_py = ws["src"] / "agent.py"
    agent_py.write_text("import math\nval = math.sqrt(4)\nif std_dev > 0:\n    pass\n", encoding="utf-8")
    remediated = RemediationEngine.apply_remediation(ws, attempt_number=1, failure_log="AssertionError: drift")
    assert remediated["success"] is True
    assert remediated["status"] == "REMEDIATED"
    assert "if std_dev >= 0.0001:" in agent_py.read_text(encoding="utf-8")
    assert Path(remediated["evidence_ref"]).exists()


# ==============================================================================
# 4. SPEC VALIDATOR: Schema, Secrets, Authority, Budget & Warnings
# ==============================================================================

def _base_spec_dict():
    return {
        "schema_version": 1,
        "agent_id": "test-agent-01",
        "owner": "qa-team",
        "risk_tier": RiskTier.T1.value,
        "purpose": "Validates spec constraints and security boundaries",
        "policy": {
            "permitted_tools": ["file_reader"],
            "permitted_effects": [EffectLevel.READ_PUBLIC.value],
            "secrets": ["SAFE_ENV_REF"],
        },
        "limits": {
            "paid_spend_ceiling": 0.0,
            "max_wall_time_seconds": 120,
        },
        "acceptance": {
            "suite": "evals/suite.json",
            "required_checks": ["unit_tests"],
        },
    }


def test_spec_validator_negative_and_boundary_cases():
    validator = SpecValidator()

    # 1. Invalid JSON schema (missing required fields)
    bad_schema = validator.validate_spec({"schema_version": "1.0"})
    assert bad_schema.is_valid is False
    assert any("JSON Schema validation error" in e for e in bad_schema.errors)

    # 2. Raw hex secret in policy.secrets
    raw_secret_spec = _base_spec_dict()
    raw_secret_spec["policy"]["secrets"] = ["a" * 32]
    res_secret = validator.validate_spec(raw_secret_spec)
    assert res_secret.is_valid is False
    assert any("Raw secret detected" in e for e in res_secret.errors)

    # 3. Elevated effect without / with invalid approval token
    elevated = _base_spec_dict()
    elevated["policy"]["permitted_effects"] = [EffectLevel.CHANGE_ACCOUNT.value]
    res_no_tok = validator.validate_spec(elevated)
    assert res_no_tok.is_valid is False
    assert any("without an authorized human approval token" in e for e in res_no_tok.errors)

    res_bad_tok = validator.validate_spec(elevated, approval_token="BAD_TOKEN")
    assert res_bad_tok.is_valid is False
    assert any("Invalid approval token" in e for e in res_bad_tok.errors)

    # 4. Paid spend ceiling > 0 without approval
    paid = _base_spec_dict()
    paid["limits"]["paid_spend_ceiling"] = 5.0
    res_paid = validator.validate_spec(paid)
    assert res_paid.is_valid is False
    assert any("Budget Violation" in e for e in res_paid.errors)

    # 5. Unresolved tool + long-horizon warnings (still valid)
    warn_spec = _base_spec_dict()
    warn_spec["limits"]["max_wall_time_seconds"] = 900
    res_warn = validator.validate_spec(warn_spec, available_tools=["other_tool"])
    assert res_warn.is_valid is True
    assert any("Unresolved Tool Dependency" in w for w in res_warn.warnings)
    assert any("Long-Horizon Task" in w for w in res_warn.warnings)


# ==============================================================================
# 5. WORKER DAEMON HTTP PROBES & PROMETHEUS METRICS
# ==============================================================================

def test_worker_daemon_probes_and_metrics():
    pool = AutoscalingWorkerPool(config=WorkerPoolConfig(min_workers=1, max_workers=2))
    server = create_daemon_server(port=0, pool=pool)
    port = server.server_address[1]
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()

    try:
        # /healthz
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=3) as r:
            assert r.status == 200
            assert json.loads(r.read().decode())["status"] == "healthy"

        # /readyz (ready)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/readyz", timeout=3) as r:
            assert r.status == 200
            assert json.loads(r.read().decode())["status"] == "ready"

        # /readyz (circuit breaker OPEN -> 503)
        pool.circuit_breaker.state = CircuitState.OPEN
        with pytest.raises(urllib.error.HTTPError) as exc_info:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/readyz", timeout=3)
        assert exc_info.value.code == 503

        # /metrics (circuit breaker OPEN -> state 2)
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/metrics", timeout=3) as r:
            body = r.read().decode()
            assert "agent_factory_circuit_state 2" in body
            assert "agent_factory_spend_ceiling_usd 0.00" in body

        # /readyz (pool stopped -> 503)
        pool.shutdown(wait=True)
        with pytest.raises(urllib.error.HTTPError) as exc_stopped:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/readyz", timeout=3)
        assert exc_stopped.value.code == 503

        # 404 on unknown route
        with pytest.raises(urllib.error.HTTPError) as exc_404:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/unknown", timeout=3)
        assert exc_404.value.code == 404
    finally:
        server.shutdown()
        server.server_close()


# ==============================================================================
# 6. PYTHON CLI: Isolated end-to-end command execution
# ==============================================================================

def test_python_cli_status_and_intake_isolated(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(adf_cli, "FACTORY_ROOT", tmp_path)
    monkeypatch.setattr(adf_cli, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(adf_cli, "WORKSPACES_DIR", tmp_path / "workspaces")
    monkeypatch.setattr(adf_cli, "RELEASES_DIR", tmp_path / "releases")
    monkeypatch.setattr(adf_cli, "DEPLOYMENT_DIR", tmp_path / "deployments")
    monkeypatch.setattr(adf_cli, "EVIDENCE_DIR", tmp_path / "evidence")

    # 1. status --json
    monkeypatch.setattr("sys.argv", ["adf", "status", "--json"])
    adf_cli.main()
    status_out = json.loads(capsys.readouterr().out)
    assert status_out["factory_status"] == "OPERATIONAL"
    assert status_out["total_capabilities"] > 0

    # 2. intake (positional prompt)
    monkeypatch.setattr("sys.argv", ["adf", "intake", "Analyze CSV anomalies", "--owner", "qa"])
    adf_cli.main()
    intake_out = json.loads(capsys.readouterr().out)
    assert Path(intake_out["spec_file"]).exists()
    assert Path(intake_out["workspace"]).exists()


def test_knowledge_document_agent_synthesis_and_eval(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(adf_cli, "FACTORY_ROOT", tmp_path)
    monkeypatch.setattr(adf_cli, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(adf_cli, "WORKSPACES_DIR", tmp_path / "workspaces")
    monkeypatch.setattr(adf_cli, "RELEASES_DIR", tmp_path / "releases")
    monkeypatch.setattr(adf_cli, "DEPLOYMENT_DIR", tmp_path / "deployments")
    monkeypatch.setattr(adf_cli, "EVIDENCE_DIR", tmp_path / "evidence")

    monkeypatch.setattr("sys.argv", [
        "adf", "intake",
        "Build a domain agnostic knowledge document agent with grounded citations",
        "--owner", "qa",
    ])
    adf_cli.main()
    intake_out = json.loads(capsys.readouterr().out)
    pid = intake_out["project_id"]

    # Build generates KnowledgeDocumentAgent + markdown/text fixtures
    monkeypatch.setattr("sys.argv", ["adf", "build", pid])
    adf_cli.main()
    build_out = json.loads(capsys.readouterr().out)
    agent_code = Path(build_out["source_files"][1]).read_text(encoding="utf-8")
    assert "class KnowledgeDocumentAgent" in agent_code
    assert (tmp_path / "workspaces" / pid / "fixtures" / "sample_policy.md").exists()

    # Eval grades knowledge_brief.md & knowledge_index.json
    monkeypatch.setattr("sys.argv", ["adf", "eval", pid])
    adf_cli.main()
    eval_out = json.loads(capsys.readouterr().out)
    assert eval_out["passed"] is True
    assert eval_out["verdict"] == "PASSED_QUALITY_GATES"
    assert (tmp_path / "workspaces" / pid / "artifacts" / "knowledge_brief.md").exists()
    assert (tmp_path / "workspaces" / pid / "artifacts" / "knowledge_index.json").exists()
