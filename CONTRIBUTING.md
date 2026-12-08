# Contributing to Agent Development Factory

## Quick Bootstrap
1. **Node.js (v18+ / v20+):** Zero runtime dependencies (`npm install` only installs Playwright + `axe-core` dev tools).
2. **Python (3.11+):**
   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```

## Verification Gates (Required Before PR)
- **Python Suite:** `pytest -q`
- **Node Contract & Repeatability Suite:** `npm run lint && npm test`
- **Playwright UI, WCAG 2.2 AA & Responsive Suite:** `npx playwright test`
- **Deep Eval & Red-Team CLIs:** `python scripts/run_evals.py && python scripts/run_redteam.py`
- **SBOM Generation:** `node scripts/generate-sbom.js`

## Branch & Review Policy
- Create feature branches off `main`; avoid direct pushes to `main` for production releases.
- Preserve the `$0.00` default spend ceiling and fail-closed `NOT RUN` verification semantics.
