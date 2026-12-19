import { defineConfig, devices } from '@playwright/test';

const BACKEND_ORIGIN = 'http://127.0.0.1:8000';
const PREVIEW_HOST = '127.0.0.1';
const PREVIEW_PORT = 4173;
const PREVIEW_ORIGIN = `http://${PREVIEW_HOST}:${PREVIEW_PORT}`;

export default defineConfig({
  testDir: 'tests/e2e',
  retries: 0,
  use: {
    baseURL: PREVIEW_ORIGIN,
    trace: 'retain-on-failure',
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],
  webServer: [
    {
      command: 'uv run uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log',
      cwd: '../backend',
      url: `${BACKEND_ORIGIN}/healthz`,
      reuseExistingServer: false,
      env: {
        HBOF_ENV: 'development',
        HBOF_CORS_ALLOWED_ORIGINS: PREVIEW_ORIGIN,
      },
    },
    {
      command: `corepack pnpm exec vite preview --host ${PREVIEW_HOST} --port ${PREVIEW_PORT} --strictPort`,
      url: PREVIEW_ORIGIN,
      reuseExistingServer: false,
    },
  ],
});
