// `./fixtures`, never "@playwright/test" directly: that is what records the
// API calls the operation-coverage gate checks (decision/008).
import { expect, test } from "./fixtures";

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
