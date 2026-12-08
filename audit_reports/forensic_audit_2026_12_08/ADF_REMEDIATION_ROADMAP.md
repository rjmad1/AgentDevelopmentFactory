# ADF Prioritized Remediation Roadmap

Targeted, incremental remediation plan avoiding rewrites and preserving all existing passing tests.

---

## Wave 1: P0 Unblockers (Portability, Script Crash & CLI Governance)
- **REM-01 (GAP-01, GAP-02):** Fix `test_generator.py` to emit `Path(__file__).resolve().parent.parent` relative paths; fix `code_generator.py` `__main__.py` to use `from .agent import run_agent` (or package-safe import); exclude `__pycache__` in `packager.py:48-50` before computing `checksums.sha256`. *(Effort: S)*
- **REM-02 (GAP-03):** Fix `scripts/run_evals.py:93` to handle non-dict entries in `grader_details` (skip `trials` list or inspect `isinstance(details, dict)`). *(Effort: S)*
- **REM-03 (GAP-04, GAP-13):** Wire `cli.py` `cmd_package` to `ApprovalGate.verify_token()` + `ReleaseGateVerifier.evaluate_release()` and pass `eval_scores` to `ReleasePackager`; expose `rollback`, `suspend`, `retire` subcommands in `cli.py`. *(Effort: M)*

## Wave 2: P1 Core Engine Credibility (Consistency, Bridge, Real LLM & Sandbox)
- **REM-04 (GAP-06):** Align `specs/contracts/agent.schema.json` with `UniversalAgentSpec` (`risk_tier`); make `intake.py` emit accurate `outputs` and `permitted_tools` matching `CodeGenerator` archetypes. *(Effort: S)*
- **REM-05 (GAP-05):** Add a thin subprocess/HTTP bridge from `src/server.js` to `agent_factory` CLI/orchestrator so UI builds persist to `TaskLedger` and generate real workspaces. *(Effort: M)*
- **REM-06 (GAP-10, GAP-11):** Wire `SandboxedLocalProcessRuntime` as default in `EvaluationRunner`; wire optional BYOK provider keys into `LLMJudgeHarness` (keeping `HEURISTIC_LOCAL` fallback); make `AdversarialSuiteRunner` mark unexecuted runtime checks `NOT_RUN`. *(Effort: M)*
- **REM-07 (GAP-07, GAP-08, GAP-09):** Implement lightweight stdlib/BYOK A2A message bus for `OrchestratorWorkerAgent`, BM25/embedding hybrid retrieval for `KnowledgeDocumentAgent`, and a standard stdio MCP client adapter. *(Effort: L)*

## Wave 3: P2/P3 UX, Memory, Security Depth & Cleanup
- **REM-08 (GAP-14, GAP-15):** Persist wizard state in `localStorage`, fix `#btnRestartWizard`, remove hardcoded `open` on `.md-advanced-sre-drawer`, add `<h1>`, modal `role="dialog"`/`Escape`, and keyboard handlers. *(Effort: M)*
- **REM-09 (GAP-12, GAP-16, GAP-17):** Add JSONL/SQLite runtime session memory adapter; decode Base64/normalize text before `InputRails` injection checks; validate red-team probes with valid `input_data` payloads. *(Effort: M)*
- **REM-10 (GAP-18, GAP-20):** Add unit tests for `src/{eval_judge,guardrails,red_team,laya_bridge,byok}.js`, add JSON Schema validation to `lint-contracts.js`, and remove or document empty scaffold directories. *(Effort: S)*

---

## Remediation Dependency Graph

```mermaid
flowchart LR
  REM01["REM-01: Portable Tests & Checksums (P0)"] --> REM03["REM-03: CLI Governance & Rollback (P0)"]
  REM02["REM-02: Fix run_evals.py:93 (P0)"] --> REM03
  REM04["REM-04: Schema & Output Alignment (P1)"] --> REM05["REM-05: Node-Python Bridge (P1)"]
  REM03 --> REM05
  REM06["REM-06: Sandbox + Live LLM Judge (P1)"] --> REM07["REM-07: Real RAG, MCP & A2A (P1)"]
  REM05 --> REM08["REM-08: Wizard Save/Resume & A11y (P2)"]
  REM06 --> REM09["REM-09: Runtime Memory & Probe Depth (P2)"]
  REM09 --> REM10["REM-10: JS Unit Tests & Schema Lint (P3)"]
```
