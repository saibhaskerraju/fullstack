import { expect, test } from "@playwright/test";

const TITLE = "Fullstack";

test("home page renders", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByText(TITLE, { exact: true })).toBeVisible();
});

// >>> layer:api
test("home page shows the backend health through the /api proxy", async ({
  page,
}) => {
  await page.goto("/");

  await expect(page.getByText(/OK, I am healthy/)).toBeVisible();
});
// <<< layer:api
