# ADF Generated-Agent Quality Audit (Section 7)

**Inspected Packages:** `deployments/build_a_domain_agnostic_knowle/`, `workspaces/proj_596fe4b555/`, `workspaces/proj_aa59a7bd89/`

---

## 1. 25-Item Generated Output Checklist

| # | Artefact | Status | Evidence / Defect |
| :---: | :--- | :--- | :--- |
| 1 | Machine-readable spec | **Present (Drift)** | `agent.yaml` omits `risk_tier` in schema; output paths mismatch `src/agent.py` |
| 2–3 | Functional & Non-functional reqs | **Partial** | Embedded in `store/rev-*/manifest.json` (Node), not in deployment zip |
| 4–5 | Architecture docs & diagrams | **Missing** | Not emitted into deployment package |
| 6 | Source code (`src/agent.py`) | **Present** | Pure stdlib deterministic implementation; `__main__.py` import fragile |
| 7 | System prompts | **Missing** | No prompt artifact emitted |
| 8 | Tool & MCP contracts | **Partial** | Listed as string names in `agent.yaml:30-33`; mismatched with actual tools |
| 9–11 | Model / Knowledge / Memory configs | **Missing** | Not emitted into deployment package |
| 12 | Guardrail policies | **Missing** | `guardrail_policy.yaml` not bundled into release zip by `packager.py` |
| 13–14 | Eval datasets & scripts | **Missing** | `agent.yaml:51` points to `evals/standard_pack`; root `evals/` is empty |
| 15 | Unit tests (`tests/test_agent.py`) | **Present (Broken)** | `proj_596fe4b555` hardcodes absolute Windows workspace paths |
| 16–17 | Integration & E2E tests | **Missing** | Unit tests only |
| 18 | Security assessment | **Missing** | Not bundled in release zip |
| 19 | Dependency manifest (`requirements.lock`) | **Stub** | Hardcodes `# Pinned requirements\npytest==9.1.1` (`packager.py:59`) |
| 20–22 | Deploy / CI-CD / Observability configs | **Repo-level only** | Exist at repo root (`Dockerfile`, `render.yaml`), not per-agent bundle |
| 23–25 | Ops docs, Rollback runbook, Migration | **Partial (Broken)** | `rollback.md` cites nonexistent `factory rollback` CLI command |

---

## 2. Checksum & Consistency Failures Observed
- **SHA-256 Mismatch (`deployments/build_a_domain_agnostic_knowle/checksums.sha256`):** `ReleasePackager.package_release()` (`packager.py:48-50,72-75`) copies `__pycache__/` into staging and hashes `.pyc` files. On disk, `src/__pycache__/agent.cpython-314.pyc` has SHA-256 `2a79e6f3fb2d8bf0...` which fails verification against `checksums.sha256:8`.
- **Untracked Post-Deploy Artifacts:** `artifacts/knowledge_brief.md` and `artifacts/knowledge_index.json` exist in `deployments/build_a_domain_agnostic_knowle/` without entries in `manifest.json` (`file_count: 11` vs `13` non-cache files on disk).

---

## 3. Agent Generation Lifecycle

```mermaid
flowchart LR
  Intake["cmd_intake -> RequestIntake"] --> WS["WorkspaceManager (workspaces/proj_*)"]
  WS --> Build["cmd_build -> CodeGenerator + TestGenerator"]
  Build --> Test["cmd_test (pytest)"]
  Test --> Eval["cmd_eval -> EvaluationRunner"]
  Eval --> Pkg["cmd_package -> ReleasePackager (Bypasses ApprovalGate)"]
  Pkg --> Dep["cmd_deploy -> AgentLifecycleManager"]
```
