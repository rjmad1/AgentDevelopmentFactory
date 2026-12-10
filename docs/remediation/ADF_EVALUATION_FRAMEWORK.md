# ADF Evaluation & Promotion Framework

## 1. Fail-Closed Candidate Judge (`src/eval_judge.js` & `/api/eval-judge`)
- **Candidate Resolution**: `/api/eval-judge` resolves an actual workspace (`workspaces/<projectId>`), stored revision (`store/<revisionId>`), or explicit candidate payload (`outputText` / `codeStr`). The legacy fallback to `deployments/develop_an_agent_that_analyzes` has been removed.
- **Missing Candidates**: Missing or nonexistent revisions return `status: "NOT_RUN"`, `promoted: false`, `compositeScore: null`, `rubrics: null`.
- **Broken Outputs**: Candidate outputs containing fabricated/placeholder markers or failing grounding/instruction/security checks fail below threshold (`0.92`) with `promoted: false`.

## 2. Independent Archetype Evaluation (`agent_factory/evals/runner.py`)
`EvaluationRunner` executes generated agents inside `SandboxedLocalProcessRuntime` and grades outputs specific to the project's archetype:
- `support_triage` -> `artifacts/triage_report.md` & `artifacts/triage_summary.json`
- `log_parser` -> `artifacts/nginx_5xx_hourly.csv` & `artifacts/log_summary.json`
- `knowledge_document` -> `artifacts/knowledge_brief.md` & `artifacts/knowledge_index.json`
- `data_anomaly` -> `artifacts/anomaly_report.md` & `artifacts/summary_ledger.json`

In addition, `agent_factory.cli build` runs `pytest` contract validation on `tests/test_agent.py` against `src/agent.py` before allowing packaging.

## 3. Nine Promotion Gates (`src/core.js:evaluateReleaseGates`)
Every gate returns `gateId` (`GATE-01`..`GATE-09`), `name`, `executionStatus` (`PASSED`, `FAILED`, `NOT_RUN`), `passed`, `evidenceRef`, `timestamp`, `failureReason`, and `remediationGuidance`. Offline simulation mode returns `NOT_RUN` / `SIMULATION_NOT_VERIFIED` across all gates and cannot authorize promotion.
