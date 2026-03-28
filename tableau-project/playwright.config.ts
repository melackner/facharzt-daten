import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests/e2e',
  use: {
    baseURL: 'http://localhost:8765',
    acceptDownloads: true,
  },
  webServer: {
    command: 'python -m http.server 8765 --directory site',
    url: 'http://localhost:8765',
    reuseExistingServer: !process.env.CI,
  },
});
