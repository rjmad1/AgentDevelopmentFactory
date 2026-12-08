# ADF Deployment & Operations Audit (Domains 14, 15, 16, 18)

**Maturity:** Runtime `3/5` · Observability `3/5` · Optimization/Scaling `2/5` · Lifecycle/Ops `4/5`

---

## 1. Deployment, Scaling & Lifecycle Findings
- **Container & Cloud Assets:** `Dockerfile` (Node 20 + Python 3.11-slim, non-root `10001`), `render.yaml`, `deploy/docker-compose.scaling.yml` (with Jaeger, Prometheus, Cloudflared), `deploy/k8s/hpa.yaml` (HPA 2–16 pods), and 5 GitHub Actions workflows (`.github/workflows/`).
- **Local Lifecycle (`lifecycle.py:13-92`):** `deploy_release` extracts zips to `deployments/<agent>/` and backs up `<agent>_prev/`. However, `rollback()`, `suspend()`, and `retire()` are **not exposed in `agent_factory/cli.py`**.
- **Simulated Autoscaling (`scaling.js`, `autoscaler.py`, `worker_daemon.py`):** Worker pools operate strictly in-process (`queue.Queue` / Promises); `worker_daemon.py:8000` serves `/healthz`, `/readyz`, `/metrics` with no external job queue or HTTP dispatch endpoint.
- **Observability (`tracer.py`, `logger.py`, `src/telemetry.js`):** W3C `TraceContext`, Jaeger JSON export, Prometheus `/metrics`, and `SecretRedactor` scrubbing on logs work cleanly in-memory/JSONL, without an active OTLP collector sink.

---

## 2. Multi-Agent Orchestration (Current vs Target)

```mermaid
flowchart LR
  subgraph Current["Current State (Stubbed)"]
    Req["Prompt -> PatternLibrary"] --> Gen["CodeGenerator._generate_orchestrator"]
    Gen --> Stub["OrchestratorWorkerAgent (Hardcoded Mock Strings)"]
  end
  subgraph Target["Required Target State"]
    Sup["Supervisor Runtime"] --> Bus["Typed A2A Message Bus + Shared Memory"]
    Bus --> W1["Worker 1 (Scoped Tools)"]
    Bus --> W2["Worker 2 (Scoped Tools)"]
    Sup --> Trace["Cross-Agent W3C TraceContext"]
  end
```

---

## 3. Deployment & Operational Lifecycle

```mermaid
flowchart LR
  Pkg["ReleasePackager (.zip + checksums.sha256)"] --> Deploy["AgentLifecycleManager.deploy_release"]
  Deploy --> Prev["Backup -> deployments/<agent>_prev"]
  Deploy --> Active["Active -> deployments/<agent>"]
  Active --> Probes["/healthz, /readyz, /metrics + Jaeger Traces"]
  Probes -->|"Drift / Fault"| Heal["SelfHealingEngine / StateSyncManager"]
  Active -->|"Defect (Gap: CLI missing)"| Rollback["AgentLifecycleManager.rollback"]
```
