/**
 * Post-deploy smoke test (Phase 5e) — a checked-in, reusable version of the
 * throwaway verification scripts used repeatedly during this project's
 * redesign to confirm a deployment actually works end-to-end against the
 * real, live backend (no mocking). Run after every deploy:
 *
 *   node scripts/smoke-test.mjs https://founders-copilot-five.vercel.app
 *
 * Exits non-zero on failure so it can gate a deploy pipeline if one is ever
 * added; today it's a manual post-deploy step.
 */
import { chromium } from "@playwright/test";

const baseUrl = process.argv[2];
if (!baseUrl) {
  console.error("Usage: node scripts/smoke-test.mjs <base-url>");
  process.exit(1);
}

const browser = await chromium.launch();
const page = await browser.newPage();
let failed = false;

function check(label, condition) {
  console.log(`${condition ? "PASS" : "FAIL"} — ${label}`);
  if (!condition) failed = true;
}

try {
  await page.goto(`${baseUrl}/dashboard`, { waitUntil: "networkidle" });
  check("Dashboard loads", page.url().includes("/dashboard"));
  check(
    "Create-engagement form is the primary path",
    await page.getByText("Start a new engagement").isVisible(),
  );

  const companyName = `Smoke Test ${Date.now()}`;
  await page.getByLabel("Company name").fill(companyName);
  await page
    .getByLabel("Founder brief")
    .fill("Automated post-deploy smoke test — verifies the live create-engagement flow end-to-end.");
  await page.getByRole("button", { name: "Create Engagement" }).click();
  await page.waitForTimeout(3000);

  check("URL now carries a new engagement id", /[?&]id=[0-9a-f-]{36}/.test(page.url()));
  check("New engagement's name renders", await page.getByText(companyName).isVisible());
  check(
    "No error card rendered",
    !(await page.getByText("Something went wrong").isVisible().catch(() => false)),
  );
} catch (error) {
  console.error("Smoke test threw:", error);
  failed = true;
} finally {
  await browser.close();
}

if (failed) {
  console.error("\nSMOKE TEST FAILED");
  process.exit(1);
}
console.log("\nSMOKE TEST PASSED");
