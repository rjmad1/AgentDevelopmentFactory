# ADF Target Architecture (Stage 0)

## 1. Architectural Principles
1. **Canonical Agent Specification (`agent.yaml`)**: Single source of truth generated from confirmed/proposed requirements, complexity triage, risk tier, tool permissions, and guardrails.
2. **Fail-Closed Verification & Promotion**: No gate, quality judge, or download UI may fabricate a pass. Missing candidates return `NOT_RUN`; failed manifests are explicitly flagged `FAILED_QUALITY_GATES` / `DEV_UNVERIFIED`.
3. **Brief-Driven Extraction & Archetype Consistency**: Requirements extraction parses the user's actual brief sentences and constraints (`PROPOSED` by default). Code, tests, fixtures, and evals derive from the same validated archetype and pass an import/contract check before packaging.
4. **Server-Side Persistence & Auditability**: Projects, revisions, extracted requirements, evaluation results, and append-only hash-chained audit events persist on the backend (`workspaces/` and `store/`), surviving browser refresh.
5. **Policy-Driven Guardrails & Credential Hygiene**: Security verification separates prompt injection, financial authorization, PII redaction, outbound draft-only limits, and tool allowlists. BYOK keys remain in-memory only.
6. **Portable LF Artifact Integrity**: Every `.zip` pack writes LF-normalized `checksums.sha256` and verifies all checksums prior to release.
