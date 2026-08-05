import { expect, test } from "@playwright/test";

const VALID_ID = "33333333-3333-3333-3333-333333333333";
const UNKNOWN_ID = "00000000-0000-0000-0000-000000000000";

test.describe("Timeline", () => {
  test("loads with the empty state and an ID form", async ({ page }) => {
    await page.goto("/timeline");

    await expect(page.getByText("No engagement selected")).toBeVisible();
    await expect(page.getByLabel("Engagement ID")).toBeVisible();
  });

  test("a known engagement ID shows the event history in order", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/events`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            event_type: "record_candidate_created",
            timestamp: "2026-01-01T00:00:00Z",
            agent: "research",
            planner_state: null,
            message: "research v1 candidate created",
          },
          {
            event_type: "record_promoted",
            timestamp: "2026-01-01T00:05:00Z",
            agent: "research",
            planner_state: "accept",
            message: "research v1 promoted to current",
          },
        ]),
      });
    });

    await page.goto("/timeline");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    const items = page.getByRole("listitem");
    await expect(items).toHaveCount(2);
    await expect(items.nth(0)).toContainText("candidate created");
    await expect(items.nth(1)).toContainText("promoted to current");
  });

  test("no events yet renders an empty state, not an error", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/events`, async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/timeline");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("No events yet")).toBeVisible();
  });

  test("an unknown engagement ID shows the error card", async ({ page }) => {
    await page.route(`**/engagements/${UNKNOWN_ID}/events`, async (route) => {
      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Engagement not found" }),
      });
    });

    await page.goto("/timeline");
    await page.getByLabel("Engagement ID").fill(UNKNOWN_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Engagement not found", { exact: true })).toBeVisible();
  });
});
