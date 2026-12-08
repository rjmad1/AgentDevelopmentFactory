import { test, expect } from '@playwright/test';

test.describe('1-Primary-Action Workflow Simplification', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
  });

  test('Step 1: Single primary action analyzes goal, confirms budget, and scaffolds rules in one shot', async ({ page }) => {
    const briefInput = page.locator('#briefInput');
    await briefInput.fill('Build an automated anomaly detection agent for customer CSV datasets with zero API costs');

    const primaryActionBtn = page.locator('#btnRunTriage');
    await expect(primaryActionBtn).toBeVisible();
    await expect(primaryActionBtn).toHaveText(/Analyze & Prepare Assistant/i);

    // Click primary action
    await primaryActionBtn.click();

    // Verify complexity card and budget are revealed
    const triageContainer = page.locator('#triageOutputContainer');
    await expect(triageContainer).toBeVisible();

    const budgetChip = page.locator('#tokenBudgetChip');
    await expect(budgetChip).toContainText('Within Free Budget');

    // Verify requirements table is populated with contracts
    const rows = page.locator('#requirementsTableBody tr:not(.md-empty-state-row)');
    await expect.poll(async () => await rows.count()).toBeGreaterThan(0);
  });

  test('Step 4: Unified pre-flight verification blocks without requirements, then runs gates, red team, and judge', async ({ page }) => {
    await page.locator('.md-nav-item[data-view="view-evals"]').click();

    const verifyBtn = page.locator('#btnRunFullVerification');
    await expect(verifyBtn).toBeVisible();
    await expect(verifyBtn).toHaveText(/Run Complete Pre-Flight Verification/i);

    // Clicking without ingested requirements must block and return to Step 1
    await verifyBtn.click();
    await expect(page.locator('#view-intake')).toHaveClass(/active/);
    await expect(page.locator('#appSnackbar')).toContainText('ingest at least one requirement');

    // Ingest a requirement, then navigate back to Step 4 and run verification
    await page.locator('#briefInput').fill('Build a domain agnostic knowledge document assistant for policy manuals');
    await page.locator('.md-nav-item[data-view="view-evals"]').click();
    await verifyBtn.click();

    // Verify button transforms to signoff action once complete and modal opens for Gate 8
    await expect(verifyBtn).toHaveText(/Personal Approval Signoff/i);
    await expect(page.locator('#hitlModal')).toHaveClass(/open/);

    // Dismiss and verify clicking the transformed signoff button re-opens the modal
    await page.locator('#btnCancelHitl').click();
    await expect(page.locator('#hitlModal')).not.toHaveClass(/open/);
    await verifyBtn.click();
    await expect(page.locator('#hitlModal')).toHaveClass(/open/);
  });

  test('Step 5: Unified diagnostics refresh updates live telemetry in one click', async ({ page }) => {
    await page.locator('.md-nav-item[data-view="view-ops"]').click();

    const refreshAllBtn = page.locator('#btnRefreshAllDiagnostics');
    await expect(refreshAllBtn).toBeVisible();

    await refreshAllBtn.click();

    // Verify snackbar confirmed refresh
    const snackbar = page.locator('#appSnackbar');
    await expect(snackbar).toHaveClass(/show/);
    await expect(snackbar).toContainText('All live diagnostics and telemetry refreshed');
  });

  test('Express 1-Click Build & Download Pack (.zip) renders download link cleanly', async ({ page }) => {
    await page.locator('#briefInput').fill('Build a domain agnostic knowledge document assistant for policy manuals');
    const expressBtn = page.locator('#btnExpressBuildDownload');
    await expect(expressBtn).toBeVisible();
    await expressBtn.click();

    const resultBox = page.locator('#expressPackResult');
    await expect(resultBox).toBeVisible({ timeout: 25000 });
    const dlLink = page.locator('#expressPackDownloadLink');
    await expect(dlLink).toBeVisible();
    await expect(dlLink).toHaveAttribute('href', /\/api\/workbench\/download\?bundle=.*\.zip/);
  });

  test('Clear Session button wipes inputs, browser storage, and resets to Step 1', async ({ page }) => {
    await page.locator('#briefInput').fill('Temporary session prompt to be cleared explicitly');
    await page.evaluate(() => {
      localStorage.setItem('adf_byok_config', JSON.stringify({ provider: 'openai', key: 'sk-test-temp' }));
    });
    await page.locator('.md-nav-item[data-view="view-evals"]').click();
    await expect(page.locator('#view-evals')).toHaveClass(/active/);

    const clearBtn = page.locator('#btnClearSession');
    await expect(clearBtn).toBeVisible();
    await clearBtn.click();

    await expect(page.locator('#view-intake')).toHaveClass(/active/);
    await expect(page.locator('#briefInput')).toHaveValue('');
    await expect(page.locator('#requirementsEmptyRow')).toBeVisible();
    await expect(page.locator('#reqStatusCount')).toContainText('0 Confirmed • 0 Proposed');
    const storageCheck = await page.evaluate(() => ({
      wizard: localStorage.getItem('adf_wizard_state'),
      byok: localStorage.getItem('adf_byok_config'),
    }));
    expect(storageCheck.wizard).toBeNull();
    expect(storageCheck.byok).toBeNull();
    await expect(page.locator('#appSnackbar')).toContainText('Session data cleared');
  });
});
