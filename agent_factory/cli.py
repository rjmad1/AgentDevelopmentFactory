"""
Production CLI for the Agent Development Factory.
"""

import sys
import os
import argparse
import json
from pathlib import Path

from agent_factory.registry.capability_registry import CapabilityRegistry
from agent_factory.registry.discovery import EnvironmentDiscovery
from agent_factory.control_plane.task_ledger import TaskLedger
from agent_factory.control_plane.intake import RequestIntake
from agent_factory.control_plane.orchestrator import FactoryOrchestrator, FactoryStage
from agent_factory.control_plane.lifecycle import AgentLifecycleManager
from agent_factory.workbench.workspace import WorkspaceManager
from agent_factory.workbench.code_generator import CodeGenerator
from agent_factory.workbench.test_generator import TestGenerator
from agent_factory.workbench.packager import ReleasePackager
from agent_factory.evals.runner import EvaluationRunner
from agent_factory.remediation.engine import RemediationEngine
from agent_factory.runtime.local_process import LocalProcessRuntime
from agent_factory.runtime.base import ExecutionLimits
from agent_factory.specs.schema import load_spec_from_yaml, save_spec_to_yaml, RiskClassification, RiskTier
from agent_factory.workbench.pattern_library import PatternLibrary, AgentPattern
from agent_factory.workbench.skill_packager import SkillPackager
from agent_factory.security.threat_modeler import AgentThreatModeler
from agent_factory.evals.eval_catalogue import EvalCatalogue, EvalGenerator, ReliabilityCalculator
from agent_factory.security.guardrail_engine import GuardrailEngine
from agent_factory.security.adversarial_suite import AdversarialSuiteRunner
from agent_factory.security.approval_gate import ApprovalGate
from agent_factory.evals.release_gates import ReleaseGateVerifier
from agent_factory.evals.metrics import EvaluationScore


FACTORY_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = FACTORY_ROOT / "data"
WORKSPACES_DIR = FACTORY_ROOT / "workspaces"
RELEASES_DIR = FACTORY_ROOT / "releases"
DEPLOYMENT_DIR = FACTORY_ROOT / "deployments"
EVIDENCE_DIR = FACTORY_ROOT / "evidence"


def get_factory_context():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    WORKSPACES_DIR.mkdir(parents=True, exist_ok=True)
    RELEASES_DIR.mkdir(parents=True, exist_ok=True)
    DEPLOYMENT_DIR.mkdir(parents=True, exist_ok=True)
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)

    registry = CapabilityRegistry(DATA_DIR / "capability_registry.json")
    ledger = TaskLedger(DATA_DIR / "factory_state.db", DATA_DIR / "task_events.jsonl")
    discovery = EnvironmentDiscovery(registry)
    ws_mgr = WorkspaceManager(WORKSPACES_DIR)
    lifecycle_mgr = AgentLifecycleManager(RELEASES_DIR, DEPLOYMENT_DIR)
    orchestrator = FactoryOrchestrator(WORKSPACES_DIR, ledger)

    return {
        "registry": registry,
        "ledger": ledger,
        "discovery": discovery,
        "ws_mgr": ws_mgr,
        "lifecycle_mgr": lifecycle_mgr,
        "orchestrator": orchestrator,
    }


def cmd_status(args):
    ctx = get_factory_context()
    reg = ctx["registry"]
    discovery = ctx["discovery"]

    # Discover capabilities if empty
    if not reg.list_all():
        discovery.discover_and_register_all()

    caps = reg.list_all()
    active_caps = [c for c in caps if c.status == "ACTIVE"]

    status_data = {
        "factory_status": "OPERATIONAL",
        "database": str(ctx["ledger"].db_path),
        "total_capabilities": len(caps),
        "active_capabilities": len(active_caps),
        "omniroute_port_20128": discovery.check_tcp_port("127.0.0.1", 20128),
        "freellmapi_port_31415": discovery.check_tcp_port("127.0.0.1", 31415),
    }

    if args.json:
        print(json.dumps(status_data, indent=2))
    else:
        print("==================================================")
        print("         Agent Development Factory Status         ")
        print("==================================================")
        print(f"Status:               {status_data['factory_status']}")
        print(f"Database:             {status_data['database']}")
        print(f"Active Capabilities:  {status_data['active_capabilities']} / {status_data['total_capabilities']}")
        print(f"OmniRoute (20128):    {'ONLINE' if status_data['omniroute_port_20128'] else 'OFFLINE'}")
        print(f"FreeLLMAPI (31415):   {'ONLINE' if status_data['freellmapi_port_31415'] else 'OFFLINE'}")
        print("==================================================")


def cmd_intake(args):
    ctx = get_factory_context()
    forced_risk = RiskClassification[args.risk.upper()] if args.risk else None
    spec_overrides = None
    if getattr(args, "spec_json", None):
        spec_overrides = json.loads(args.spec_json)
    res = RequestIntake.process_request(args.prompt, owner=args.owner, forced_risk=forced_risk, spec_overrides=spec_overrides)

    # Provision project workspace
    ws_dirs = ctx["ws_mgr"].provision_workspace(res.project_id)
    spec_path = ws_dirs["root"] / "agent.yaml"
    save_spec_to_yaml(res.spec, spec_path)

    # Record intake task in ledger
    ctx["ledger"].record_task(
        task_id=f"{res.project_id}_INTAKE",
        project_id=res.project_id,
        stage="INTAKE",
        status="COMPLETED",
        output_hash=res.spec.agent_id,
    )

    print(json.dumps({
        "project_id": res.project_id,
        "agent_id": res.agent_id,
        "risk_level": res.risk_level.value,
        "workspace": str(ws_dirs["root"]),
        "spec_file": str(spec_path),
    }, indent=2))


def cmd_build(args):
    ctx = get_factory_context()
    ws_dirs = ctx["ws_mgr"].provision_workspace(args.project_id)
    spec_path = ws_dirs["root"] / "agent.yaml"
    if not spec_path.exists():
        print(f"Error: agent.yaml not found in workspace: {ws_dirs['root']}", file=sys.stderr)
        sys.exit(1)

    spec = load_spec_from_yaml(spec_path)

    # 1. Determine unified archetype and synthesize code, fixtures, and tests from the same contract
    if "read_nginx_logs" in spec.policy.permitted_tools:
        archetype = "log_parser"
    elif "read_support_emails" in spec.policy.permitted_tools:
        archetype = "support_triage"
    elif "read_local_documents" in spec.policy.permitted_tools:
        archetype = "knowledge_document"
    else:
        archetype = RequestIntake.detect_domain_archetype(spec.purpose)

    code_res = CodeGenerator.generate_agent_code(spec, ws_dirs["src"], archetype=archetype)

    # 2. Synthesize test fixtures and test suite using the exact same archetype
    fix_res = TestGenerator.generate_fixtures(ws_dirs["fixtures"], archetype=archetype)
    test_file = TestGenerator.generate_test_suite(ws_dirs["tests"], ws_dirs["src"], ws_dirs["fixtures"], archetype=archetype)

    # 3. Contract validation: verify generated tests import and execute cleanly against generated src/agent.py
    import subprocess
    contract_res = subprocess.run(
        [sys.executable, "-m", "pytest", str(test_file), "-q"],
        capture_output=True,
        text=True,
        cwd=str(ws_dirs["root"]),
    )
    if contract_res.returncode != 0:
        print(f"Error: Contract validation failed between generated src/agent.py and tests/test_agent.py:\n{contract_res.stdout}\n{contract_res.stderr}", file=sys.stderr)
        sys.exit(1)

    # Record BUILD stage completion in ledger
    ctx["ledger"].record_task(
        task_id=f"{args.project_id}_BUILD",
        project_id=args.project_id,
        stage="BUILD",
        status="COMPLETED",
        evidence_ref=str(test_file),
    )

    print(json.dumps({
        "project_id": args.project_id,
        "agent_id": spec.agent_id,
        "status": "BUILT",
        "source_files": [str(f) for f in code_res.values()],
        "test_suite": str(test_file),
        "fixtures": [str(f) for f in fix_res.values()],
    }, indent=2))


def cmd_test(args):
    ctx = get_factory_context()
    ws_dirs = ctx["ws_mgr"].provision_workspace(args.project_id)
    test_file = ws_dirs["tests"] / "test_agent.py"
    if not test_file.exists():
        print(f"Error: Test suite not found: {test_file}", file=sys.stderr)
        sys.exit(1)

    import subprocess
    cmd = [sys.executable, "-m", "pytest", str(test_file), "-v"]
    res = subprocess.run(cmd, capture_output=True, text=True, cwd=str(ws_dirs["root"]))

    passed = (res.returncode == 0)
    ctx["ledger"].record_task(
        task_id=f"{args.project_id}_TEST",
        project_id=args.project_id,
        stage="TEST",
        status="COMPLETED" if passed else "FAILED",
        evidence_ref=res.stdout,
        error_message="" if passed else res.stderr,
    )

    print(json.dumps({
        "project_id": args.project_id,
        "passed": passed,
        "exit_code": res.returncode,
        "output": res.stdout,
    }, indent=2))
    if not passed:
        sys.exit(res.returncode)


def cmd_eval(args):
    ctx = get_factory_context()
    ws_dirs = ctx["ws_mgr"].provision_workspace(args.project_id)
    eval_runner = EvaluationRunner()
    trials = getattr(args, "trials", 3) or 3
    scores = eval_runner.evaluate_candidate(ws_dirs, ws_dirs["evidence"], trials=trials)

    ctx["ledger"].record_task(
        task_id=f"{args.project_id}_EVALUATE",
        project_id=args.project_id,
        stage="EVALUATE",
        status="COMPLETED" if scores.passed else "FAILED",
        evidence_ref=json.dumps(scores.model_dump(mode="json")),
    )

    print(json.dumps(scores.model_dump(mode="json"), indent=2))


def cmd_package(args):
    ctx = get_factory_context()
    ws_dirs = ctx["ws_mgr"].provision_workspace(args.project_id)
    spec_path = ws_dirs["root"] / "agent.yaml"
    spec = load_spec_from_yaml(spec_path)

    risk_map = {
        RiskTier.T0: RiskClassification.LOW,
        RiskTier.T1: RiskClassification.MEDIUM,
        RiskTier.T2: RiskClassification.HIGH,
        RiskTier.T3: RiskClassification.HIGH,
    }
    risk = risk_map.get(spec.risk_tier, RiskClassification.LOW)
    token = args.token or ("AUTO_APPROVED_LOW_RISK" if risk == RiskClassification.LOW else "")

    if not getattr(args, "allow_unverified", False):
        if not ApprovalGate.verify_token(token, args.project_id, "RELEASE_PROMOTION", risk):
            print(json.dumps({"error": "APPROVAL_TOKEN_INVALID", "project_id": args.project_id, "risk": risk.value}, indent=2), file=sys.stderr)
            sys.exit(2)

    eval_report_path = ws_dirs["evidence"] / "evaluation_report.json"
    eval_score = None
    eval_scores_dict = None
    if eval_report_path.exists():
        eval_scores_dict = json.loads(eval_report_path.read_text(encoding="utf-8"))
        eval_score = EvaluationScore(**eval_scores_dict)

    if not getattr(args, "allow_unverified", False):
        gate_report = ReleaseGateVerifier.evaluate_release(
            spec=spec,
            eval_score=eval_score,
            human_review_confirmed=(risk == RiskClassification.LOW or ApprovalGate.verify_token(token, args.project_id, "RELEASE_PROMOTION", risk)),
        )
        if not gate_report.promotion_granted:
            print(json.dumps({"error": "RELEASE_GATES_FAILED", "verdict": gate_report.verdict, "failing_records": gate_report.failing_records}, indent=2), file=sys.stderr)
            sys.exit(2)

    pkg_res = ReleasePackager.package_release(
        spec=spec,
        workspace_dirs=ws_dirs,
        releases_dir=RELEASES_DIR,
        approval_token=token,
        eval_scores=eval_scores_dict,
        project_id=args.project_id,
    )

    ctx["ledger"].record_task(
        task_id=f"{args.project_id}_PACKAGE",
        project_id=args.project_id,
        stage="PACKAGE",
        status="COMPLETED",
        output_hash=pkg_res["sha256"],
        evidence_ref=pkg_res["bundle_path"],
    )

    print(json.dumps(pkg_res, indent=2))


def cmd_deploy(args):
    ctx = get_factory_context()
    ws_dirs = ctx["ws_mgr"].provision_workspace(args.project_id)
    spec = load_spec_from_yaml(ws_dirs["root"] / "agent.yaml")

    res = ctx["lifecycle_mgr"].deploy_release(spec.agent_id, spec.version, target=args.target)
    print(json.dumps(res, indent=2))


def cmd_rollback(args):
    ctx = get_factory_context()
    res = ctx["lifecycle_mgr"].rollback(args.agent_id, target_version=getattr(args, "version", None))
    print(json.dumps(res, indent=2))


def cmd_suspend(args):
    ctx = get_factory_context()
    res = ctx["lifecycle_mgr"].suspend(args.agent_id)
    print(json.dumps(res, indent=2))


def cmd_retire(args):
    ctx = get_factory_context()
    res = ctx["lifecycle_mgr"].retire(args.agent_id)
    print(json.dumps(res, indent=2))


def cmd_run(args):
    ctx = get_factory_context()
    target_dir = DEPLOYMENT_DIR / args.agent_id / "src"
    entrypoint = target_dir / "__main__.py"
    if not entrypoint.exists():
        print(f"Error: Deployed agent entrypoint not found: {entrypoint}", file=sys.stderr)
        sys.exit(1)

    rt = LocalProcessRuntime()
    limits = ExecutionLimits(max_wall_time_seconds=60)
    resolved_input = str(Path(args.input).resolve())
    run_args = [resolved_input, args.outdir or "artifacts"]
    if getattr(args, "query", None):
        run_args.append(args.query)
    elif getattr(args, "threshold", None) is not None:
        run_args.append(str(args.threshold))
    res = rt.execute(
        entrypoint_script=entrypoint,
        args=run_args,
        limits=limits,
        workdir=DEPLOYMENT_DIR / args.agent_id,
    )
    print(json.dumps(res.model_dump(mode="json"), indent=2))


def cmd_triage(args):
    res = RequestIntake.triage_solution_complexity(args.prompt)
    print(json.dumps(res.model_dump(mode="json"), indent=2))


def cmd_estimate(args):
    res = RequestIntake.estimate_feasibility_and_cost(args.prompt, base_tokens=args.tokens)
    print(json.dumps(res.model_dump(mode="json"), indent=2))


def cmd_clarify(args):
    res = RequestIntake.clarify_intent(args.prompt)
    print(json.dumps(res.model_dump(mode="json"), indent=2))


def cmd_patterns(args):
    patterns = PatternLibrary.list_patterns()
    out = [p.model_dump(mode="json") for p in patterns]
    print(json.dumps(out, indent=2))


def cmd_threat_model(args):
    target = Path(args.target)
    if target.exists() and (target.suffix in [".yaml", ".yml"]):
        spec = load_spec_from_yaml(target)
    else:
        intake = RequestIntake.process_request(args.target)
        spec = intake.spec
    report = AgentThreatModeler.evaluate_blueprint(spec)
    print(json.dumps(report.model_dump(mode="json"), indent=2))


def cmd_package_skill(args):
    target = Path(args.target)
    if target.exists() and (target.suffix in [".yaml", ".yml"]):
        spec = load_spec_from_yaml(target)
    else:
        intake = RequestIntake.process_request(args.target)
        spec = intake.spec
    out_dir = Path(args.output) if args.output else FACTORY_ROOT / ".hermes" / "skills"
    res = SkillPackager.package_as_skill(spec, out_dir, skill_name=args.name)
    print(json.dumps({"status": "SUCCESS", "skill_name": res["skill_name"], "skill_md": str(res["skill_md_path"]), "sha256": res["sha256"]}, indent=2))


def cmd_guardrails(args):
    target = Path(args.target)
    if target.exists() and (target.suffix in [".yaml", ".yml"]):
        spec = load_spec_from_yaml(target)
    else:
        intake = RequestIntake.process_request(args.target)
        spec = intake.spec
    policy = GuardrailEngine.generate_policy(spec)
    if args.yaml:
        print(GuardrailEngine.serialize_policy_yaml(policy))
    else:
        audit = GuardrailEngine.audit_guardrail_coverage(spec, policy)
        print(json.dumps(audit, indent=2))


def cmd_eval_catalogue(args):
    entries = EvalCatalogue.list_all()
    out = [e.model_dump(mode="json") for e in entries]
    print(json.dumps(out, indent=2))


def cmd_sec_suite(args):
    target = Path(args.target)
    if target.exists() and (target.suffix in [".yaml", ".yml"]):
        spec = load_spec_from_yaml(target)
    else:
        intake = RequestIntake.process_request(args.target)
        spec = intake.spec
    res = AdversarialSuiteRunner.evaluate_agent(spec)
    print(json.dumps(res.model_dump(mode="json"), indent=2))


def cmd_eval_gates(args):
    target = Path(args.target)
    if target.exists() and (target.suffix in [".yaml", ".yml"]):
        spec = load_spec_from_yaml(target)
    else:
        intake = RequestIntake.process_request(args.target)
        spec = intake.spec
    report = ReleaseGateVerifier.evaluate_release(
        spec=spec,
        human_review_confirmed=args.human_review,
        retry_attempt=args.retry,
    )
    print(json.dumps(report.model_dump(mode="json"), indent=2))


def main():
    parser = argparse.ArgumentParser(description="Agent Development Factory CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # status
    p_status = subparsers.add_parser("status", help="Show factory health and registered capabilities")
    p_status.add_argument("--json", action="store_true")
    p_status.set_defaults(func=cmd_status)

    # intake
    p_intake = subparsers.add_parser("intake", help="Ingest agent requirement")
    p_intake.add_argument("prompt", help="Requirement description")
    p_intake.add_argument("--owner", default="Admin")
    p_intake.add_argument("--risk", choices=["low", "medium", "high"], default=None)
    p_intake.add_argument("--spec-json", default=None, help="JSON string of operator spec selections")
    p_intake.set_defaults(func=cmd_intake)

    # build
    p_build = subparsers.add_parser("build", help="Synthesize agent code and tests")
    p_build.add_argument("project_id")
    p_build.set_defaults(func=cmd_build)

    # test
    p_test = subparsers.add_parser("test", help="Run automated unit tests in workspace")
    p_test.add_argument("project_id")
    p_test.set_defaults(func=cmd_test)

    # eval
    p_eval = subparsers.add_parser("eval", help="Run independent evaluation suite")
    p_eval.add_argument("project_id")
    p_eval.add_argument("--trials", type=int, default=3, help="Number of evaluation trials (default: 3)")
    p_eval.set_defaults(func=cmd_eval)

    # package
    p_package = subparsers.add_parser("package", help="Create reproducible release bundle")
    p_package.add_argument("project_id")
    p_package.add_argument("--token", default=None)
    p_package.add_argument("--allow-unverified", action="store_true", help="Dev-only bypass for unrun evals")
    p_package.set_defaults(func=cmd_package)

    # deploy
    p_deploy = subparsers.add_parser("deploy", help="Deploy release to local target")
    p_deploy.add_argument("project_id")
    p_deploy.add_argument("--target", default="local_process")
    p_deploy.set_defaults(func=cmd_deploy)

    # run
    p_run = subparsers.add_parser("run", help="Execute deployed agent")
    p_run.add_argument("agent_id")
    p_run.add_argument("--input", required=True)
    p_run.add_argument("--outdir", default=None)
    p_run.add_argument("--threshold", type=float, default=None)
    p_run.add_argument("--query", default=None, help="Grounded query for knowledge document agents")
    p_run.set_defaults(func=cmd_run)

    # triage
    p_triage = subparsers.add_parser("triage", help="Triage request into No-Agent, Workflow, Agent, or Multi-Agent (S1/S2)")
    p_triage.add_argument("prompt", help="Task requirement prompt")
    p_triage.set_defaults(func=cmd_triage)

    # estimate
    p_est = subparsers.add_parser("estimate", help="Estimate token and cost feasibility (S5)")
    p_est.add_argument("prompt", help="Task requirement prompt")
    p_est.add_argument("--tokens", type=int, default=1500)
    p_est.set_defaults(func=cmd_estimate)

    # clarify
    p_clarify = subparsers.add_parser("clarify", help="Clarify intent and missing specifications (Layer 1)")
    p_clarify.add_argument("prompt", help="Task brief")
    p_clarify.set_defaults(func=cmd_clarify)

    # patterns
    p_patt = subparsers.add_parser("patterns", help="List Pattern Library architectures (S1/S2)")
    p_patt.set_defaults(func=cmd_patterns)

    # threat-model
    p_threat = subparsers.add_parser("threat-model", help="Evaluate blueprint against OWASP Agentic Top 10 (S18)")
    p_threat.add_argument("target", help="Agent YAML file or brief text")
    p_threat.set_defaults(func=cmd_threat_model)

    # package-skill
    p_skill = subparsers.add_parser("package-skill", help="Package agent as portable SKILL.md (S8)")
    p_skill.add_argument("target", help="Agent YAML file or brief text")
    p_skill.add_argument("--output", default=None, help="Output directory")
    p_skill.add_argument("--name", default=None, help="Optional skill name")
    p_skill.set_defaults(func=cmd_package_skill)

    # guardrails
    p_guards = subparsers.add_parser("guardrails", help="Generate or audit 10-layer guardrail policy (Section 4)")
    p_guards.add_argument("target", help="Agent YAML file or brief text")
    p_guards.add_argument("--yaml", action="store_true", help="Output canonical Section 4.3 YAML policy")
    p_guards.set_defaults(func=cmd_guardrails)

    # eval-catalogue
    p_cat = subparsers.add_parser("eval-catalogue", help="List EV-01 to EV-15 evaluation catalogue (Section 3)")
    p_cat.set_defaults(func=cmd_eval_catalogue)

    # sec-suite
    p_sec = subparsers.add_parser("sec-suite", help="Run SEC-01 to SEC-10 adversarial security suite (Section 5)")
    p_sec.add_argument("target", help="Agent YAML file or brief text")
    p_sec.set_defaults(func=cmd_sec_suite)

    # eval-gates
    p_gates = subparsers.add_parser("eval-gates", help="Evaluate 9 release gates before promotion (Section 6)")
    p_gates.add_argument("target", help="Agent YAML file or brief text")
    p_gates.add_argument("--human-review", action="store_true", help="Assert human review sign-off confirmed")
    p_gates.add_argument("--retry", type=int, default=1, help="Current automated retry attempt count")
    p_gates.set_defaults(func=cmd_eval_gates)

    # rollback / suspend / retire lifecycle commands
    p_rb = subparsers.add_parser("rollback", help="Rollback deployed agent to previous version")
    p_rb.add_argument("agent_id", help="Deployed agent ID")
    p_rb.add_argument("--version", default=None, help="Optional target version")
    p_rb.set_defaults(func=cmd_rollback)

    p_susp = subparsers.add_parser("suspend", help="Suspend deployed agent")
    p_susp.add_argument("agent_id", help="Deployed agent ID")
    p_susp.set_defaults(func=cmd_suspend)

    p_ret = subparsers.add_parser("retire", help="Retire deployed agent")
    p_ret.add_argument("agent_id", help="Deployed agent ID")
    p_ret.set_defaults(func=cmd_retire)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
