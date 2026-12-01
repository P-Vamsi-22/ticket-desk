import { expect, test } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// T027 – spec 003 US1: AI suggestion on the New ticket form, with human override.
// The API runs with LLM_PROVIDER=fake (keyword-based), so no real AI call is made.
test('employee gets an AI suggestion, changes the priority and creates the ticket', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Email').fill('e2e-employee@example.com');
  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();

  await page.getByRole('link', { name: 'New ticket' }).click();
  await page.getByLabel('Title').fill("Can't log in after password reset");
  await page.getByLabel('Description').fill('The new password is rejected. Mail me at ravi@example.com');
  await page.getByRole('button', { name: /Suggest category & priority/ }).click();

  // Suggestion shown and filled in
  await expect(page.locator('#ai-suggest-note')).toContainText('AI suggestion: Access & login, high priority');
  await expect(page.getByLabel('Category')).toHaveValue('ACCESS');
  await expect(page.getByLabel('Priority')).toHaveValue('HIGH');

  // Human override
  await page.getByLabel('Priority').selectOption('MEDIUM');
  await expect(page.getByText('Changed from the AI suggestion (High)', { exact: false })).toBeVisible();
  await page.getByRole('button', { name: 'Create ticket' }).click();

  // Saved with the person's values
  await expect(page.getByRole('heading', { name: "Can't log in after password reset" })).toBeVisible();
  const facts = page.locator('.facts');
  await expect(facts).toContainText('Access & login');
  await expect(facts).toContainText('Medium');
});
