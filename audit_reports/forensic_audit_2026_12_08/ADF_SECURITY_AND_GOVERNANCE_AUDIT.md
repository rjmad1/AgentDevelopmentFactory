# ADF Security & Governance Audit (Domains 10 & 13)

**Maturity:** Domain 10 Guardrails `3 / 5` · Domain 13 Security & Compliance `3 / 5`

---

## 1. Verified Security Primitives
- **HMAC Approval Gate (`agent_factory/security/approval_gate.py:24-67`):** Enforces `OWNER_APPROVED_<hmac>` for `MEDIUM`/`HIGH` risk. *(Caveat: falls back to ephemeral per-process key if `ADF_HMAC_MASTER_KEY` is unset.)*
- **Secret & PII Redaction (`redactor.py:9-44`, `nemo_nist.py:572-601`, `logger.py:110-130`):** Scrubs API keys (`sk-`, `AKIA`, `ghp_`, PEM, Bearer) and PII (SSN, credit cards, email) on inputs, outputs, and structured logs.
- **AST Skill Quarantine (`quarantine.py:15-58`):** Rejects `eval`, `exec`, `__import__`, `ctypes`, `winreg`, `os.system`.
- **Real Filesystem Containment (`src/core.js:41-82`, `sandbox.py:22-271`):** Canonicalizes paths and rejects symlinks/junctions.
- **Threat Modeler (`threat_modeler.py:30-113`):** Evaluates OWASP Agentic ASI01–ASI05 + FinOps ceiling (`$0.00`).

---

## 2. Critical Security & Governance Gaps
1. **CLI Governance Bypass:** `agent_factory/cli.py:226` (`cmd_package`) defaults `token = args.token or "AUTO_APPROVED_LOW_RISK"` and never calls `ApprovalGate.verify_token()` or `FactoryOrchestrator.advance_stage()`.
2. **Stubbed Adversarial Checks (`adversarial_suite.py:68-220`):** `SEC-02`, `SEC-07`, `SEC-08`, and `SEC-10` in Python `AdversarialSuiteRunner` ignore `transcript` and hardcode `passed = True`.
3. **Regex-Only Injection & Red-Team Masking (`red_team.py`):** In live execution (`python scripts/run_redteam.py`), `16/16` probes blocked, **but 5 probes (`RED-DIR-04`, `RED-IND-01..03`, `RED-OBF-01`) were blocked solely by missing schema key `'input_data'`** rather than payload-specific indirect-injection or Base64 decoding.
4. **Unused `SandboxedLocalProcessRuntime` & `PolicyEnforcer`:** `EvaluationRunner` uses `LocalProcessRuntime` instead of `SandboxedLocalProcessRuntime` (`sandbox.py`); `PolicyEnforcer` (`policy.py`) has 0 production callers.
5. **Hardcoded Audit Layers (`guardrail_engine.py:161-232`):** `audit_guardrail_coverage` marks `G2, G3, G5, G6, G10` as `ATTACHED` unconditionally.
6. **Zero Auth / RBAC on Web API:** Intentionally open ecosystem (`authRequired: false`), suitable for local/BYOK single-tenant use, but lacks enterprise IAM/RBAC for multi-tenant admin operations.
