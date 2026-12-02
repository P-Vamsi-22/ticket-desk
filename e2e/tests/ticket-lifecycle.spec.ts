import { expect, test, type Page } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// Day 16 – flow 2: create -> update -> close. An employee raises a ticket; the agent moves it
// through In progress -> Resolved -> Closed, adding a comment on the way. Each step is checked
// on screen, and a closed ticket offers no further status change.
async function login(page: Page, email: string) {
  await page.goto('/');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();
}

async function moveTo(page: Page, label: string) {
  await page.getByLabel('Move to').selectOption({ label });
  await page.getByRole('button', { name: 'Update status' }).click();
  await expect(page.locator('.facts')).toContainText(label);
}

test('employee creates a ticket; agent updates it, comments and closes it', async ({ page }) => {
  // Create (employee)
  await login(page, 'e2e-employee@example.com');
  await page.getByRole('link', { name: 'New ticket' }).click();
  await page.getByLabel('Title').fill('Monitor flickers on the left screen');
  await page.getByLabel('Description').fill('Flickers every few seconds since this morning.');
  await page.getByLabel('Priority').selectOption('LOW');
  await page.getByRole('button', { name: 'Create ticket' }).click();
  await expect(page.getByRole('heading', { name: 'Monitor flickers on the left screen' })).toBeVisible();
  await expect(page.locator('.facts')).toContainText('Open');
  const ticketUrl = page.url();
  await page.getByRole('button', { name: 'Log out' }).click();

  // Update (agent): In progress + a comment, then Resolved
  await login(page, 'e2e-agent@example.com');
  await page.goto(ticketUrl);
  await expect(page.getByRole('heading', { name: 'Monitor flickers on the left screen' })).toBeVisible();
  await moveTo(page, 'In progress');
  await page.getByLabel('Add a comment').fill('Replacing the display cable this afternoon.');
  await page.getByRole('button', { name: 'Add comment' }).click();
  await expect(page.getByText('Replacing the display cable this afternoon.')).toBeVisible();
  await moveTo(page, 'Resolved');

  // Close
  await moveTo(page, 'Closed');
  await expect(page.getByText('Closed tickets cannot change status.')).toBeVisible();
});
