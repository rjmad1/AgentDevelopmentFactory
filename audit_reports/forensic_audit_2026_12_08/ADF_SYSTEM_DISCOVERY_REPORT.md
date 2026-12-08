# ADF System Discovery Report (Phase 1)

**Target:** `D:\1_Hermes Working Folder_Directory\1_Projects\Agent Development Factory`  
**Baseline Commit:** `baba1df` (`main`)

---

## 1. Technology Stack & Entry Points

| Layer | Technology / Runtime | Entry Points |
| :--- | :--- | :--- |
| **Frontend UI** | Vanilla JS + HTML5 + Material Design 3 CSS (zero npm runtime deps) | `ui/index.html`, `ui/app.js`, `ui/material.css` |
| **Node.js Backend & CLI** | Node.js ESM (`"type": "module"`, `node:http`, `node:crypto`) | `src/server.js` (`:3000`), `src/cli.js` |
| **Python Control Plane & Workbench** | Python 3.11+ (`pydantic`, `pyyaml`, `jsonschema`, `pytest`) | `agent_factory/cli.py`, `agent_factory/scaling/worker_daemon.py` (`:8000`) |
| **Container & Free Hosting** | Docker (`python:3.11-slim` + Node 20), Render, K8s HPA, Cloudflare Tunnel | `Dockerfile`, `render.yaml`, `deploy/docker-compose.scaling.yml`, `deploy/k8s/hpa.yaml` |
| **CI/CD Pipelines** | GitHub Actions (5 workflows) | `.github/workflows/{ci,pipeline,docker-publish,docs,wiki-sync}.yml` |

---

## 2. REST API Endpoint Inventory

### Node.js Server (`src/server.js:161-748`)
- **Access & BYOK:** `GET /api/auth/status`, `GET /api/byok/providers`, `POST /api/byok/verify`, `POST /api/byok/test-prompt`
- **SRE & Health:** `GET /healthz`, `GET /readyz`, `GET /metrics`, `GET /api/health`
- **Intake & Design:** `POST /api/triage`, `POST /api/estimate`, `POST /api/guardrails`
- **Assurance & Evals:** `POST /api/sec-evals`, `POST /api/eval-gates`, `POST /api/eval-judge`, `GET /api/guardrails/audit`, `POST /api/guardrails/verify`, `POST /api/redteam/run`, `GET /api/redteam/report`
- **Operations & Telemetry:** `GET /api/traces`, `GET /api/traces/:id`, `GET /api/scaling`, `POST /api/scaling/simulate-spike`, `POST /api/heal/diagnose`, `POST /api/heal/repair`, `GET /api/sync/status`, `POST /api/sync/reconcile`, `GET /api/revisions`, `GET /api/events`

### Python Worker Daemon (`agent_factory/scaling/worker_daemon.py:32-113`)
- `GET /healthz`, `GET /readyz`, `GET /metrics` (Prometheus exposition on port `8000`)

---

## 3. Persistence, Databases & Empty Directories
- **SQLite:** `data/factory_state.db` (`TaskLedger` in `agent_factory/control_plane/task_ledger.py`); optional external `~/.laya/data/laya.db` (`LayaAdapter`).
- **JSON / JSONL:** `data/task_events.jsonl`, `data/capability_registry.json`, `store/rev-*/{manifest,evidence}.json`, `store/check_events.jsonl`, `reports/*.json`.
- **Empty Top-Level Directories (0 files):** `tools/`, `contracts/`, `policies/`, `registries/`, `evals/`, `adapters/`, `workflows/`, `evidence/`.

---

## 4. Existing System Architecture (Current State)

```mermaid
flowchart LR
  User["User / Browser"] --> UI["Material 3 UI (ui/index.html, ui/app.js)"]
  UI --> NodeAPI["Node.js HTTP Server (src/server.js :3000)"]
  NodeAPI --> NodeCore["Node Core, Guardrails, RedTeam, Heuristic Judge (src/*.js)"]
  NodeCore --> Store["store/rev-* & check_events.jsonl"]

  Operator["CLI / Pytest Operator"] --> PyCLI["Python CLI (agent_factory/cli.py)"]
  PyCLI --> PyCP["Control Plane: Intake, Orchestrator, Lifecycle"]
  PyCP --> SQLite["data/factory_state.db & task_events.jsonl"]
  PyCP --> Workbench["Workbench: CodeGen, TestGen, ReleasePackager"]
  Workbench --> Releases["workspaces/, releases/*.zip, deployments/*"]
  PyCLI --> PyEvals["Evals, Guardrails, Security, LayaAdapter"]
```
