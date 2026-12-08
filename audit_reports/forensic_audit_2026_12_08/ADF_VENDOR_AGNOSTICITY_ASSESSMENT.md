# ADF Vendor-Agnosticity & Portability Assessment

**Score:** **2.5 / 5.0** | **Status:** `PARTIALLY_IMPLEMENTED`

---

## 1. Architectural Portability Matrix

| Dimension | Evidence | Assessment |
| :--- | :--- | :--- |
| **Spec Independence** | `agent_factory/specs/schema.py`, `specs/contracts/agent.schema.json` | **Portable** — Declarative `UniversalAgentSpec` YAML/JSON |
| **Model Adapter Abstraction** | `agent_factory/adapters/base.py:9-26`, `omniroute_adapter.py`, `src/byok.js` | **Partial** — Clean ABCs, but not wired into generated `src/agent.py` |
| **Harness Independence** | `.specify/integration.json:4-15` | **Coupled** — Hardcodes `"installed_integrations": ["hermes"]` |
| **Generated Agent Code** | `deployments/build_a_domain_agnostic_knowle/src/agent.py` | **Portable** — Pure Python stdlib; zero `agent_factory` imports |
| **Generated Test Suite** | `deployments/build_a_domain_agnostic_knowle/tests/test_agent.py:10,17` | **BROKEN** — Hardcodes `D:\1_Hermes...\workspaces\proj_596fe4b555\src` |
| **Package Entrypoint** | `deployments/build_a_domain_agnostic_knowle/src/__main__.py:4` | **BROKEN** — `from agent import run_agent` fails under `python -m src` |
| **Skill Export** | `agent_factory/workbench/skill_packager.py:16-101` | **Portable** — Standard `SKILL.md` (`agentskills.io`) |

---

## 2. AI Coding Assistant Interoperability Verdict
Can an independent AI coding assistant (Claude Code, Codex, Antigravity) consume `deployments/build_a_domain_agnostic_knowle/` without ADF internals?
- **NO (Current State):**
  1. Running `pytest` in an external environment fails immediately due to hardcoded Windows absolute paths in `tests/test_agent.py:10,17` (emitted by `test_generator.py:98,105`).
  2. `rollback.md:4` instructs `Run factory rollback build_a_domain_agnostic_knowle`, which fails because `agent_factory/cli.py` has no `rollback` subcommand.
  3. `checksums.sha256` fails verification on `src/__pycache__/agent.cpython-314.pyc`.

---

## 3. Model & Provider Abstraction

```mermaid
flowchart TB
  BYOK["Node BYOK UI (src/byok.js: 8 Providers)"] -.->|"Smoke Test Only"| Cloud["Gemini / Groq / OpenRouter / Mistral / HF"]
  PyAdapters["Python Adapters (adapters/base.py)"] --> Omni["OmniRouteModelAdapter (:20128)"]
  PyAdapters --> Hermes["HermesHarnessAdapter (CLI)"]
  PyAdapters --> Laya["LayaAdapter (SQLite laya.db)"]
  GenAgent["Generated src/agent.py"] -->|"Pure Stdlib (No LLM Wired)"| Local["Deterministic Local Logic"]
```
