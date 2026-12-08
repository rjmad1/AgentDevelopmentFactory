# Security Policy

## Supported Versions
Only the latest commit on `main` (`>= 0.5.0`) receives security updates.

## Security Architecture & Invariants
1. **Zero-Spend Ceiling (`$0.00`):** Default execution uses `ADF_SPEND_CEILING_USD=0.00` (`LocalProcessRuntime` / `SandboxedLocalProcessRuntime`).
2. **Browser-Local BYOK:** External AI keys pasted in the UI are stored strictly in `localStorage` (`adf_byok_config`), never persisted to server disk or logs, and redacted in error paths.
3. **Production HMAC Requirement:** Set `ADF_ENV=production` and `ADF_HMAC_MASTER_KEY` (32+ byte secret) for strict `ApprovalGate` enforcement.
4. **Sandboxing & Quarantine:** `SandboxedLocalProcessRuntime` scrubs sensitive environment variables, blocks outbound proxy loops (`HTTP_PROXY=http://127.0.0.1:0`), enforces path containment (`assertRealFsContainment`), and AST-scans skills via `SkillQuarantine`.

## Reporting a Vulnerability
Do **not** open a public issue for security vulnerabilities. Report privately to the repository owner (`@rjmad1`) with steps to reproduce and impact details.
