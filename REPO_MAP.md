# Repository Map (`AgentDevelopmentFactory`)

Machine- and human-friendly navigation guide for engineers and AI coding assistants.

| Path | Role | Key Entrypoints |
| :--- | :--- | :--- |
| `src/` | Node.js ESM HTTP server, CLI, BYOK, Guardrails, Red Team, Telemetry, Self-Healing | `src/server.js`, `src/cli.js`, `src/core.js`, `src/byok.js` |
| `ui/` | Material Design 3 Web UI (Views 1–6, BYOK & HITL modals) | `ui/index.html`, `ui/app.js`, `ui/material.css` |
| `agent_factory/` | Python Control Plane, Workbench, Evals, Guardrails, Security, Runtime | `agent_factory/cli.py`, `agent_factory/scaling/worker_daemon.py` |
| `schemas/` & `specs/` | Canonical JSON Schemas, ADRs (`ADR-001..006`), Governance Policies | `specs/contracts/agent.schema.json`, `schemas/evals/scoring_rubrics.json` |
| `tests/` & `test/` | Pytest (`118+`), Node dual-run (`33x2`), Playwright + `axe-core` (`37`) | `tests/test_evals.py`, `test/runner.js`, `test/ui/*.spec.js` |
| `scripts/` | Contract linter, API docgen, SBOM generator, Eval/RedTeam CLIs, Hermes packets | `scripts/lint-contracts.js`, `scripts/generate-sbom.js` |
| `deploy/` | Docker Compose scaling, Prometheus, Kubernetes HPA manifests | `Dockerfile`, `render.yaml`, `deploy/k8s/hpa.yaml` |
| `audit_reports/` | Read-only forensic architecture & eval framework audit deliverables | `audit_reports/forensic_audit_2026_12_08/` |
