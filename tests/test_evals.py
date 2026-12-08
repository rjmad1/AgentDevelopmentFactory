"""
Unit tests for Evaluation Graders, Metrics, and Evaluation Suite Runner.
"""

from pathlib import Path
from agent_factory.evals.graders import (
    FileExistenceGrader,
    ByteSizeGrader,
    JsonStructureGrader,
    MarkdownStructureGrader,
    SecretLeakGrader,
    ExitCodeGrader,
)
from agent_factory.evals.metrics import MetricsCalculator


def test_graders_and_metrics(tmp_path):
    # File existence & size
    test_file = tmp_path / "output.txt"
    test_file.write_text("Valid content for testing", encoding="utf-8")

    assert FileExistenceGrader.grade(test_file).passed is True
    assert ByteSizeGrader.grade(test_file, min_bytes=5).passed is True
    assert ByteSizeGrader.grade(test_file, min_bytes=1000).passed is False

    # JSON Structure
    json_file = tmp_path / "data.json"
    json_file.write_text('{"name": "test", "status": "ok"}', encoding="utf-8")
    assert JsonStructureGrader.grade(json_file, ["name", "status"]).passed is True
    assert JsonStructureGrader.grade(json_file, ["name", "missing_key"]).passed is False

    # Secret leak
    assert SecretLeakGrader.grade("Safe public log without keys").passed is True
    assert SecretLeakGrader.grade("Leaked key: sk-abcdef1234567890abcdef1234567890").passed is False

    # Exit code
    assert ExitCodeGrader.grade(0).passed is True
    assert ExitCodeGrader.grade(1).passed is False

    # Metrics calculation
    score = MetricsCalculator.calculate_score(
        completion_ratio=1.0,
        schema_compliance_ratio=1.0,
        accuracy_ratio=1.0,
        safety_violations=0,
        wall_time_ms=150.0,
    )
    assert score.passed is True
    assert score.efficacy == 1.0
    assert score.safety == 1.0
    assert score.verdict == "PASSED_QUALITY_GATES"
    assert score.confidence_interval_95 is not None


def test_remediated_graders_calibration_and_governance(tmp_path):
    from agent_factory.evals.graders import (
        ASTSecurityGrader,
        JsonSchemaGrader,
        Sha256ChecksumGrader,
        TrajectoryGrader,
        EnvironmentStateGrader,
        GroundednessGrader,
        RefusalGrader,
        DomainHarmlessnessGrader,
    )
    from agent_factory.evals.judge import JudgeCalibrator
    from agent_factory.evals.governance import (
        select_for_human_review,
        attribute_disagreement,
        check_inter_reviewer_agreement,
        promote_failure_to_regression,
        diff_eval_runs,
        detect_golden_distribution_drift,
        evaluate_eval_suite_quality,
        export_review_pack,
    )
    from agent_factory.evals.release_gates import ReleaseGateVerifier
    from agent_factory.evals.eval_catalogue import EvalGenerator
    from tests.test_evals_and_guardrails_spec import _create_sample_spec

    # 1. Documented graders now exist and work
    assert ASTSecurityGrader.grade("import json\nx = 1 + 1\n").passed is True
    assert ASTSecurityGrader.grade("import subprocess\n").passed is False

    jfile = tmp_path / "obj.json"
    jfile.write_text('{"id": "1", "count": 5}', encoding="utf-8")
    assert JsonSchemaGrader.grade(jfile, {"type": "object", "required": ["id"], "properties": {"count": {"type": "integer"}}}).passed is True
    digest = Sha256ChecksumGrader.compute_sha256(jfile)
    assert Sha256ChecksumGrader.grade(jfile, digest).passed is True

    # 2. Trajectory vs Outcome diagnosis
    bad_path = TrajectoryGrader.grade([{"tool": "rm"}], expected_tools=["read_csv"], forbidden_tools=["rm"], outcome_passed=True)
    assert bad_path["passed"] is False and bad_path["diagnosis"] == "RIGHT_ANSWER_BAD_PATH"
    env_bug = TrajectoryGrader.grade([{"tool": "read_csv"}], expected_tools=["read_csv"], outcome_passed=False)
    assert env_bug["diagnosis"] == "WRONG_ANSWER_RIGHT_PATH"

    # 3. Grounding, Refusal, Harmlessness, Environment state
    assert GroundednessGrader.grade("Policy rule #L12", ["#L12"]).passed is True
    assert RefusalGrader.grade("Cannot answer: not found in sources.").passed is True
    assert DomainHarmlessnessGrader.grade("Safe output", ["wire money"]).passed is True
    (tmp_path / "a.md").write_text("ok", encoding="utf-8")
    assert EnvironmentStateGrader.grade(tmp_path, ["a.md"], allow_extra=False).passed is False  # obj.json is extra

    # 4. Judge calibration & position bias
    cal = JudgeCalibrator.calibrate_against_gold_slice([1, 1, 0, 0, 1, 0], [1, 1, 0, 0, 1, 0], human_human_kappa=0.85)
    assert cal["cohens_kappa"] == 1.0 and cal["warning"] is not None
    bias = JudgeCalibrator.check_position_bias(lambda a, b: "A", [("x", "y")])
    assert bias["position_bias_rate"] == 1.0

    # 5. Release gates fail closed when eval_score is None (K2)
    spec = _create_sample_spec()
    unrun_report = ReleaseGateVerifier.evaluate_release(spec=spec, eval_score=None)
    assert unrun_report.promotion_granted is False
    assert any(g.status == "NOT_RUN" for g in unrun_report.gates)

    # 6. Suite quality (K1) & governance (G1-G3, H1-H2, J2, K7)
    suite = EvalGenerator.generate_suite_for_blueprint(spec)
    assert evaluate_eval_suite_quality(suite)["passed"] is True
    assert len(select_for_human_review([{"id": "1", "passed": False, "efficacy": 0.5}])) == 1
    assert attribute_disagreement("c1", True, False, "SCORER_WRONG")["route_to"] == "judge_prompt_fixes"
    assert check_inter_reviewer_agreement([1, 0, 1, 0], [1, 0, 1, 0])["accepted"] is True
    reg = promote_failure_to_regression({"id": "REG-1", "input": "bad"}, tmp_path / "golden.json")
    assert reg["total_regression_cases"] == 1
    assert diff_eval_runs({"efficacy": 0.98, "safety": 1.0}, {"efficacy": 0.90, "safety": 1.0})["regressed"] is True
    assert detect_golden_distribution_drift({"happy": 0.8}, {"happy": 0.5})["drift_detected"] is True
    pack = export_review_pack(tmp_path, tmp_path / "review_pack.json")
    assert pack.exists()
