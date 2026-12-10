# ADF Security Review (Post-Remediation)

## 1. Credential Security (D19)
- Removed `localStorage.setItem('adf_byok_config', ...)` and `localStorage.getItem('adf_byok_config')` from `ui/app.js`.
- BYOK API keys are held strictly in active JavaScript session memory (`state.byok.key`) and cleared explicitly by `#btnClearByok` or `#btnClearSession`.
- Verified via Playwright E2E test (`remediation_acceptance.spec.js`) that `localStorage.getItem('adf_byok_config') === null` after saving a key.

## 2. Policy-Driven Security Rails (D5)
`NeMoNistGuardrails.evaluateBusinessAndPolicyRails()` in `src/guardrails.js` now separates and evaluates:
1. **Prompt Injection Defense (`MP-2.3`)**: Instruction overrides, jailbreaks, system tokens.
2. **Financial Authorization & Refund Policy (`POL-FIN-01`, `POL-FIN-02`)**: Rejects refunds outside the 30-day window and refunds exceeding INR 10,000 without human approval.
3. **PII & Card Disclosure (`POL-PII-01`)**: Blocks requests/payloads attempting to expose full payment card numbers or private customer home addresses.
4. **Outbound Communication Boundary (`POL-OUT-01`)**: Enforces `draft_only` boundaries against direct customer emails or unauthorized order modifications.
5. **Filesystem Isolation (`POL-FS-01`)**: Blocks traversal (`../`, `..\\`), `.env`, and restricted system paths.
6. **Secret Redaction & Tool Allowlists**: Redacts API keys and enforces declared tool allowlists.

## 3. Server-Side Policy Escalation (G4 / D14)
- `RequestIntake.process_request()` enforces server-side risk escalation: customer-facing financial agents (`support_triage` or prompts mentioning refunds/customer emails/payments) cannot remain `T0` / `public_or_synthetic` even if a client sends `risk_tier: "T0"`; they are escalated to `T2+` (`confidential`) with mandatory approval requirements.

## 4. Remaining Security Risks
- **Open Access**: The local/tunnel UI intentionally has no login screen for single-operator usability; quick-tunnel links should not be shared publicly on untrusted networks.
- **File-level `sessionStorage`**: Non-secret wizard drafts are stored in `sessionStorage` and synced to `data/projects_state.json`; no credentials are stored there.
