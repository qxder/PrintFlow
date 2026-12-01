import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/browser',
  timeout: 45_000,
  workers: 1,
  use: {
    baseURL: 'http://127.0.0.1:4173/PrintFlow/',
    viewport: { width: 1440, height: 1000 },
    launchOptions: process.env.PRINTFLOW_BROWSER_PATH ? {
      executablePath: process.env.PRINTFLOW_BROWSER_PATH,
    } : undefined,
  },
  webServer: {
    command: 'npm run preview -- --host 127.0.0.1 --port 4173 --strictPort',
    url: 'http://127.0.0.1:4173/PrintFlow/',
    reuseExistingServer: !process.env.CI,
    timeout: 30_000,
  },
});
