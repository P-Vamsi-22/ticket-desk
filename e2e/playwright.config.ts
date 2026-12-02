import { defineConfig, devices } from '@playwright/test';

// The E2E run starts its own API (port 8011, separate e2e.db) and UI (port 5175),
// so it never touches the dev database or clashes with `npm run dev` (research R7).
const API_PORT = 8011;
const UI_PORT = 5175;
export const E2E_PASSWORD = 'e2e-pass-123'; // test-only accounts created by backend/seed_e2e.py

export default defineConfig({
  testDir: './tests',
  timeout: 30_000,
  retries: 0,
  // One worker, files in order: the triage test adds a ticket after the SLA counts are checked.
  workers: 1,
  fullyParallel: false,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: `http://localhost:${UI_PORT}`,
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
    // Optional: use an installed Chrome instead of Playwright's download (PW_CHROME_PATH=...).
    launchOptions: process.env.PW_CHROME_PATH ? { executablePath: process.env.PW_CHROME_PATH } : {},
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: `uv run python seed_e2e.py && uv run uvicorn app.main:app --port ${API_PORT}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${API_PORT}/health`,
      env: {
        DATABASE_URL: 'sqlite:///./e2e.db',
        CORS_ORIGINS: `http://localhost:${UI_PORT}`,
        E2E_PASSWORD,
        LLM_PROVIDER: 'fake', // spec 003: keyword fake, never the real AI service in tests
        KB_DIR: './.chroma-e2e', // spec 006: separate vector store, rebuilt by seed_e2e.py
      },
      reuseExistingServer: false,
      timeout: 120_000,
    },
    {
      command: `npm run dev -- --port ${UI_PORT} --strictPort`,
      cwd: '../frontend',
      url: `http://localhost:${UI_PORT}`,
      env: { VITE_API_URL: `http://localhost:${API_PORT}` },
      reuseExistingServer: false,
      timeout: 120_000,
    },
  ],
});
