import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "on-first-retry"
  },
  projects: [
    { name: "chromium", use: { ...devices["Desktop Chrome"] } }
  ],
  webServer: {
    command: "npm run dev -w @arca/web -- --hostname 127.0.0.1 --port 3000",
    cwd: "../..",
    port: 3000,
    reuseExistingServer: false,
    timeout: 120_000
  }
});
