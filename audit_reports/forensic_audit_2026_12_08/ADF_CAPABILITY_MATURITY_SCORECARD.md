# ADF Capability Maturity Scorecard

**Scoring Scale:** `0` Non-existent · `1` Conceptual · `2` Partial · `3` Functional · `4` Enterprise-ready · `5` Optimized

| Domain ID | Domain Name | Status | Maturity (0–5) | Risk Level | Blocking Gap |
| :---: | :--- | :--- | :---: | :---: | :--- |
| **D01** | Discovery & Requirements | `PARTIALLY_IMPLEMENTED` | **3** | Medium | Keyword-only heuristics; no multi-turn HTTP clarification |
| **D02** | Agent Spec & Blueprinting | `IMPLEMENTED_AND_VERIFIED` | **4** | Low | `agent.schema.json` missing `risk_tier`; output path drift |
| **D03** | Architecture & Design | `IMPLEMENTED_AND_VERIFIED` | **3** | High | Split-brain Node vs Python ledgers; CLI bypasses orchestrator |
| **D04** | Model & Provider Abstraction | `PARTIALLY_IMPLEMENTED` | **3** | High | BYOK & adapters disconnected from agent synthesis/runtime |
| **D05** | Tool, API & MCP Engineering | `PARTIALLY_IMPLEMENTED` | **2** | High | No live MCP client/transport; empty `tools/` |
| **D06** | Knowledge & Context Engineering | `PARTIALLY_IMPLEMENTED` | **1** | High | Naive keyword set-intersection; no embeddings or vector DB |
| **D07** | Agent Implementation Engineering | `PARTIALLY_IMPLEMENTED` | **3** | High | Fixed archetype templates; hardcoded test paths |
| **D08** | Multi-Agent Collaboration | `MOCKED_OR_SIMULATED` | **1** | High | Hardcoded stub strings; no A2A message bus or runtime |
| **D09** | Memory Engineering | `DOCUMENTED_ONLY` | **1** | Medium | Schema flags only; zero runtime memory store |
| **D10** | Guardrails, Safety & Governance | `IMPLEMENTED_AND_VERIFIED` | **3** | Medium | Regex-only detection; `audit_guardrail_coverage` hardcodes layers |
| **D11** | Evaluation Engineering | `PARTIALLY_IMPLEMENTED` | **3** | High | Zero LLM judge calls; `scripts/run_evals.py:93` crashes |
| **D12** | Testing & QA | `IMPLEMENTED_AND_VERIFIED` | **3** | Medium | 5 JS security/eval modules lack unit tests; syntax-only lint |
| **D13** | Security & Compliance | `PARTIALLY_IMPLEMENTED` | **3** | High | `AdversarialSuiteRunner` hardcodes `SEC-02/07/08/10` |
| **D14** | Deployment & Runtime | `PARTIALLY_IMPLEMENTED` | **3** | High | `SandboxedLocalProcessRuntime` unused; `.pyc` checksum failure |
| **D15** | Observability & Intelligence | `IMPLEMENTED_AND_VERIFIED` | **3** | Low | In-memory trace store; no persistent OTLP backend |
| **D16** | Optimization & Improvement | `PARTIALLY_IMPLEMENTED` | **2** | Medium | Simulated autoscaling; `RemediationEngine` not wired to CLI |
| **D17** | Documentation & Knowledge Gen | `IMPLEMENTED_AND_VERIFIED` | **4** | Low | `generate-api-docs.js` covers `src/core.js` only |
| **D18** | Agent Lifecycle & Portfolio | `PARTIALLY_IMPLEMENTED` | **3** | Medium | `rollback`/`suspend`/`retire` not exposed in `cli.py` |

**Mean Maturity Score:** **2.56 / 5.0** (`FUNCTIONAL FACTORY` with material enterprise gaps)

---

## Capability Coverage Heatmap

```mermaid
flowchart LR
  subgraph Mature["Maturity 4 (Enterprise-Ready)"]
    D02["D02 Spec & Blueprint (4)"]
    D17["D17 Documentation (4)"]
  end
  subgraph Functional["Maturity 3 (Functional w/ Gaps)"]
    D01["D01 Intake (3)"]
    D03["D03 Architecture (3)"]
    D04["D04 Models/BYOK (3)"]
    D07["D07 Codegen (3)"]
    D10["D10 Guardrails (3)"]
    D11["D11 Evals (3)"]
    D12["D12 Testing (3)"]
    D13["D13 Security (3)"]
    D14["D14 Runtime (3)"]
    D15["D15 Observability (3)"]
    D18["D18 Lifecycle (3)"]
  end
  subgraph Partial["Maturity 1-2 (Stub / Prototype)"]
    D05["D05 MCP/Tools (2)"]
    D16["D16 Scaling/Opt (2)"]
    D06["D06 RAG/Knowledge (1)"]
    D08["D08 Multi-Agent (1)"]
    D09["D09 Memory (1)"]
  end
```
