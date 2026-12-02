import { expect, test } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// Day 17 – Mini-Project 2: an agent opens an open printer ticket and sees the resolved printer
// ticket as the top suggestion, with a match score and how it was fixed (fake embedder, no network).
test('agent sees similar resolved tickets with score and fix', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Email').fill('e2e-agent@example.com');
  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();

  await page.goto('/#/tickets');
  await page.getByRole('link', { name: 'Printer on fire' }).click();

  const panel = page.getByRole('region', { name: 'Similar resolved tickets' });
  await expect(panel).toBeVisible();
  const first = panel.getByRole('listitem').first();
  await expect(first.getByRole('link')).toContainText('Printer paper jam on floor 2');
  await expect(first).toContainText(/\d+% match/);
  await expect(first).toContainText('Fix: Cleared the jam and replaced the printer roller.');
  expect(await panel.getByRole('listitem').count()).toBeLessThanOrEqual(3);
});
