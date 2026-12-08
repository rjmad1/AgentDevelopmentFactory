# ADF Wizard UX, Navigation & Cognitive-Load Audit

**Inspected:** `ui/index.html` (1631 lines), `ui/app.js` (2604 lines), `ui/material.css` (1528 lines), `test/ui/*.spec.js`

---

## 1. Proposed 12-Step Journey vs. Actual 6-View Implementation

| Proposed Step | Actual Location | Present? | Key Findings |
| :--- | :--- | :--- | :--- |
| 1. Accomplish / Template | `#sampleBriefSelect` (`index.html:155`), `#tab-docs-recipes` (`1359`) | **Partial** | Split between View 1 dropdown and View 6 recipes |
| 2. AI Provider (BYOK) | `#byokSelfServiceBanner` (`119-140`), `#byokModal` (`1557-1619`) | **Yes** | Free-tier links + `🧪 Test Key Live` + browser-only storage |
| 3. Target Platform | `#targetPlatformSelect` (`index.html:174-180`) | **Yes** | Inside View 1 |
| 4. Goal / Responsibilities | `#briefInput` (`index.html:191`) | **Yes** | Free-text brief |
| 5. Information Needed | `#docDropzone` / `#docFileInput` (`index.html:204-215`) | **Yes** | Drag-drop context ingestion |
| 6. Tools to Use | Static MCP table (`index.html:459-494`) | **Partial** | Read-only display; no interactive tool selection |
| 7. Autonomy & Safeguards | `#tierSelector` (`539`), `#guardG1–G10` (`553-628`) | **Yes** | View 3 Guardrails |
| 8. Behavior & Collaboration | `.md-topology-node` + `#topologySvg` (`363-450`) | **Yes** | View 2 Patterns |
| 9. Success Measurement | `#btnRunFullVerification` + 3 tabs (`705-964`) | **Yes** | View 4 Assure |
| 10. Where to Run | `#btnLaunchProduction` (`890`) | **Partial** | No environment/cloud/on-prem selector in wizard |
| 11. Review Blueprint | `#requirementsTable` (`254-321`) + `#yamlPolicyPreview` (`659`) | **Partial** | Fragmented across Views 1 & 3; no unified spec summary |
| 12. Generate & Validate | `#btnRunTriage` (`218`) + `#hitlModal` (`1521`) | **Partial** | No dedicated Build/Codegen artifact viewer |

---

## 2. Cognitive-Load & Accessibility Findings
- **View 1 Overload:** Packs 7+ decision areas into `#view-intake`.
- **Jargon Leakage in Friendly Mode:** `SDK`, `MCP`, `W3C TraceContext`, `AST`, `SHA256`, `RLCD`, `pass@3`/`pass^3`, `Jaeger JSON`, `FHIR`, `HIPAA Safe Harbor` appear even in default `friendly` mode (`app.js:1251`).
- **Missing Save/Resume:** `localStorage` only saves `adf_theme` and `adf_byok_config`; page reload wipes wizard progress. `#btnRestartWizard` (`app.js:2195-2202`) fails to clear `stepsCompleted`, `attachedDocuments`, or `requirementsTableBody`.
- **Hardcoded Open Drawer:** `details.md-advanced-sre-drawer` (`index.html:1077`) has `open` hardcoded, defeating progressive disclosure.
- **Accessibility Gaps (despite `axe-core` 2.2 AA pass):** Missing `<h1>` (`index.html` starts at `<h2>`), `#hitlModal`/`#byokModal` lack `role="dialog"` / `aria-modal="true"` / `Escape` close, clickable `<div>`s (`#gateBox8`, `.md-topology-node`) lack `role="button"`/`tabindex="0"`.

---

## 3. 8-Module Navigation Mapping (Section 9)
- **Create, Design, Assure, Operate:** Present (`view-intake`, `view-patterns`/`view-guardrails`, `view-evals`, `view-ops`).
- **Build & Deploy:** Missing dedicated views (Build is buried in triage/YAML; Deploy only switches to `view-ops`).
- **Marketplace:** Stubbed as 6 hardcoded cards in `view-docs` > `#tab-docs-recipes`.
- **Administration:** Client-side BYOK/theme toggles only; no RBAC or org governance.

---

## 4. Agent Creation Wizard Journey

```mermaid
flowchart LR
  V1["View 1: Create & BYOK + Intake + Triage + Rules"] --> V2["View 2: Topology Pattern & Static Tools"]
  V2 --> V3["View 3: Risk Tier (T0-T3) & Guardrails"]
  V3 --> V4["View 4: Gates 1-9, Red Team, Judge & HITL"]
  V4 --> V5["View 5: Live Console, Scaling, Self-Heal & Traces"]
  V6["View 6: Docs & 6 Industry Recipes"] -.->|"Load Blueprint"| V1
```
