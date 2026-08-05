import { expect, test } from "@playwright/test";

const VALID_ID = "55555555-5555-5555-5555-555555555555";
const UNKNOWN_ID = "00000000-0000-0000-0000-000000000000";

test.describe("Report", () => {
  test("loads with the empty state and an ID form", async ({ page }) => {
    await page.goto("/report");

    await expect(page.getByText("No engagement selected")).toBeVisible();
    await expect(page.getByLabel("Engagement ID")).toBeVisible();
  });

  test("a known engagement ID shows the report and a PDF download link", async ({ page }) => {
    await page.route(
      (url) => url.pathname === `/engagements/${VALID_ID}/report`,
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "text/plain",
          body: "# Stripe - GTM Strategy Report\n\n## Research\n\nNot available",
        });
      },
    );

    await page.goto("/report");
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Stripe - GTM Strategy Report")).toBeVisible();
    const pdfLink = page.getByRole("link", { name: "Download PDF" });
    await expect(pdfLink).toHaveAttribute("href", `/engagements/${VALID_ID}/report?format=pdf`);
  });

  test("an unknown engagement ID shows the error card", async ({ page }) => {
    await page.route(
      (url) => url.pathname === `/engagements/${UNKNOWN_ID}/report`,
      async (route) => {
        await route.fulfill({
          status: 404,
          contentType: "application/json",
          body: JSON.stringify({ detail: "Engagement not found" }),
        });
      },
    );

    await page.goto("/report");
    await page.getByLabel("Engagement ID").fill(UNKNOWN_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Engagement not found", { exact: true })).toBeVisible();
  });
});
