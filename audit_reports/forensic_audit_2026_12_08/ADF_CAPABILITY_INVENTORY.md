# ADF 18-Domain Capability Inventory

**Target:** `D:\1_Hermes Working Folder_Directory\1_Projects\Agent Development Factory`

| Domain | Key Evidence Paths & Symbols | Functional Status | Production-Ready? | Key Gaps |
| :--- | :--- | :--- | :--- | :--- |
| **01. Discovery & Requirements** | `agent_factory/control_plane/intake.py:25-328`, `src/core.js:1373-1443` | `PARTIALLY_IMPLEMENTED` | No | Keyword-only triage; no interactive HTTP clarification loop |
| **02. Agent Spec & Blueprinting** | `agent_factory/specs/schema.py:12-178`, `validator.py:24-120` | `IMPLEMENTED_AND_VERIFIED` | Yes (with drift) | `agent.schema.json` omits `risk_tier`; `agent.yaml` output path drift |
| **03. Architecture & Design** | `pattern_library.py:12-188`, `orchestrator.py:17-137`, `specs/adrs/` | `IMPLEMENTED_AND_VERIFIED` | Partial | Split-brain Node vs Python ledgers; CLI bypasses orchestrator |
| **04. Model & Provider Abstraction** | `adapters/{base,omniroute_adapter,hermes_adapter}.py`, `src/byok.js` | `PARTIALLY_IMPLEMENTED` | No | BYOK `fetch` not wired to agent synthesis or execution |
| **05. Tool, API & MCP Engineering** | `capability_registry.py:13-148`, `discovery.py:19-191`, `src/core.js:1214-1279` | `PARTIALLY_IMPLEMENTED` | No | Zero MCP client/transport; empty `tools/` directory |
| **06. Knowledge & Context** | `code_generator.py:62-249` (`KnowledgeDocumentAgent`) | `PARTIALLY_IMPLEMENTED` | No | Set-intersection keyword match only; no embeddings/vector DB |
| **07. Agent Implementation** | `code_generator.py:13-833`, `packager.py`, `skill_packager.py` | `PARTIALLY_IMPLEMENTED` | No | Fixed archetype templates only; hardcoded `pytest==9.1.1` |
| **08. Multi-Agent Collaboration** | `code_generator.py:578-667`, `schemas/hermes/*.schema.json` | `MOCKED_OR_SIMULATED` | No | `OrchestratorWorkerAgent` returns hardcoded stub strings; no A2A bus |
| **09. Memory Engineering** | `schema.py:71-72` (`StateSpec`), `guardrail_engine.py:218-224` | `DOCUMENTED_ONLY` | No | Boolean schema flags only; zero runtime agent memory store |
| **10. Guardrails, Safety & Gov** | `nemo_nist.py:1-639`, `reasoning_engine.py:1-448`, `src/guardrails.js` | `IMPLEMENTED_AND_VERIFIED` | Partial | Regex-bound injection/drift; audit hardcodes `G2/G3/G5/G6/G10` |
| **11. Evaluation Engineering** | `evals/{runner,graders,judge,metrics,release_gates,governance}.py` | `PARTIALLY_IMPLEMENTED` | Partial | `LLMJudgeHarness` has 0 LLM calls; `scripts/run_evals.py:93` crashes |
| **12. Testing & QA** | `tests/` (20 files), `test/runner.js`, `test/ui/*.spec.js` (13 files) | `IMPLEMENTED_AND_VERIFIED` | Partial | 5 JS security/eval files lack unit tests; lint is syntax-only |
| **13. Security & Compliance** | `security/{approval_gate,redactor,quarantine,red_team,threat_modeler}.py` | `PARTIALLY_IMPLEMENTED` | Partial | `AdversarialSuiteRunner` hardcodes `SEC-02/07/08/10`; `PolicyEnforcer` unused |
| **14. Deployment & Runtime** | `lifecycle.py`, `local_process.py`, `sandbox.py`, `Dockerfile`, `render.yaml` | `PARTIALLY_IMPLEMENTED` | Partial | `SandboxedLocalProcessRuntime` unused; no `rollback` CLI command |
| **15. Observability & Intelligence** | `observability/{tracer,logger}.py`, `src/telemetry.js`, `src/server.js:281` | `IMPLEMENTED_AND_VERIFIED` | Partial | In-memory spans; no persistent OTLP collector integration |
| **16. Optimization & Improvement** | `remediation/{engine,self_healing}.py`, `src/scaling.js`, `sync.py` | `PARTIALLY_IMPLEMENTED` | No | Worker autoscaling simulated; `RemediationEngine` not wired to CLI |
| **17. Docs & Knowledge Gen** | `docs/evergreen.py`, `scripts/generate-api-docs.js`, `docs/*` | `IMPLEMENTED_AND_VERIFIED` | Yes | Evergreen manifest fresh; JS docgen covers `src/core.js` only |
| **18. Lifecycle & Portfolio** | `lifecycle.py:13-92`, `capability_registry.py`, `src/core.js:524-1053` | `PARTIALLY_IMPLEMENTED` | Partial | Local zip deploy/rollback only; no portfolio analytics or CLI rollback |
