# ADF Executive Audit Summary & Consolidated Dashboard

**Audit Date:** 2026-12-08 | **Target Baseline:** Git commit `baba1df` (`main`) | **Mode:** Read-Only Forensic Audit

---

## 1. Executive Summary

The **Agent Development Factory (ADF)** (`agent-development-factory` v`0.5.0`) is a dual-stack (**Node.js ESM + Python 3.11+**) agent-authoring, governance, and verification platform. It combines a Material Design 3 web UI (`ui/index.html`, `src/server.js`) with a Python workbench/control plane (`agent_factory/`) capable of intake triage, declarative YAML/JSON specification (`UniversalAgentSpec`), template-based Python agent synthesis, deterministic pytest/eval generation, NeMo/NIST-inspired runtime guardrails, and local zip packaging/deployment.

However, forensic inspection and live execution confirm **material architectural and operational gaps** between documented claims and actual runtime behavior:
1. **Dual-Stack Split-Brain:** The Node.js UI/server (`src/server.js`, `store/rev-*`) does not invoke the Python control plane (`agent_factory/cli.py`, `data/factory_state.db`, `SandboxedLocalProcessRuntime`).
2. **Broken Generated-Package Portability:** `deployments/build_a_domain_agnostic_knowle/tests/test_agent.py` embeds hardcoded absolute Windows paths (`D:\1_Hermes...`), `__main__.py` uses non-package relative imports, `checksums.sha256` fails on stale `.pyc` files, and `rollback.md` cites a nonexistent `factory rollback` CLI command.
3. **Simulated / Template-Bound Core Engines:** `CodeGenerator` only synthesizes fixed deterministic Python archetypes; `knowledge_document` RAG is set-intersection keyword matching; multi-agent `OrchestratorWorkerAgent` returns hardcoded stub strings; `LLMJudgeHarness` performs zero LLM calls (`HEURISTIC_LOCAL`); and MCP support is static JSON schema registration with no MCP protocol client.
4. **Live Script Regression:** `python scripts/run_evals.py` crashes with `AttributeError: 'list' object has no attribute 'get'` at line 93 when formatting `grader_details["trials"]`.

**Overall Verdict:** **FUNCTIONAL FACTORY** (Overall Maturity: **2.5 / 5.0**) — End-to-end deterministic agent generation for fixed archetypes works locally, with material gaps in portability, semantic RAG, multi-agent runtime, live MCP, and cross-stack unification.

---

## 2. Consolidated Audit Dashboard (Section 14)

| Metric | Value | Evidence / Notes |
| :--- | :--- | :--- |
| **Total Capability Domains Assessed** | **18** (Domains 01–18) | Audited against codebase + real artifacts |
| **Implemented & Verified Domains** | **3** (Domains 02, 17, 18) | Spec/Schema (`4.0`), Docs (`4.0`), Deployment/CI (`4.0`) |
| **Partially Implemented Domains** | **12** (Domains 01, 03, 04, 05, 07, 10, 11, 12, 13, 14, 15, 16) | Range `2.0–3.5 / 5.0` |
| **Conceptual / Stub-Only Domains** | **3** (Domains 06, 08, 09) | Knowledge/RAG (`1.0`), Multi-Agent (`1.0`), Memory (`1.0`) |
| **Missing Capabilities (0/5 Domains)** | **0 domains** (multiple sub-capabilities missing) | e.g., Live MCP client, Vector DB, OS-level container sandbox |
| **Broken Capabilities Observed** | **3** | `scripts/run_evals.py:93` crash, `test_agent.py` hardcoded paths, `checksums.sha256` `.pyc` mismatch |
| **Average Capability Maturity** | **2.56 / 5.0** | Mean across all 18 domain maturity scores |
| **Wizard Completeness** | **7 / 12 steps** full, **3** partial, **2** missing | Missing save/resume & dedicated Build/Deploy steps |
| **Vendor-Agnosticity Score** | **2.5 / 5.0** | `AgentAdapter` interfaces exist; generated bundles leak absolute factory paths |
| **Generated-Agent Quality Score** | **2.0 / 5.0** | Working stdlib agent code, but spec-to-output drift & broken checksums |
| **Security & Governance Maturity** | **3.0 / 5.0** | Strong crypto/AST/redaction primitives; `AdversarialSuiteRunner` stubs 4 checks |
| **Evaluation Coverage** | **3.5 / 5.0** | 14 graders, kappa calibrator, trace separation; 0 LLM judge calls |
| **E2E Acceptance Scenarios (A–H)** | **2 Pass, 4 Partial, 2 Fail** | Scenarios B (Multi-Agent) & H (Assistant Handoff) fail |
| **Gap Distribution (P0 / P1 / P2 / P3)** | **4 P0 / 7 P1 / 6 P2 / 3 P3** (20 total) | See `ADF_GAP_AND_RISK_REGISTER.md` |
| **Overall Enterprise Readiness** | **NOT ENTERPRISE-READY (FUNCTIONAL FACTORY)** | Blocked by P0 portability, CLI bypass, and `run_evals.py` crash |

---

## 3. Baseline Test Execution Summary

| Suite | Command | Result | Notes |
| :--- | :--- | :--- | :--- |
| **Python Unit & Integration** | `pytest -q` | **118 passed** (0 failed) | Executed cleanly under Python 3.14 env |
| **Node.js Contract & Dual-Run** | `npm run lint && npm test` | **33 / 33 passed** (Run 1 & Run 2) | Dual repeatability verified |
| **Playwright UI, A11y & Responsive** | `npx playwright test` | **37 passed** (0 failed) | Light/dark WCAG 2.2 AA & 7 viewports pass |
| **Deep Eval CLI Script** | `python scripts/run_evals.py` | **FAILED (`AttributeError`)** | Crashes at `scripts/run_evals.py:93` on `trials` list |
| **Red-Team CLI Script** | `python scripts/run_redteam.py` | **16 / 16 blocked** (100%) | 5 probes blocked by schema key absence, not payload decode |
