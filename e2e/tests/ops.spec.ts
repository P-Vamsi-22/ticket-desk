import { expect, test } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// Day 18 – spec 007: an agent opens the Ops page and sees errors, latency and LLM cost per day.
// The requests made while logging in and loading the dashboard are already counted.
test('agent sees errors, latency and LLM cost per day on the Ops page', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Email').fill('e2e-agent@example.com');
  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();

  await page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Ops' }).click();
  await expect(page.getByRole('heading', { name: 'Ops', exact: true })).toBeVisible();
  await expect(page.getByText('Server errors today')).toBeVisible();
  await expect(page.getByText('p95 latency today')).toBeVisible();
  await expect(page.getByText('LLM cost today')).toBeVisible();

  const days = page.getByRole('region', { name: 'Last 7 days' }).getByRole('row');
  await expect(days).toHaveCount(8); // header + 7 days
  const today = days.nth(1);
  await expect(today.getByRole('cell').nth(1)).not.toHaveText('0'); // requests were recorded
  await expect(page.getByRole('region', { name: 'Slowest endpoints (p95)' }).getByRole('table')).toBeVisible();
});
