import { defineConfig } from '@playwright/test'
export default defineConfig({
  testDir: './e2e',
  workers: 1,
  timeout: 55000,
  use: {
    baseURL: 'http://127.0.0.1:8767/',
    channel: 'msedge',
    viewport: { width: 1280, height: 800 },
  },
})
