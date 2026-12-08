import { test, expect } from '@playwright/test';

test.describe('Open Ecosystem Access & Guided BYOK AI Key Absorber', () => {
  test('opens ecosystem without login prompt and absorbs BYOK .env snippet cleanly', async ({ page }) => {
    await page.goto('/');

    // 1. Open access: Goal Intake & self-service BYOK banner are immediately visible with no login prompt
    await expect(page.locator('#briefInput')).toBeVisible();
    await expect(page.locator('#byokSelfServiceBanner')).toBeVisible();
    const inlineBadge = page.locator('#byokInlineStatusBadge');
    await expect(inlineBadge).toContainText('Free Local');
    const byokBtn = page.locator('#btnOpenByok');
    await expect(byokBtn).toBeVisible();
    await expect(byokBtn).toContainText('Free Local');

    // 2. Open BYOK Modal from inline self-service button & run Free Local test
    await page.locator('#btnOpenByokInline').click();
    const modal = page.locator('#byokModal');
    await expect(modal).toHaveClass(/open/);
    await page.locator('#btnTestByokPrompt').click();
    await expect(page.locator('#byokTestResultBox')).toBeVisible();

    // 3. Selecting Gemini displays direct procurement link and instructions
    await page.locator('#byokProviderSelect').selectOption('gemini');
    const getKeyLink = page.locator('#byokGetKeyLink');
    await expect(getKeyLink).toBeVisible();
    await expect(getKeyLink).toHaveAttribute('href', 'https://aistudio.google.com/apikey');

    // 4. Pasting a Groq .env snippet auto-detects Groq and absorbs key into browser localStorage
    await page.locator('#byokRawInput').fill('GROQ_API_KEY="gsk_test1234567890abcdef123456"');
    await expect(page.locator('#byokProviderSelect')).toHaveValue('groq');
    await expect(getKeyLink).toHaveAttribute('href', 'https://console.groq.com/keys');

    await page.locator('#btnSaveByok').click();
    await expect(modal).not.toHaveClass(/open/);
    await expect(byokBtn).toContainText('Groq');
    await expect(inlineBadge).toContainText('Groq');

    // 5. Resetting to Free Local clears key
    await byokBtn.click();
    await page.locator('#btnClearByok').click();
    await expect(byokBtn).toContainText('Free Local');
    await expect(inlineBadge).toContainText('Free Local');
  });
});
