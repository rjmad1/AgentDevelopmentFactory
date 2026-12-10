# ADF Acceptance Test Results

**Execution Date:** 2026-12-10  
**Scope:** Post-remediation verification across Node.js, Python (`pytest`), and Chromium Playwright E2E suites.

## 1. Automated Suite Summary
| Suite | Command | Result |
|---|---|---|
| Contract & Syntax Linter | `npm run lint` | **PASS** (all JS files, JSON fixtures, and Hermes schemas clean) |
| Node.js Dual-Run Unit & API Suite | `npm test` | **33 passed, 0 failed, 0 blocked** (Run 1 & Run 2 identical) |
| Python Core, Workbench & Acceptance Suite | `pytest -q` | **119 passed** (including `tests/test_remediation_acceptance.py`) |
| Playwright E2E Browser & API Suite | `npx playwright test --reporter=list` | **46 passed** (including `test/ui/remediation_acceptance.spec.js`) |

## 2. Acceptance Criteria Matrix (Original 10 + Extended Controls)
| # | Scenario | Status | Evidence |
|---|---|---|---|
| 1 | Signoff dialog matches `/api/eval-gates` | **PASS** | `remediation_acceptance.spec.js` test #4 (`0 of 9 Passed`) |
| 2 | Judge returns `NOT_RUN` for missing revision & fails broken candidate | **PASS** | `remediation_acceptance.spec.js` test #1 |
| 3 | Download screen surfaces `FAILED_QUALITY_GATES` / `DEV_ONLY_FAILED_GATES` | **PASS** | `ui/app.js:buildAndDownloadAgentPack` + `src/server.js` |
| 4 | Support brief extracts brief-specific `PROPOSED` rules (never auto-`CONFIRMED`) | **PASS** | `remediation_acceptance.spec.js` test #4 |
| 5 | Support brief generates runnable `SupportTriageAgent`, matching tests & fixtures | **PASS** | `tests/test_remediation_acceptance.py` |
| 6 | `checksums.sha256` uses LF-only line endings (`\r\n` absent) & matches `file_count` | **PASS** | `tests/test_remediation_acceptance.py` |
| 7 | Operator pattern, tier, permission, and approval choices propagate & escalate | **PASS** | `tests/test_remediation_acceptance.py` (`T2+`, `confidential`) |
| 8 | Different briefs produce distinct triage verdicts (`DETERMINISTIC_SCRIPT`, `HITL_WORKFLOW`, `SPECIALIST_ORCHESTRATION`) | **PASS** | `remediation_acceptance.spec.js` test #2 |
| 9 | Reload restores persisted project brief, rules, and build state | **PASS** | `remediation_acceptance.spec.js` test #5 |
| 10 | Rail tester flags outside-policy refunds, INR >10,000, and card/address PII | **PASS** | `remediation_acceptance.spec.js` test #3 |
| 11 | BYOK keys are not persisted in `localStorage` | **PASS** | `remediation_acceptance.spec.js` test #5 |
| 12 | Unknown API endpoint returns 404 (no fabricated pass) | **PASS** | `remediation_acceptance.spec.js` test #6 |
| 13 | Offline simulation fails closed (`NOT_RUN_OFFLINE` / `SIMULATION_NOT_VERIFIED`) | **PASS** | `ui/app.js:executeMockFallback` |
| 14 | Nginx brief builds `NginxLogParserAgent` (`llm_calls_made == 0`) with distinct code/tests | **PASS** | `tests/test_remediation_acceptance.py` |
