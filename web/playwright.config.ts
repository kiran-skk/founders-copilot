import { defineConfig, devices } from "@playwright/test";

/**
 * Closes the one verification gap manual testing couldn't
 * (docs/web_architecture.md, Phase B.3 review): does React actually
 * hydrate, run the query, and update the DOM in a real browser? API
 * responses are mocked via `page.route` — these tests verify frontend
 * rendering behavior, not the real backend (that's Milestone 12's
 * HTTP-level integration test, a different layer entirely).
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  reporter: "list",
  use: {
    baseURL: "http://localhost:3100",
    trace: "on-first-retry",
  },
  webServer: {
    command: "npm run dev -- -p 3100",
    url: "http://localhost:3100",
    reuseExistingServer: !process.env.CI,
    timeout: 120_000,
    env: {
      // Same-origin relative paths so page.route's mocks never have to
      // navigate real CORS behavior for a response that isn't real.
      NEXT_PUBLIC_API_BASE_URL: "",
    },
  },
  projects: [
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
    },
  ],
});
