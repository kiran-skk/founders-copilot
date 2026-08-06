import { expect, test } from "@playwright/test";

const VALID_ID = "11111111-1111-1111-1111-111111111111";
const UNKNOWN_ID = "00000000-0000-0000-0000-000000000000";

test.describe("Dashboard", () => {
  test("loads with the create-engagement form as the primary path", async ({ page }) => {
    await page.goto("/dashboard");

    await expect(page.getByText("Start a new engagement")).toBeVisible();
    await expect(page.getByLabel("Company name")).toBeVisible();
    await expect(page.getByLabel("Founder brief")).toBeVisible();
    await expect(page.getByRole("button", { name: "Create Engagement" })).toBeVisible();

    // The existing-ID path is present but demoted, not shown by default.
    await expect(page.getByLabel("Engagement ID")).not.toBeVisible();
    await page.getByRole("button", { name: "Already have an engagement ID?" }).click();
    await expect(page.getByLabel("Engagement ID")).toBeVisible();
  });

  test("creating an engagement redirects into its workspace", async ({ page }) => {
    const NEW_ID = "99999999-9999-9999-9999-999999999999";

    await page.route("**/engagements", async (route, request) => {
      if (request.method() !== "POST") {
        await route.continue();
        return;
      }
      const body = request.postDataJSON();
      await route.fulfill({
        status: 201,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: NEW_ID,
          company_name: body.company_name,
          status: "draft",
          planner_state: "dispatch",
          created_at: "2026-01-01T00:00:00Z",
        }),
      });
    });
    await page.route(`**/engagements/${NEW_ID}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: NEW_ID,
          company_name: "Ledgerline",
          status: "draft",
          planner_state: "dispatch",
          created_at: "2026-01-01T00:00:00Z",
        }),
      });
    });
    await page.route(`**/engagements/${NEW_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: NEW_ID,
          status: "draft",
          planner_state: "dispatch",
          stale_regions: [],
        }),
      });
    });
    await page.route(`**/engagements/${NEW_ID}/events`, async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/dashboard");
    await page.getByLabel("Company name").fill("Ledgerline");
    await page
      .getByLabel("Founder brief")
      .fill("A payments reconciliation tool for small accounting firms.");
    await page.getByRole("button", { name: "Create Engagement" }).click();

    await expect(page.getByText("Ledgerline")).toBeVisible();
    await expect(page).toHaveURL(new RegExp(`id=${NEW_ID}`));
  });

  test("a known engagement ID shows the success card and planner section", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          company_name: "Stripe",
          status: "draft",
          planner_state: "dispatch",
          created_at: "2026-01-01T00:00:00Z",
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "draft",
          planner_state: "dispatch",
          stale_regions: ["pricing", "messaging"],
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/events`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify([
          {
            event_type: "record_promoted",
            timestamp: "2026-01-01T00:05:00Z",
            agent: "research",
            planner_state: null,
            message: "research v1 promoted to current",
          },
        ]),
      });
    });

    await page.goto("/dashboard");
    await page.getByRole("button", { name: "Already have an engagement ID?" }).click();
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Stripe")).toBeVisible();
    await expect(page.getByText("Start a new engagement")).not.toBeVisible();

    await expect(page.getByRole("main").getByText("Planner", { exact: true })).toBeVisible();
    await expect(page.getByText("pricing")).toBeVisible();
    await expect(page.getByText("messaging")).toBeVisible();

    await expect(page.getByText("Recent Events")).toBeVisible();
    await expect(page.getByText("research v1 promoted to current")).toBeVisible();

    // status is "draft" — the report shouldn't even be requested yet.
    await expect(page.getByText("Report not yet available")).toBeVisible();
  });

  test("no events yet renders an empty state, not an error", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          company_name: "Stripe",
          status: "draft",
          planner_state: "dispatch",
          created_at: "2026-01-01T00:00:00Z",
        }),
      });
    });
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
    await page.route(`**/engagements/${VALID_ID}/events`, async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });

    await page.goto("/dashboard");
    await page.getByRole("button", { name: "Already have an engagement ID?" }).click();
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("No events yet")).toBeVisible();
  });

  test("no stale regions renders 'None' rather than an empty list", async ({ page }) => {
    await page.route(`**/engagements/${VALID_ID}`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          company_name: "Stripe",
          status: "in_progress",
          planner_state: "complete",
          created_at: "2026-01-01T00:00:00Z",
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/planner`, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          engagement_id: VALID_ID,
          status: "in_progress",
          planner_state: "complete",
          stale_regions: [],
        }),
      });
    });
    await page.route(`**/engagements/${VALID_ID}/events`, async (route) => {
      await route.fulfill({ status: 200, contentType: "application/json", body: "[]" });
    });
    await page.route(
      (url) => url.pathname === `/engagements/${VALID_ID}/report`,
      async (route) => {
        await route.fulfill({
          status: 200,
          contentType: "text/plain",
          body: "# Stripe - GTM Strategy Report\n\n## Executive Summary\n\nNot available",
        });
      },
    );

    await page.goto("/dashboard");
    await page.getByRole("button", { name: "Already have an engagement ID?" }).click();
    await page.getByLabel("Engagement ID").fill(VALID_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("None")).toBeVisible();

    // status is "in_progress" here — the report is available and fetched.
    await expect(page.getByText("Stripe - GTM Strategy Report")).toBeVisible();
    const pdfLink = page.getByRole("link", { name: "Download PDF" });
    await expect(pdfLink).toHaveAttribute(
      "href",
      `/engagements/${VALID_ID}/report?format=pdf`,
    );
  });

  test("an unknown engagement ID shows the error card, not the empty state", async ({
    page,
  }) => {
    await page.route(`**/engagements/${UNKNOWN_ID}`, async (route) => {
      await route.fulfill({
        status: 404,
        contentType: "application/json",
        body: JSON.stringify({ detail: "Engagement not found" }),
      });
    });

    await page.goto("/dashboard");
    await page.getByRole("button", { name: "Already have an engagement ID?" }).click();
    await page.getByLabel("Engagement ID").fill(UNKNOWN_ID);
    await page.getByRole("button", { name: "Load" }).click();

    await expect(page.getByText("Engagement not found", { exact: true })).toBeVisible();
    await expect(page.getByText("No engagement exists with that ID.")).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  });
});
