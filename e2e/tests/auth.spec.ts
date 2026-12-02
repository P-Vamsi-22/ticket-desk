import { expect, test } from '@playwright/test';
import { E2E_PASSWORD } from '../playwright.config';

// Day 16 – flow 1: login is the gate to everything. Wrong password is refused with a clear
// message, the right one opens the dashboard, and Log out really ends the session.
test('login refuses a wrong password, accepts the right one, and logs out', async ({ page }) => {
  await page.goto('/');
  await page.getByLabel('Email').fill('e2e-employee@example.com');
  await page.getByLabel('Password').fill('wrong-password-1');
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByText('Incorrect email or password')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toHaveCount(0);

  await page.getByLabel('Password').fill(E2E_PASSWORD);
  await page.getByRole('button', { name: 'Log in' }).click();
  await expect(page.getByRole('heading', { name: 'Dashboard' })).toBeVisible();

  await page.getByRole('button', { name: 'Log out' }).click();
  await expect(page.getByRole('button', { name: 'Log in' })).toBeVisible();
  // The session is gone: reloading does not bring the dashboard back.
  await page.reload();
  await expect(page.getByRole('button', { name: 'Log in' })).toBeVisible();
});
