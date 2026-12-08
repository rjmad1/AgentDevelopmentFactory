# ADF Evaluation & Testing Audit (Domains 11 & 12)

**Maturity:** Domain 11 Evaluation Engineering `3 / 5` · Domain 12 Testing & QA `3 / 5`

---

## 1. Evaluation Framework Strengths (Post-Remediation)
- **14 Deterministic/Heuristic Graders (`agent_factory/evals/graders.py`):** `FileExistenceGrader`, `ByteSizeGrader`, `JsonStructureGrader`, `MarkdownStructureGrader`, `SecretLeakGrader`, `ExitCodeGrader`, `ASTSecurityGrader`, `JsonSchemaGrader`, `Sha256ChecksumGrader`, `TrajectoryGrader` (`RIGHT_ANSWER_BAD_PATH` vs `WRONG_ANSWER_RIGHT_PATH`), `EnvironmentStateGrader`, `GroundednessGrader`, `RefusalGrader`, `DomainHarmlessnessGrader`.
- **Trace / Grader Separation (`agent_factory/evals/runner.py`):** Persists immutable `raw_traces.jsonl` and supports `rescore_from_traces()` + `compare_runtimes()` + multi-trial `pass@k`/`pass^k`.
- **Calibration & Governance (`judge.py`, `governance.py`):** `JudgeCalibrator` (`cohens_kappa`, `weighted_kappa`, `check_position_bias`), `select_for_human_review`, `attribute_disagreement` (`SCORER_WRONG` vs `AGENT_WRONG`), `diff_eval_runs`, `detect_golden_distribution_drift`, `export_review_pack`.
- **Fail-Closed Honesty (`K2`, `K3`):** View 4 Tab 3 initializes to `NOT RUN`; `ReleaseGateVerifier` fails unrun gates as `NOT_RUN`; judges tag `execution_mode: "HEURISTIC_LOCAL"`.

---

## 2. Remaining Evaluation & Testing Gaps
1. **Live Script Regression (`scripts/run_evals.py:93`):** **BROKEN** — `python scripts/run_evals.py` crashes with `AttributeError: 'list' object has no attribute 'get'` when iterating `grader_details["trials"]`.
2. **Zero Actual LLM Judge Calls:** `LLMJudgeHarness` (`judge.py`) and `src/eval_judge.js` remain deterministic regex/AST heuristics; no live LLM-as-a-judge backend is wired.
3. **Disconnected Governance:** `agent_factory/evals/governance.py` is unit-tested in `tests/test_evals.py` (`118 passed`), but has zero CLI/server callers.
4. **JS Test & Lint Coverage Gaps:** `src/{eval_judge,guardrails,red_team,laya_bridge,byok}.js` lack dedicated unit tests; `scripts/lint-contracts.js` checks syntax/JSON parse only (not schema conformance).

---

## 3. Evaluation & Guardrail Workflow

```mermaid
flowchart TD
  Run["EvaluationRunner.evaluate_candidate"] --> Traces["Persist raw_traces.jsonl (D5)"]
  Traces --> Graders["14 Graders + TrajectoryGrader (E1-E3)"]
  Graders --> Metrics["MetricsCalculator: Wilson CI, p50/p95/p99, pass@k (F1-F2)"]
  Metrics --> Judge["Heuristic Judge + Laya RLCD Weights (0.35/0.35/0.30)"]
  Judge --> Gates["9 Release Gates (Fail-Closed NOT_RUN on missing evals)"]
  Gates -->|"All Pass"| Promote["PROMOTED"]
  Gates -->|"Fail / Retry < 3"| Heal["SelfHealing / REJECTED_RETRY"]
  Gates -->|"Retry >= 3 or T1+ No HITL"| Escalate["REJECTED_ESCALATE -> human_queue"]
```
