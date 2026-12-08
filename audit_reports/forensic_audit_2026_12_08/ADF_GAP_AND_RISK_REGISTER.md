# ADF Prioritized Gap & Risk Register (Section 12)

| Gap ID | Priority | Domain | Problem Statement | Root Cause & Evidence |
| :--- | :---: | :--- | :--- | :--- |
| **GAP-01** | **P0** | D07, D12 | Generated `tests/test_agent.py` embeds hardcoded absolute Windows paths | `test_generator.py:98,105` emits `{src_dir.resolve()}` (`deployments/build_a_domain_agnostic_knowle/tests/test_agent.py:10`) |
| **GAP-02** | **P0** | D14 | Release bundle `checksums.sha256` fails verification on `.pyc` files & `__main__.py` import is broken | `packager.py:48-50,72-75` copies `__pycache__/`; `__main__.py:4` uses `from agent import` |
| **GAP-03** | **P0** | D11 | `python scripts/run_evals.py` crashes with `AttributeError` | `scripts/run_evals.py:93` calls `.get()` on `grader_details["trials"]` (`list`) |
| **GAP-04** | **P0** | D03, D13 | `cli.py` bypasses `FactoryOrchestrator` and `ApprovalGate.verify_token()` during packaging | `cli.py:226` defaults `AUTO_APPROVED_LOW_RISK` and skips `ReleaseGateVerifier` |
| **GAP-05** | **P1** | D03, D15 | Split-brain Node (`src/server.js`) vs Python (`agent_factory/`) engines | Node HTTP server never invokes Python control plane or `TaskLedger` |
| **GAP-06** | **P1** | D02, D07 | `agent.yaml` output paths & tools mismatch `src/agent.py`; `agent.schema.json` omits `risk_tier` | `proj_596fe4b555/agent.yaml:20-33` vs `src/agent.py:120-121`; `agent.schema.json:266-329` |
| **GAP-07** | **P1** | D08 | Multi-agent `OrchestratorWorkerAgent` returns hardcoded stub strings; no A2A bus | `code_generator.py:599-624`; `adversarial_suite.py:208-220` hardcodes `SEC-10=True` |
| **GAP-08** | **P1** | D06 | `knowledge_document` RAG is naive keyword set-intersection; zero embeddings/vector DB | `code_generator.py:148-172` |
| **GAP-09** | **P1** | D05 | MCP support is static JSON schema registration; zero live MCP client/transport | `discovery.py:19-191`, `tools/` empty |
| **GAP-10** | **P1** | D04, D11 | BYOK live `fetch` and `LLMJudgeHarness` are not wired to agent synthesis or live LLM judging | `src/byok.js`, `judge.py` (`HEURISTIC_LOCAL` only) |
| **GAP-11** | **P1** | D13, D14 | `AdversarialSuiteRunner` hardcodes `SEC-02/07/08/10`; `SandboxedLocalProcessRuntime` unused | `adversarial_suite.py:68-220`; `runner.py:30` uses `LocalProcessRuntime` |
| **GAP-12** | **P2** | D09 | Memory engineering is schema flags only (`StateSpec`); zero runtime memory store | `schema.py:71-72`, `guardrail_engine.py:218-224` |
| **GAP-13** | **P2** | D18 | `rollback.md` cites `factory rollback`, which is absent in `agent_factory/cli.py` | `rollback.md:4` vs `cli.py` (`lifecycle.py:57-76` unexposed) |
| **GAP-14** | **P2** | UX | Wizard lacks save/resume, dedicated Build/Deploy modules, and `#btnRestartWizard` leaks state | `ui/app.js:2195-2202`, `ui/index.html:1077` (`open` hardcoded) |
| **GAP-15** | **P2** | UX/A11y | Missing `<h1>`, modal `role="dialog"`/`Escape`, and keyboard handlers on clickable `<div>`s | `ui/index.html:145,777,1521,1557` |
| **GAP-16** | **P2** | D16 | Worker autoscaling is in-process simulation; `worker_daemon.py` has no task queue consumer | `scaling.js`, `autoscaler.py`, `worker_daemon.py` |
| **GAP-17** | **P2** | D10, D13 | 5 `red_team.py` probes blocked by missing `input_data` key rather than Base64/delimiter decode | `scripts/run_redteam.py` output (`RED-DIR-04`, `RED-IND-01..03`, `RED-OBF-01`) |
| **GAP-18** | **P3** | D12 | 5 JS security/eval modules lack unit tests; `lint-contracts.js` is syntax-only | `scripts/lint-contracts.js`, `test/` |
| **GAP-19** | **P3** | D01 | Triage & clarification rely on hardcoded keyword lists; no HTTP multi-turn clarifier | `intake.py:25-160`, `src/core.js:1373-1443` |
| **GAP-20** | **P3** | D17 | `generate-api-docs.js` only documents `src/core.js`; 7 empty top-level scaffold dirs remain | `scripts/generate-api-docs.js`; `tools/`, `contracts/`, `policies/`, etc. |
