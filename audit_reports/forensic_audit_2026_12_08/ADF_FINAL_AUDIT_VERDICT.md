# ADF Final Audit Verdict (Section 15)

**Overall Maturity Score:** **2.56 / 5.0**  
**Classification:** **FUNCTIONAL FACTORY** *(End-to-end deterministic agent generation for fixed archetypes with material enterprise gaps)*

---

## Mandatory Verdict Questions (A–L)

- **A. Is this genuinely an Agent Development Factory?** **Yes (with narrow archetype scope).** It converts natural-language briefs into specs, working Python agents, pytest suites, eval reports, and zip deployments (`workspaces/proj_596fe4b555/`, `deployments/build_a_domain_agnostic_knowle/`).
- **B. Can it generate a complete agent from a natural-language requirement?** **Partially.** It handles `knowledge_document` and `data_anomaly` archetypes deterministically via keyword triage and templates, but cannot synthesize arbitrary domain logic or real multi-agent/RAG systems.
- **C. Does it generate evaluations and guardrails alongside the implementation?** **Yes.** `TestGenerator`, `EvalGenerator`, and `GuardrailEngine` emit pytest suites, golden datasets, and 10-layer YAML policies (`G1–G10`).
- **D. Are the evaluations executable and meaningful?** **Partially.** Pytest suites and `EvaluationRunner` (`14` graders + trace separation + `JudgeCalibrator`) execute cleanly, **but** `scripts/run_evals.py:93` currently crashes, `LLMJudgeHarness` makes zero LLM calls, and `test/evals/runner.js` uses `simulateCandidate()`.
- **E. Are guardrails enforced at runtime?** **Partially.** `ConstrainedReasoningEngine` (`nemo_nist.py`, `src/guardrails.js`) enforces regex/AST/path/budget rails when invoked, **but** `EvaluationRunner` defaults to `LocalProcessRuntime` instead of `SandboxedLocalProcessRuntime`, and `AdversarialSuiteRunner` hardcodes `SEC-02/07/08/10`.
- **F. Is it genuinely vendor-agnostic across models, frameworks and runtimes?** **No.** Abstract adapters exist (`adapters/base.py`, `src/byok.js`), but `.specify/` is Hermes-coupled, generated `src/agent.py` ignores model adapters, and `tests/test_agent.py` hardcodes Windows factory paths.
- **G. Can independent AI coding assistants consume its generated package?** **No (Blocked by P0 bugs).** `tests/test_agent.py:10,17` fails outside the original machine due to absolute paths, `__main__.py:4` fails `python -m src`, `checksums.sha256` fails on `.pyc`, and `rollback.md` cites a nonexistent `factory rollback` command.
- **H. Is the wizard sufficiently intuitive for non-technical users?** **Partially.** Accessibility (`axe-core` 2.2 AA) and self-service BYOK are strong, **but** View 1 packs 7+ decisions, technical jargon leaks in friendly mode, and page reload wipes wizard state.
- **I. Is the generated agent production-ready?** **No.** Fixed-archetype stdlib code works locally, but lacks real LLM/RAG/MCP integration, container-isolated execution, valid checksums, and spec-to-output consistency (`agent.yaml` vs `src/agent.py`).
- **J. Can the factory support enterprise-scale agent portfolios?** **No.** Worker autoscaling is in-process simulation (`worker_daemon.py` has no queue consumer), web APIs lack IAM/RBAC, and Node/Python ledgers are split-brain.
- **K. Five biggest architectural or product weaknesses:**
  1. **Dual-stack split-brain** (`src/server.js` vs `agent_factory/`).
  2. **Broken generated-package portability** (hardcoded paths in `tests/test_agent.py`, `.pyc` checksum mismatch, missing `factory rollback`).
  3. **CLI governance bypass** (`cli.py` skips `FactoryOrchestrator`, `ApprovalGate`, and `ReleaseGateVerifier`).
  4. **Prototype/mocked core AI capabilities** (keyword RAG, hardcoded `OrchestratorWorkerAgent` stubs, zero LLM judge calls, schema-only MCP).
  5. **Live script regression & disconnected modules** (`scripts/run_evals.py:93` crash; `SandboxedLocalProcessRuntime` & `governance.py` unused in production paths).
- **L. What must be fixed before the factory can be considered enterprise-ready?**
  1. Fix `test_generator.py` relative paths, `packager.py` `__pycache__` exclusion, `__main__.py` imports, and `scripts/run_evals.py:93`.
  2. Enforce `FactoryOrchestrator`, `ApprovalGate`, and `ReleaseGateVerifier` inside `agent_factory/cli.py` and expose `rollback`/`suspend`/`retire`.
  3. Unify Node `src/server.js` with the Python control plane and align `agent.schema.json` / `agent.yaml` with actual generated outputs.
  4. Wire `SandboxedLocalProcessRuntime`, live BYOK/LLM judging, real MCP client transport, and vector/hybrid RAG into generated agents.
