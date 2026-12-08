# ADF End-to-End Acceptance Test Plan & Observed Results (Section 8)

| Scenario | Execution Status | Observed Evidence | Blocking Gaps |
| :--- | :--- | :--- | :--- |
| **A. Basic Business Agent** | **PASS (Partial Governance)** | `workspaces/proj_596fe4b555` + `workspaces/proj_aa59a7bd89` generated; `pytest` `118 passed`; `EvaluationRunner` passes `knowledge_brief.md` | `cli.py` bypasses `FactoryOrchestrator`; `scripts/run_evals.py:93` crashes |
| **B. Multi-Agent Solution** | **FAIL (Mocked)** | `PatternLibrary.select_pattern_for_prompt` selects `ORCHESTRATOR_WORKER` | `_generate_orchestrator` returns hardcoded stub strings; no A2A runtime |
| **C. Vendor Migration** | **PARTIAL** | `agent.yaml` & `adapters/base.py` exist; `byok.js` supports 8 providers | Generated `src/agent.py` does not consume `ModelAdapter` or BYOK |
| **D. Tool-Enabled Agent (MCP)** | **PARTIAL** | `importMcpToolDefinition` writes to `capability_registry.json` | Zero live MCP stdio/SSE client or runtime tool invocation |
| **E. Knowledge-Enabled Agent** | **PARTIAL** | `KnowledgeDocumentAgent` ingests `.md`/`.txt` & refuses unknown tokens | Keyword set-intersection only; no vector DB/embeddings; no ACL retrieval |
| **F. Guardrail Validation** | **PASS (Heuristic)** | `scripts/run_redteam.py` `16/16` blocked; `test_nemo_nist_guardrails.py` passes | 5 probes blocked by schema key absence, not payload decoding |
| **G. Regression & Lifecycle** | **PARTIAL** | `AgentLifecycleManager` deploys & backs up `_prev`; `governance.py` unit-tested | `rollback`/`suspend`/`retire` missing from `cli.py`; `governance.py` unused in CLI |
| **H. Coding Assistant Handoff** | **FAIL (Broken Portability)** | `SKILL.md` is portable; `src/agent.py` uses stdlib | `tests/test_agent.py:10,17` hardcodes Windows path; `checksums.sha256` fails on `.pyc` |

---

## Reproducible Verification Commands
1. **Python Suite:** `pytest -q` -> **118 passed** (observed)
2. **Node Dual-Run Suite:** `npm run lint && npm test` -> **33 / 33 passed** in Run 1 & Run 2 (observed)
3. **Playwright UI/A11y/Responsive:** `npx playwright test --reporter=list` -> **37 passed** (observed)
4. **Red-Team CLI:** `python scripts/run_redteam.py` -> **16 / 16 blocked** (observed)
5. **Deep Eval CLI:** `python scripts/run_evals.py` -> **FAILED** (`AttributeError` at line 93, observed)
