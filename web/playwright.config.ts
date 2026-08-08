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
    // Phase 5b smoke coverage: the desktop project never exercises the
    // fixed-vs-drawer Sidebar split or container-query layouts below their
    // breakpoints — this catches overflow/clipping regressions at a real
    // mobile viewport that lint/build/unit tests can't see. Chromium engine
    // (not an iPhone/webkit device) to match this project's name and avoid
    // installing a second browser engine here — real cross-engine (WebKit/
    // Firefox) coverage is Phase 5e's explicit scope, not this one's.
    {
      name: "mobile-chromium",
      use: { ...devices["Pixel 7"] },
    },
    // Phase 5e cross-browser smoke coverage — the same five specs already
    // used for chromium/mobile-chromium, run against the other two major
    // engines (matches the `browserslist` target in package.json: last 2
    // versions of Chrome/Firefox/Safari/Edge). Not full duplication of
    // effort, since it's the existing suite, just a different engine.
    {
      name: "firefox",
      use: { ...devices["Desktop Firefox"] },
    },
    {
      name: "webkit",
      use: { ...devices["Desktop Safari"] },
    },
  ],
});
