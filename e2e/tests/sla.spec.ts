import { expect, test } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// T030 – spec 001 US1 + US2 + US3 end to end (SC-002, SC-003).
// Data comes from backend/seed_e2e.py: 1 overdue HIGH, 1 LOW due next week, 1 resolved.
test('agent sees the overdue count on the dashboard and opens the overdue ticket', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Email').fill('e2e-agent@example.com');
  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();

  // US2: dashboard counts
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
  await expect(page.locator('.stat-card', { hasText: 'Open' }).locator('.stat-value')).toHaveText('2');
  await expect(page.locator('.stat-card', { hasText: 'Due today' }).locator('.stat-value')).toHaveText('0');
  const overdueCard = page.getByRole('link', { name: /^Overdue: 1\./ });
  await expect(overdueCard).toBeVisible();

  // US3: the Overdue card opens the filtered list (2 clicks from login: SC-002)
  await overdueCard.click();
  await expect(page).toHaveURL(/#\/tickets\?overdue=1$/);
  await expect(page.getByRole('heading', { name: 'Overdue tickets' })).toBeVisible();
  await expect(page.getByLabel('Overdue only')).toBeChecked();
  const rows = page.locator('tbody tr');
  await expect(rows).toHaveCount(1); // list total = dashboard count (SC-003)
  await expect(rows.first()).toContainText('Printer on fire');
  await expect(rows.first()).toContainText('Overdue');

  // US1: due date + overdue marker on the detail page
  await rows.first().getByRole('link', { name: 'Printer on fire' }).click();
  await expect(page.locator('.sla-box')).toContainText('Due (SLA)');
  await expect(page.locator('.sla-box')).toContainText('Overdue');
});
