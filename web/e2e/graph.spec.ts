import { expect, test } from "@playwright/test";

const VALID_ID = "22222222-2222-2222-2222-222222222222";
const UNKNOWN_ID = "00000000-0000-0000-0000-000000000000";

const GRAPH_SNAPSHOT = {
  engagement_id: VALID_ID,
  planner_state: "complete",
  regions: [
    {
      region: "research",
      current: { version: 1, record_status: "current", confidence: 85 },
      history: [{ version: 1, record_status: "current", confidence: 85 }],
    },
    {
      region: "pricing",
      current: null,
      history: [],
    },
  ],
  stale_regions: ["pricing"],
  capability_graph: {
    research: [],
    pricing: ["research"],
  },
  events: [],
};

test.describe("Strategy Graph", () => {
  test("loads with the empty state and an ID form", async ({ page }) => {
    await page.goto("/graph");

    await expect(page.getByText("No engagement selected")).toBeVisible();
    await expect(page.getByLabel("Engagement ID")).toBeVisible();
  });

  test("a known engagement ID shows region cards and the capability graph", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/graph`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(GRAPH_SNAPSHOT),
      });
    });

    await page.goto("/graph");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByTestId("region-card-research")).toBeVisible();
    const pricingCard = page.getByTestId("region-card-pricing");
    await expect(pricingCard).toBeVisible();
    await expect(pricingCard.getByText("stale")).toBeVisible();

    const connectionsCard = page.locator("text=How regions connect").locator("..").locator("..");
    await expect(connectionsCard.getByText("research", { exact: true }).first()).toBeVisible();
    await expect(connectionsCard.getByText("No dependencies")).toBeVisible();
  });

  test("expanding a region card fetches and shows its detail", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}/graph`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify(GRAPH_SNAPSHOT),
      });
    });

    let regionDetailRequests = 0;
    await page.route(`**/engagements/${VALID_ID}/regions/research`, async (route) => {
      regionDetailRequests += 1;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          region: "research",
          available: true,
          current: { version: 1, record_status: "current", confidence: 85 },
          facts: { market_summary: "A niche market." },
          recommendation: {},
          confidence_reason: "Well-documented market.",
          assumptions: [],
          open_questions: [],
          reasoning: [],
          source_versions: {},
          history: [{ version: 1, record_status: "current", confidence: 85 }],
        }),
      });
    });

    await page.goto("/graph");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    // Not fetched until the card is expanded.
    expect(regionDetailRequests).toBe(0);

    await page.getByTestId("region-card-research").click();

    await expect(page.getByText("A niche market.", { exact: false })).toBeVisible();
    expect(regionDetailRequests).toBe(1);
  });

  test("an unknown engagement ID shows the error card", async ({ page }) => {
    await page.route(`**/engagements/${UNKNOWN_ID}/graph`, async (route) => {
      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Engagement not found" }),
      });
    });

    await page.goto("/graph");
    await page.getByLabel("Engagement ID").fill(UNKNOWN_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Engagement not found", { exact: true })).toBeVisible();
  });
});
