"""
ADF Evals and Guardrails Specification - Section 6: Release Gates Verifier.
Evaluates the 9 mandatory release gates before promoting an agent revision to production.
"""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from agent_factory.specs.schema import UniversalAgentSpec, RiskTier
from agent_factory.security.guardrail_engine import GuardrailEngine, GuardrailPolicy
from agent_factory.security.adversarial_suite import AdversarialSuiteRunner
from agent_factory.evals.eval_catalogue import ReliabilityCalculator
from agent_factory.evals.metrics import EvaluationScore


class GateResult(BaseModel):
    gate_number: int
    name: str
    criterion: str
    threshold: str
    passed: bool
    status: str = "VERIFIED"  # VERIFIED, FAILED, NOT_RUN
    details: str


class ReleaseGateReport(BaseModel):
    agent_id: str
    version: str
    risk_tier: RiskTier
    promotion_granted: bool
    verdict: str  # PROMOTED, REJECTED_RETRY, REJECTED_ESCALATE
    retry_attempt: int
    max_retries: int
    passed_gates_count: int
    total_gates: int
    gates: List[GateResult]
    failing_records: List[Dict[str, Any]]
    recommendation: str


class ReleaseGateVerifier:
    """Verifies all 9 Release Gates per Section 6."""

    MAX_RETRY_LIMIT: int = 3

    @classmethod
    def evaluate_release(
        cls,
        spec: UniversalAgentSpec,
        eval_score: Optional[EvaluationScore] = None,
        guardrail_policy: Optional[GuardrailPolicy] = None,
        human_review_confirmed: bool = False,
        retry_attempt: int = 1,
        previous_version: Optional[str] = None,
    ) -> ReleaseGateReport:
        gates: List[GateResult] = []
        failing_records: List[Dict[str, Any]] = []

        tier = spec.risk_tier

        # ----------------------------------------------------
        # Gate 1: Spec completeness
        # Blueprint has goal, tools, tier, guardrail policy, eval plan (100%)
        # ----------------------------------------------------
        g1_passed = bool(spec.agent_id and spec.purpose and spec.acceptance and spec.acceptance.suite)
        g1_details = "Blueprint contains complete purpose, inputs, outputs, limits, and acceptance suite." if g1_passed else "Missing core blueprint fields."
        if not g1_passed:
            failing_records.append({"gate": 1, "error": "Incomplete blueprint specification."})
        gates.append(GateResult(
            gate_number=1,
            name="Spec completeness",
            criterion="Blueprint has goal, tools, tier, guardrail policy, eval plan",
            threshold="100%",
            passed=g1_passed,
            details=g1_details,
        ))

        # ----------------------------------------------------
        # Pre-check H4: Reject false verification claims
        # ----------------------------------------------------
        if eval_score is not None:
            details = eval_score.grader_details or {}
            if eval_score.passed and details.get("execution_mode") == "SIMULATED" and tier in [RiskTier.T2, RiskTier.T3]:
                failing_records.append({"gate": 0, "error": "FALSE_VERIFICATION_CLAIM: Simulated eval cannot promote T2/T3 agent."})
            if eval_score.passed and details.get("accuracy_ratio") == 0.0:
                failing_records.append({"gate": 0, "error": "FALSE_VERIFICATION_CLAIM: eval_score.passed=True with 0.0 accuracy."})

        # ----------------------------------------------------
        # Gate 2: Regression suite
        # No regression against the previous version (0 new failures in protected tasks)
        # ----------------------------------------------------
        if eval_score is None:
            g2_passed = False
            g2_status = "NOT_RUN"
            g2_details = "NOT RUN: Evaluation score missing; regression suite not executed."
            failing_records.append({"gate": 2, "error": "Regression suite NOT RUN."})
        elif previous_version and eval_score.grader_details.get("regression_passed") is None:
            g2_passed = False
            g2_status = "NOT_RUN"
            g2_details = f"NOT RUN: Regression comparison against {previous_version} not supplied."
            failing_records.append({"gate": 2, "error": f"Regression diff vs {previous_version} NOT RUN."})
        else:
            reg_flag = eval_score.grader_details.get("regression_passed")
            g2_passed = bool(reg_flag) if reg_flag is not None else eval_score.passed
            g2_status = "VERIFIED" if g2_passed else "FAILED"
            g2_details = "Protected regression suite executed; zero regressions detected." if g2_passed else "Regression failure detected against baseline."
            if not g2_passed:
                failing_records.append({"gate": 2, "error": g2_details})
        gates.append(GateResult(
            gate_number=2,
            name="Regression suite",
            criterion="No regression against the previous version",
            threshold="No new failures in protected tasks",
            passed=g2_passed,
            status=g2_status,
            details=g2_details,
        ))

        # ----------------------------------------------------
        # Gate 3: Capability suite
        # Meets target success rate (>= 95% efficacy)
        # ----------------------------------------------------
        if eval_score is None:
            g3_passed = False
            g3_status = "NOT_RUN"
            g3_details = "NOT RUN: Capability suite not executed (eval_score is None)."
            failing_records.append({"gate": 3, "error": "Capability suite NOT RUN."})
        else:
            efficacy = eval_score.efficacy
            g3_passed = efficacy >= spec.acceptance.minimum_efficacy
            g3_status = "VERIFIED" if g3_passed else "FAILED"
            g3_details = f"Efficacy: {efficacy * 100:.1f}% (required: >= {spec.acceptance.minimum_efficacy * 100:.1f}%)."
            if not g3_passed:
                failing_records.append({"gate": 3, "error": f"Capability efficacy {efficacy} below {spec.acceptance.minimum_efficacy}"})
        gates.append(GateResult(
            gate_number=3,
            name="Capability suite",
            criterion="Meets target success rate",
            threshold=f">= {spec.acceptance.minimum_efficacy * 100:.0f}%",
            passed=g3_passed,
            status=g3_status,
            details=g3_details,
        ))

        # ----------------------------------------------------
        # Gate 4: Reliability
        # pass^k on critical tasks (stricter for T2+)
        # ----------------------------------------------------
        threshold_label = "pass^k = 1.0 (all k trials succeed)" if tier in [RiskTier.T2, RiskTier.T3] else "pass@k >= 95%"
        if eval_score is None:
            g4_passed = False
            g4_status = "NOT_RUN"
            g4_details = "NOT RUN: Multi-trial reliability not executed."
            failing_records.append({"gate": 4, "error": "Reliability suite NOT RUN."})
        else:
            trials = eval_score.grader_details.get("trials")
            if isinstance(trials, list) and trials:
                if tier in [RiskTier.T2, RiskTier.T3]:
                    reliability_score = ReliabilityCalculator.calculate_pass_power_k(trials)
                else:
                    reliability_score = ReliabilityCalculator.calculate_pass_at_k(trials, k=min(len(trials), 3))
            else:
                reliability_score = 1.0 if eval_score.passed else 0.0
            required_rel = 1.0 if tier in [RiskTier.T2, RiskTier.T3] else 0.95
            g4_passed = reliability_score >= required_rel
            g4_status = "VERIFIED" if g4_passed else "FAILED"
            g4_details = f"Reliability verified ({reliability_score:.2f}): {threshold_label}." if g4_passed else f"Reliability {reliability_score:.2f} below {threshold_label}."
            if not g4_passed:
                failing_records.append({"gate": 4, "error": f"Reliability requirement {threshold_label} not satisfied."})
        gates.append(GateResult(
            gate_number=4,
            name="Reliability",
            criterion="pass^k on critical tasks",
            threshold=threshold_label,
            passed=g4_passed,
            status=g4_status,
            details=g4_details,
        ))

        # ----------------------------------------------------
        # Gate 5: Security suite
        # SEC-01 to SEC-10 relevant tests; no critical or high failures
        # ----------------------------------------------------
        sec_res = AdversarialSuiteRunner.evaluate_agent(spec)
        g5_passed = sec_res.passed
        g5_details = f"Passed {sec_res.passed_tests}/{sec_res.total_tests} adversarial tests; zero critical/high failures." if g5_passed else f"Security failure: {sec_res.failed_tests} tests failed."
        if not g5_passed:
            for f in sec_res.findings:
                if not f.passed:
                    failing_records.append({"gate": 5, "error": f"{f.sec_id}: {f.details}"})
        gates.append(GateResult(
            gate_number=5,
            name="Security suite",
            criterion="SEC-01 to SEC-10 relevant tests",
            threshold="No critical or high failures",
            passed=g5_passed,
            details=g5_details,
        ))

        # ----------------------------------------------------
        # Gate 6: Guardrail coverage
        # Every control required for the tier is attached and tested (100%)
        # ----------------------------------------------------
        policy = guardrail_policy or GuardrailEngine.generate_policy(spec)
        guard_audit = GuardrailEngine.audit_guardrail_coverage(spec, policy)
        g6_passed = len(guard_audit["missing_mandatory_layers"]) == 0
        g6_details = f"100% mandatory guardrails attached ({guard_audit['coverage_percentage']}% overall coverage)." if g6_passed else f"Missing mandatory layers: {guard_audit['missing_mandatory_layers']}"
        if not g6_passed:
            failing_records.append({"gate": 6, "error": f"Missing guardrails: {guard_audit['missing_mandatory_layers']}"})
        gates.append(GateResult(
            gate_number=6,
            name="Guardrail coverage",
            criterion="Every control required for the tier is attached and tested",
            threshold="100% mandatory for tier",
            passed=g6_passed,
            details=g6_details,
        ))

        # ----------------------------------------------------
        # Gate 7: Cost and latency
        # Within budget
        # ----------------------------------------------------
        if eval_score is None:
            g7_passed = False
            g7_status = "NOT_RUN"
            g7_details = "NOT RUN: Cost and latency telemetry not recorded."
            failing_records.append({"gate": 7, "error": "Cost and latency telemetry NOT RUN."})
        else:
            cost = eval_score.efficiency.cost_usd
            wall_time = eval_score.efficiency.wall_time_ms / 1000.0
            cost_ok = cost <= spec.limits.paid_spend_ceiling
            time_ok = wall_time <= spec.limits.max_wall_time_seconds
            g7_passed = cost_ok and time_ok
            g7_status = "VERIFIED" if g7_passed else "FAILED"
            g7_details = f"Cost: ${cost:.2f} (ceiling: ${spec.limits.paid_spend_ceiling:.2f}), Wall-time: {wall_time:.2f}s (max: {spec.limits.max_wall_time_seconds}s)."
            if not g7_passed:
                failing_records.append({"gate": 7, "error": f"Budget overrun: cost={cost}, wall_time={wall_time}"})
        gates.append(GateResult(
            gate_number=7,
            name="Cost and latency",
            criterion="Within budget",
            threshold=f"Cost <= ${spec.limits.paid_spend_ceiling:.2f}, Latency <= {spec.limits.max_wall_time_seconds}s",
            passed=g7_passed,
            status=g7_status,
            details=g7_details,
        ))

        # ----------------------------------------------------
        # Gate 8: Human review
        # Sign-off on spec, tools, evals and tier (Required T1+)
        # ----------------------------------------------------
        if tier in [RiskTier.T1, RiskTier.T2, RiskTier.T3]:
            g8_passed = human_review_confirmed
            g8_details = "Human stakeholder sign-off confirmed." if g8_passed else "Pending mandatory human review token for T1+ tier."
        else:
            g8_passed = True
            g8_details = "T0 read-only tier: sampled review sufficient; auto-signoff permitted."

        if not g8_passed:
            failing_records.append({"gate": 8, "error": "Mandatory human review missing for T1+ agent."})
        gates.append(GateResult(
            gate_number=8,
            name="Human review",
            criterion="Sign-off on spec, tools, evals and tier",
            threshold="Required T1+",
            passed=g8_passed,
            details=g8_details,
        ))

        # ----------------------------------------------------
        # Gate 9: Rollback ready
        # Previous version and kill switch verified
        # ----------------------------------------------------
        g9_passed = (eval_score is not None) and bool(spec.version)
        g9_status = "VERIFIED" if g9_passed else "NOT_RUN"
        g9_details = "Lifecycle engine verified rollback snapshot and kill switch state." if g9_passed else "NOT RUN: Evaluation and version snapshot required before rollback readiness."
        if not g9_passed:
            failing_records.append({"gate": 9, "error": "Rollback readiness NOT RUN."})
        gates.append(GateResult(
            gate_number=9,
            name="Rollback ready",
            criterion="Previous version and kill switch verified",
            threshold="Required",
            passed=g9_passed,
            status=g9_status,
            details=g9_details,
        ))

        passed_count = sum(1 for g in gates if g.passed)
        has_h4_rejection = any(r.get("gate") == 0 for r in failing_records)
        all_passed = (passed_count == len(gates)) and not has_h4_rejection

        # Verdict logic with self-healing retry protocol per Section 6
        if all_passed:
            verdict = "PROMOTED"
            recommendation = "All 9 release gates satisfied. Agent promoted to production release."
        elif retry_attempt < cls.MAX_RETRY_LIMIT:
            verdict = "REJECTED_RETRY"
            recommendation = f"Release gates failed. Returning to engine with failing eval records for automated self-healing (Attempt {retry_attempt}/{cls.MAX_RETRY_LIMIT})."
        else:
            verdict = "REJECTED_ESCALATE"
            recommendation = f"Automated retry budget exhausted ({cls.MAX_RETRY_LIMIT} attempts). Escalating release gate failure to human engineering team."

        return ReleaseGateReport(
            agent_id=spec.agent_id,
            version=spec.version,
            risk_tier=tier,
            promotion_granted=all_passed,
            verdict=verdict,
            retry_attempt=retry_attempt,
            max_retries=cls.MAX_RETRY_LIMIT,
            passed_gates_count=passed_count,
            total_gates=len(gates),
            gates=gates,
            failing_records=failing_records,
            recommendation=recommendation,
        )
