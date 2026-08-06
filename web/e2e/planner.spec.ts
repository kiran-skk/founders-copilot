import { expect, test } from "@playwright/test";

const VALID_ID = "44444444-4444-4444-4444-444444444444";
const UNKNOWN_ID = "00000000-0000-0000-0000-000000000000";

test.describe("Planner", () => {
  test("loads with the empty state and an ID form", async ({ page }) => {
    await page.goto("/planner");

    await expect(page.getByText("No engagement selected")).toBeVisible();
    await expect(page.getByLabel("Engagement ID")).toBeVisible();
  });

  test("a known engagement ID shows planner status", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "in_progress",
          planner_state: "complete",
          stale_regions: ["pricing"],
        }),
      });
    });

    await page.goto("/planner");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("pricing")).toBeVisible();
    await expect(page.getByRole("button", { name: "Run" })).toBeVisible();
  });

  test("clicking Run shows the run result on success", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "draft",
          planner_state: "dispatch",
          stale_regions: [],
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/run`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "in_progress",
          dispatched_regions: [
            { region: "research", status: "success" },
            { region: "product", status: "success" },
          ],
          red_team_verdict: "Chain is internally consistent.",
          proceed_to_report: true,
          stale_regions: [],
        }),
      });
    });

    await page.goto("/planner");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();
    await page.getByRole("button", { name: "Run" }).click();

    await expect(page.getByText("Run Result")).toBeVisible();
    await expect(page.getByText("Chain is internally consistent.")).toBeVisible();
    await expect(page.getByText("research")).toBeVisible();
    await expect(page.getByText("product")).toBeVisible();
  });

  test("clicking Run shows an error when the LLM provider is unavailable", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "draft",
          planner_state: "dispatch",
          stale_regions: [],
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/run`, async (route) => {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ detail: "The LLM provider is not configured." }),
      });
    });

    await page.goto("/planner");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();
    await page.getByRole("button", { name: "Run" }).click();

    await expect(page.getByText("The LLM provider is not configured.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  });

  test("an unknown engagement ID shows the error card", async ({ page }) => {
    await page.route(`**/engagements/${UNKNOWN_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Engagement not found" }),
      });
    });

    await page.goto("/planner");
    await page.getByLabel("Engagement ID").fill(UNKNOWN_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Engagement not found", { exact: true })).toBeVisible();
  });
});
