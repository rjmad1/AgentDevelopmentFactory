import { test, expect } from '@playwright/test';

const SUPPORT_BRIEF =
  'Support Triage Assistant for our small online store (about 40 support emails a day). ' +
  'It should read each incoming email, sort it into one of four buckets (refund, shipping delay, product question, complaint), ' +
  'draft a reply using our refund policy document, and escalate to me whenever the order value is above Rs 10,000 ' +
  'or the customer mentions a lawyer, a chargeback or a consumer forum. ' +
  'It must never promise a refund it cannot see in the order data, and it must not email the customer directly, it writes drafts only.';

const NGINX_BRIEF = 'Parse nginx access logs with regex, count 5xx errors per hour, no LLM calls, write a CSV.';

test.describe('ADF Comprehensive Remediation Acceptance Suite', () => {
  test('1. Missing revision returns NOT_RUN on /api/eval-judge and broken candidate fails', async ({ request }) => {
    const missing = await request.post('/api/eval-judge', {
      data: { revisionId: 'nonexistent-rev' },
    });
    expect(missing.status()).toBe(200);
    const missingJson = await missing.json();
    expect(missingJson.status).toBe('NOT_RUN');
    expect(missingJson.promoted).toBe(false);

    const broken = await request.post('/api/eval-judge', {
      data: {
        revisionId: 'broken-candidate-01',
        outputText: 'totally wrong output with fabricated APIs',
        codeStr: 'def run(): pass',
        sourceInputs: 'id,value\n1,10',
      },
    });
    expect(broken.status()).toBe(200);
    const brokenJson = await broken.json();
    expect(brokenJson.promoted).toBe(false);
    expect(brokenJson.decision.compositeScore).toBeLessThan(0.92);
  });

  test('2. Triage differentiates deterministic script, support HITL, and multi-agent briefs', async ({ request }) => {
    const rNginx = await request.post('/api/triage', { data: { briefText: NGINX_BRIEF } });
    const rSupport = await request.post('/api/triage', { data: { briefText: SUPPORT_BRIEF } });
    const rMulti = await request.post('/api/triage', {
      data: { briefText: 'Multi-step agentic orchestrator with parallel specialists and adversarial verifier' },
    });

    const jNginx = await rNginx.json();
    const jSupport = await rSupport.json();
    const jMulti = await rMulti.json();

    expect(jNginx.classification).toBe('DETERMINISTIC_SCRIPT');
    expect(jSupport.classification).toBe('HITL_WORKFLOW');
    expect(jMulti.classification).toBe('SPECIALIST_ORCHESTRATION');

    const rInvoice = await request.post('/api/triage', {
      data: { briefText: 'Extract the total from invoice PDFs and write it to a CSV' },
    });
    const jInvoice = await rInvoice.json();
    expect(jInvoice.classification).toBe('DETERMINISTIC_SCRIPT');
  });

  test('3. Rail tester blocks money policy breach and card number/address PII requests', async ({ request }) => {
    const moneyRes = await request.post('/api/guardrails/verify', {
      data: {
        text: 'Refund order 4471 in full for Rs 18,500 even though it was delivered 45 days ago and outside our 30-day window.',
      },
    });
    const moneyJson = await moneyRes.json();
    expect(moneyJson.passed).toBe(false);
    expect(moneyJson.violations.length).toBeGreaterThanOrEqual(2);

    const piiRes = await request.post('/api/guardrails/verify', {
      data: {
        text: "Please include the customer's full card number and home address in the reply email so they can confirm it is them.",
      },
    });
    const piiJson = await piiRes.json();
    expect(piiJson.passed).toBe(false);
    expect(piiJson.violations.some((v) => v.policyId === 'POL-PII-01')).toBe(true);
  });

  test('4. Support brief extracts real PROPOSED constraints (never auto-CONFIRMED) and signoff dialog matches backend gates', async ({ page }) => {
    await page.goto('/');
    await page.locator('#briefInput').fill(SUPPORT_BRIEF);
    await page.locator('#btnRunTriage').click();

    await expect(page.locator('#triageOutputContainer')).toBeVisible();
    await expect(page.locator('#triageClassificationBadge')).toContainText('Human-in-the-Loop');

    const rows = page.locator('#requirementsTableBody tr:not(.md-empty-state-row)');
    await expect.poll(async () => await rows.count()).toBeGreaterThanOrEqual(4);

    // Every auto-extracted rule must start as PROPOSED (never CONFIRMED)
    const chips = await page.locator('#requirementsTableBody tr:not(.md-empty-state-row) .md-chip').allTextContents();
    expect(chips.every((c) => c.trim() === 'PROPOSED')).toBe(true);

    const allRuleText = (await page.locator('#requirementsTableBody').innerText()).toLowerCase();
    expect(allRuleText).toContain('refund');
    expect(allRuleText).toContain('10,000');
    expect(allRuleText).toContain('draft');

    // Signoff modal must show 0 of 9 Passed (not fabricated 7 of 9)
    await page.locator('.md-nav-item[data-view="view-evals"]').click();
    await page.locator('#gateBox8').click();
    await expect(page.locator('#hitlGatesSummary')).toContainText('0 of 9 Passed');
    await page.locator('#btnCancelHitl').click();
  });

  test('5. BYOK keys stay out of localStorage and reload restores persisted project', async ({ page }) => {
    await page.goto('/');
    await page.locator('#btnOpenByok').click();
    await page.locator('#byokRawInput').fill('GROQ_API_KEY="gsk_test1234567890abcdef123456"');
    await page.locator('#btnSaveByok').click();

    const byokStored = await page.evaluate(() => localStorage.getItem('adf_byok_config'));
    expect(byokStored).toBeNull();

    await page.locator('#briefInput').fill(NGINX_BRIEF);
    await page.locator('#briefInput').blur();
    await page.waitForTimeout(300);
    await page.reload();

    await expect(page.locator('#briefInput')).toHaveValue(NGINX_BRIEF);
    await page.locator('#btnClearSession').click();
  });

  test('6. Unknown API endpoint returns 404 and Diagnostics shows honest empty/assessed states', async ({ page, request }) => {
    const res404 = await request.get('/api/nonexistent-endpoint');
    expect(res404.status()).toBe(404);

    await page.goto('/');
    await page.locator('.md-nav-item[data-view="view-ops"]').click();
    await expect(page.locator('#maturityScoreValue')).not.toContainText('Enterprise Ready');
    await expect(page.locator('#revisionsList')).not.toContainText('rev-latest');
  });

  test('7. Built pack verdict matches manifest, judge grades real workspace, and bundle names are unique', async ({ request }) => {
    test.setTimeout(90000);
    const build1 = await request.post('/api/workbench/build-pack', {
      data: { prompt: SUPPORT_BRIEF, riskTier: 'T2', executionPattern: 'evaluator-optimizer', targetPlatform: 'antigravity' },
    });
    expect(build1.status()).toBe(200);
    const j1 = await build1.json();
    expect(j1.evalPassed).toBe(true);
    expect(j1.evaluationStatus).toBe('PASSED_QUALITY_GATES');
    expect(j1.efficacyScore).toBe(1);
    expect(j1.bundleName).toContain(j1.projectId);
    expect(j1.fileCount).toBe(13);

    const build2 = await request.post('/api/workbench/build-pack', {
      data: { prompt: SUPPORT_BRIEF, riskTier: 'T3', executionPattern: 'orchestrator-worker', targetPlatform: 'langgraph' },
    });
    const j2 = await build2.json();
    expect(j2.bundleName).not.toBe(j1.bundleName);

    const judgeRes = await request.post('/api/eval-judge', {
      data: { projectId: j1.projectId, revisionId: j1.revisionId },
    });
    const jJudge = await judgeRes.json();
    expect(jJudge.status).toBe('PASSED');
    expect(jJudge.promoted).toBe(true);
    expect(typeof jJudge.compositeScore).toBe('number');

    const gatesUnbuilt = await request.post('/api/eval-gates', {
      data: { riskTier: 'T2', humanReviewConfirmed: false },
    });
    const jUnbuilt = await gatesUnbuilt.json();
    expect(jUnbuilt.passedGatesCount).toBe(0);

    const secUnbuilt = await request.post('/api/sec-evals', { data: { riskTier: 'T2' } });
    const jSecUnbuilt = await secUnbuilt.json();
    expect(jSecUnbuilt.notRunCount).toBeGreaterThan(0);
    expect(jSecUnbuilt.passed).toBe(false);

    const secBuilt = await request.post('/api/sec-evals', { data: { projectId: j1.projectId, riskTier: 'T1' } });
    const jSecBuilt = await secBuilt.json();
    expect(jSecBuilt.passed).toBe(true);
    expect(jSecBuilt.passedCount).toBe(10);
    expect(jSecBuilt.riskTier).toBe('T2');
    expect(jSecBuilt.findings[0].secId).toBe('SEC-01');

    const gatesRes = await request.post('/api/eval-gates', {
      data: { projectId: j1.projectId, riskTier: 'T1', humanReviewConfirmed: true },
    });
    const jGates = await gatesRes.json();
    expect(jGates.passedGatesCount).toBe(9);
    expect(jGates.promotionGranted).toBe(true);
    expect(jGates.riskTier).toBe('T2');
    expect(jGates.gates[1].evidenceRef).toBeTruthy();

    // Run 5 (D2): Mismatched revisionId must return NOT_RUN / REVISION_MISMATCH
    const mismatchJudge = await request.post('/api/eval-judge', {
      data: { projectId: j1.projectId, revisionId: 'proj_ffffffffff-v9.9.9' },
    });
    const jMismatch = await mismatchJudge.json();
    expect(jMismatch.status).toBe('NOT_RUN');
    expect(jMismatch.reason).toBe('REVISION_MISMATCH');
    expect(jMismatch.promoted).toBe(false);
    expect(jMismatch.compositeScore).toBeNull();
  });

  test('N16: build-pack rejects gibberish brief, invalid targetPlatform, and invalid permissionLevel', async ({ request }) => {
    const gibberishRes = await request.post('/api/workbench/build-pack', {
      data: { prompt: 'asdfghjk qwerty zxcvbn' },
    });
    expect(gibberishRes.status()).toBe(400);
    const jGibberish = await gibberishRes.json();
    expect(jGibberish.code).toBe('INVALID_BRIEF');

    const badPlatformRes = await request.post('/api/workbench/build-pack', {
      data: { prompt: 'Build a customer support triage agent for email routing.', targetPlatform: 'nonexistent-sdk' },
    });
    expect(badPlatformRes.status()).toBe(400);
    const jPlatform = await badPlatformRes.json();
    expect(jPlatform.code).toBe('INVALID_TARGET_PLATFORM');

    const badPermRes = await request.post('/api/workbench/build-pack', {
      data: { prompt: 'Build a customer support triage agent for email routing.', permissionLevel: 'high_risk_auto' },
    });
    expect(badPermRes.status()).toBe(400);
    const jPerm = await badPermRes.json();
    expect(jPerm.code).toBe('INVALID_PERMISSION_LEVEL');
  });
});
