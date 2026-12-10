# ADF Baseline Assessment (Stage 0)

**Assessment Date:** 2026-12-10  
**Baseline Report:** `ADF-end-to-end-test-report-2026-12-10.md.txt`  
**Repository:** Agent Development Factory (`agent-development-factory@0.5.0`)

## 1. Repository & Stack Inventory

| Layer | Implementation Location | Technology |
|---|---|---|
| Frontend UI & Client State | `ui/index.html`, `ui/app.js`, `ui/material.css` | Vanilla JS + Material 3 CSS |
| Node.js HTTP & API Server | `src/server.js`, `src/cli.js` | Node.js `node:http` (`v26.14.0`) |
| Node.js Core & Evaluators | `src/core.js`, `src/eval_judge.js`, `src/laya_bridge.js`, `src/guardrails.js`, `src/red_team.js` | Pure Node.js (zero runtime deps) |
| Node.js Observability & Sync | `src/telemetry.js`, `src/scaling.js`, `src/self_healing.js`, `src/sync.js`, `src/byok.js` | Pure Node.js |
| Python Workbench & Intake | `agent_factory/cli.py`, `agent_factory/control_plane/intake.py`, `agent_factory/specs/schema.py` | Python 3.14 (`pydantic`, `pyyaml`) |
| Python Code & Test Generators | `agent_factory/workbench/code_generator.py`, `agent_factory/workbench/test_generator.py`, `agent_factory/workbench/packager.py`, `agent_factory/workbench/workspace.py` | Python 3.14 |
| Python Evals & Sandbox Runtime | `agent_factory/evals/runner.py`, `agent_factory/evals/graders.py`, `agent_factory/runtime/sandbox.py` | Python 3.14 |
| Test Suites | `test/runner.js` (33 dual-run tests), `tests/*.py` (118 pytest tests), `test/ui/*.spec.js` (39 Playwright tests) | Node, Pytest, Playwright |

## 2. Baseline Test Execution
- `npm run lint` (`node scripts/lint-contracts.js`): **PASS** (all JS syntax, JSON fixtures, and schemas valid).
- `pytest -q`: **118 passed** in 4.63s.
- Baseline API & UI behavior matches the 10 Dec 2026 defect report:
  - `ui/index.html` line 1530 hardcodes `Verified Pre-Flight Gates: 7 of 9 Passed`.
  - `ui/index.html` line 1014 hardcodes `100 / 100 (Enterprise Ready)`.
  - `ui/index.html` line 1130 & `ui/app.js` line 2218 hardcode `rev-latest`; `ui/app.js` lines 2247–2248 hardcode `SYSTEM_STARTUP` and `CONSENSUS_GATE` audit lines.
  - `src/server.js` `/api/eval-judge` defaults to reading `deployments/develop_an_agent_that_analyzes` even for nonexistent `revisionId`s and returns `PROMOTED` (`1.00`) via `HEURISTIC_LOCAL`.
  - `src/server.js` `/api/workbench/build-pack` only passes `{ promptText }` to `agent_factory.cli`, discarding pattern, risk tier, permissions, and guardrails selected in Steps 2–3.
  - `agent_factory/workbench/code_generator.py` and `test_generator.py` select archetypes independently (`IntentRouterAgent` vs `data_anomaly` tests).
  - `agent_factory/workbench/packager.py` writes `checksums.sha256` with CRLF on Windows and omits `manifest.json` from the count/checksum parity.
  - `ui/app.js` persists `state.byok` (including raw `key`) in `localStorage.adf_byok_config` and uses `executeMockFallback` in `OFFLINE_MOCK` / `WEBVIEW`.

## 3. Working Capabilities to Preserve
- End-to-end brief-to-`.zip` bundle generation with server-assigned `project_id` and `sha256`.
- `agent_factory/runtime/sandbox.py` + `agent_factory/evals/graders.py` AST security scanning, secret detection, and execution trajectory recording.
- Input prompt-injection detection (`NeMoNistGuardrails.checkPromptInjection`).
- Explicit **Clear Session** (`#btnClearSession`) and `#requirementsEmptyRow` empty state.
