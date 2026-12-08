# ADF Architecture Assessment (Phase 2)

**Target:** `D:\1_Hermes Working Folder_Directory\1_Projects\Agent Development Factory`

---

## 1. Separation of Concerns Analysis

| Architectural Layer | Actual Implementation | Separation Rating | Key Findings |
| :--- | :--- | :--- | :--- |
| **UX & Presentation** | `ui/index.html`, `ui/app.js`, `ui/material.css` | **Good** | Clean static M3 UI with REST & WEBVIEW dual-mode |
| **Wizard & Requirements** | `ui/app.js` + `intake.py` + `src/core.js` | **Partial** | Keyword-only triage; duplicated between Node and Python |
| **Spec & Blueprint Engine** | `agent_factory/specs/schema.py`, `validator.py`, `agent.schema.json` | **Strong** | Schema drift: `risk_tier` missing in `agent.schema.json` |
| **Architecture & Codegen** | `pattern_library.py`, `code_generator.py` | **Partial** | Hardcoded archetype templates; stubbed multi-agent patterns |
| **Model & Provider Abstraction** | `adapters/base.py`, `omniroute_adapter.py`, `src/byok.js` | **Partial** | BYOK live test isolated to Node modal; disconnected from codegen/runtime |
| **Tool & MCP Integration** | `capability_registry.py`, `discovery.py`, `importMcpToolDefinition` | **Weak** | Registry metadata only; zero MCP protocol runtime |
| **Knowledge & Memory** | `_generate_knowledge_document_agent`, `StateSpec` | **Weak** | Naive set-intersection search; zero runtime memory store |
| **Guardrails & Governance** | `nemo_nist.py`, `reasoning_engine.py`, `src/guardrails.js` | **Good** | Strongest subsystem, though regex-bound and duplicated across stacks |
| **Evaluation & Testing** | `evals/*`, `src/eval_judge.js`, `test/evals/runner.js` | **Moderate** | Strong deterministic graders & trace separation; zero LLM judge calls |
| **Deployment & Runtime** | `lifecycle.py`, `local_process.py`, `sandbox.py`, `Dockerfile` | **Partial** | `SandboxedLocalProcessRuntime` unused in production; `cli.py` bypasses orchestrator |

---

## 2. Critical Architectural Weaknesses
1. **Split-Brain Control Plane:** Node (`src/server.js`) and Python (`agent_factory/`) duplicate guardrails, red-teaming, judge, telemetry, and self-healing without a unified IPC bridge.
2. **CLI Governance Bypass:** `agent_factory/cli.py` writes directly to `TaskLedger` without enforcing `FactoryOrchestrator.advance_stage()`, `ApprovalGate.verify_token()`, or `ReleaseGateVerifier`.
3. **Disconnected Primitives:** High-value modules (`SandboxedLocalProcessRuntime`, `governance.py`, `RedTeamHarness`, `PolicyEnforcer`) have zero production callers.

---

## 3. Target-State Architecture

```mermaid
flowchart TB
  UI["Unified Wizard UI (8 Modules)"] --> Gateway["Single API Gateway / Control Plane"]
  Gateway --> SpecEngine["Canonical UniversalAgentSpec + Schema Validator"]
  SpecEngine --> Synth["LLM + Template Code/Test/Eval Synthesizer"]
  Synth --> MCP["Live MCP Client & Tool Registry"]
  Synth --> Memory["Pluggable Vector/RAG + Episodic Memory"]
  Gateway --> Sandbox["Container / OS-Isolated Execution Runtime"]
  Sandbox --> Judge["Calibrated LLM + Deterministic Grader Pipeline"]
  Judge --> Gates["Mandatory Fail-Closed 9 Release Gates + HITL"]
  Gates --> Deploy["Signed Portable Bundle -> Docker / K8s / Cloud"]
```
