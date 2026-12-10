# ADF Remediation Changelog

**Date:** 2026-12-10

## Summary of Changes

### Frontend (`ui/index.html`, `ui/app.js`)
- Removed hardcoded `7 of 9 Passed` in `#hitlModal` (`#hitlGatesSummary`) and wired it to `/api/eval-gates` (`state.lastGateReport`).
- Replaced static `100 / 100 (Enterprise Ready)` scorecard with dynamic `#maturityScoreValue` defaulting to `NOT_ASSESSED`.
- Removed static `rev-latest` revision card and fabricated `SYSTEM_STARTUP`/`CONSENSUS_GATE` audit events; wired `loadRevisions()` and `loadEvents()` to honest empty/unavailable states.
- Replaced substring rule pools (`"shipping" -> "ip"`) with `extractBriefRequirements()` extracting brief-specific constraints as `PROPOSED` (never auto-`CONFIRMED`).
- Derived complexity badge, Step 2 pattern, and Step 3 risk tier from authoritative `/api/triage` response.
- Updated `buildAndDownloadAgentPack()` to send full build specification (`executionPattern`, `riskTier`, `permissionLevel`, `targetPlatform`, `approvalRequired`) and render manifest `evaluationStatus`, `efficacyScore`, `passedGates`, `failedGates`, `securityStatus`, and `promotionEligibility` (marking failed builds `DEV_ONLY_FAILED_GATES`).
- Persisted full wizard & project state to `/api/projects` + `sessionStorage`; removed `localStorage.adf_byok_config` plaintext key storage.
- Made `executeMockFallback()` fail-closed (`NOT_RUN_OFFLINE` / `SIMULATION_NOT_VERIFIED`).
- Removed unsupported `Air-Gapped Ready` and anomaly-specific default input copy.

### Backend (`src/server.js`, `src/core.js`, `src/eval_judge.js`, `src/guardrails.js`)
- `src/eval_judge.js` & `/api/eval-judge`: Removed fallback to `deployments/develop_an_agent_that_analyzes`; nonexistent revisions or empty candidates return `NOT_RUN` (`promoted: false`). Broken/placeholder outputs fail below threshold.
- `src/core.js`: Upgraded `triageSolutionComplexity()` with multi-factor classification (`DETERMINISTIC_SCRIPT`, `SINGLE_AGENT`, `HITL_WORKFLOW`, `SPECIALIST_ORCHESTRATION`, `HIGH_RISK_AUTONOMOUS`). Enriched `evaluateReleaseGates()` with `gateId`, `executionStatus`, `timestamp`, `evidenceRef`, `failureReason`, `remediationGuidance`.
- `src/guardrails.js` & `/api/guardrails/verify`: Added `evaluateBusinessAndPolicyRails()` checking refund window, INR 10,000 financial threshold, card/address PII disclosure, draft-only outbound limits, and filesystem isolation.
- `src/server.js`: Added hash-chained `appendAuditEvent()` to `store/check_events.jsonl`, `/api/projects` & `/api/projects/:id` persistence, workspace revision listing in `/api/revisions`, and manifest evaluation metadata in `/api/workbench/build-pack`.

### Python Workbench (`agent_factory/`)
- `agent_factory/control_plane/intake.py`: Added `support_triage` and `log_parser` archetypes, `spec_overrides` support, and server-side escalation preventing customer financial agents from remaining `T0` / `public_or_synthetic`.
- `agent_factory/workbench/code_generator.py` & `test_generator.py`: Added matching `SupportTriageAgent` and `NginxLogParserAgent` code, fixtures, and acceptance tests.
- `agent_factory/cli.py`: Unified `cmd_build` archetype selection and added in-build `pytest` contract validation.
- `agent_factory/evals/runner.py`: Added `support_triage` and `log_parser` evaluation grading.
- `agent_factory/workbench/packager.py`: Enforced LF (`\n`) `checksums.sha256`, self-verification before zipping, bundled `guardrails.yaml` & `README_SETUP.md`, fixed standalone `rollback.md`, and aligned `manifest.json` `file_count`.
