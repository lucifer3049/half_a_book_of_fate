import { defineConfig, devices } from '@playwright/test';

const BACKEND_ORIGIN = 'http://127.0.0.1:8000';
const PREVIEW_HOST = '127.0.0.1';
const PREVIEW_PORT = 4173;
const PREVIEW_ORIGIN = `http://${PREVIEW_HOST}:${PREVIEW_PORT}`;

/**
 * Absolute filesystem path of a file given relative to this config file. Uses only the
 * URL API (no Node type dependency); strips the leading slash of Windows drive paths.
 */
function pathFromConfig(relative: string): string {
  const pathname = decodeURIComponent(new URL(relative, import.meta.url).pathname);
  return /^\/[A-Za-z]:\//.test(pathname) ? pathname.slice(1) : pathname;
}

// The backend refuses to start without the local DE440s ephemeris (never committed, R-05).
const EPHEMERIS_PATH = pathFromConfig('../backend/.cache/ephemeris/de440s.bsp');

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
      command:
        'uv run uvicorn hbof.main:app --host 127.0.0.1 --port 8000 --no-access-log --no-proxy-headers',
      cwd: '../backend',
      url: `${BACKEND_ORIGIN}/healthz`,
      reuseExistingServer: false,
      env: {
        HBOF_ENV: 'development',
        HBOF_CORS_ALLOWED_ORIGINS: PREVIEW_ORIGIN,
        HBOF_EPHEMERIS_PATH: EPHEMERIS_PATH,
        // Every test shares one source address; the default limit (burst 20, 60 per minute)
        // would answer 429 on a fast machine. The limit itself is covered in the backend tests.
        HBOF_RATE_LIMIT_PER_MINUTE: '10000',
        HBOF_RATE_LIMIT_BURST: '10000',
        // The built-in mock AI (specs/003-ai-explain): no key, no network, no cost.
        HBOF_AI_ENABLED: 'true',
        HBOF_AI_PROVIDER: 'mock',
        HBOF_AI_MODEL: 'mock-1',
        HBOF_AI_RATE_PER_MINUTE: '10000',
        HBOF_AI_RATE_BURST: '10000',
      },
    },
    {
      command: `corepack pnpm exec vite preview --host ${PREVIEW_HOST} --port ${PREVIEW_PORT} --strictPort`,
      url: PREVIEW_ORIGIN,
      reuseExistingServer: false,
    },
  ],
});
