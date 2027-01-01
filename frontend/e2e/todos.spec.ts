// Worked example, removed by `task init`: the end-to-end tier for a resource.
//
// One journey covering every operation, with a test.step per user action. This
// is what makes operation coverage pass: nothing here mocks the API, so each
// step is a real round trip through the proxy, FastAPI and Postgres.
//
// Note `uniqueName`: Playwright isolates the browser for every test but never
// the database, and the stack keeps its rows, so a title must not collide with
// another worker's (decision/008).
import { expect, test, type Page } from "./fixtures";

// Next.js adds its own role="alert" route announcer to every page, so an
// unscoped getByRole("alert") matches two elements and fails strict mode.
// The screen's own alerts live inside main.
const alert = (page: Page) => page.getByRole("main").getByRole("alert");

test("AC1-AC6: a todo can be created, listed, completed and deleted", async ({
  page,
  uniqueName,
}) => {
  const title = uniqueName("journey");
  await page.goto("/todos");

  await test.step("create it", async () => {
    await page.getByLabel("Title").fill(title);
    await page.getByRole("button", { name: "Add" }).click();
    await expect(page.getByText(title)).toBeVisible();
  });

  await test.step("mark it done", async () => {
    // click, not check: the box is controlled by server state, so React puts it
    // back to unchecked until the refetch lands. check() verifies immediately
    // and fails; toBeChecked() retries until the new state arrives.
    await page.getByLabel(`Done: ${title}`).click();
    await expect(page.getByLabel(`Done: ${title}`)).toBeChecked();
  });

  await test.step("open it", async () => {
    // The detail screen is what calls GET /api/v1/todos/{id}; without it that
    // operation has no consumer and the coverage gate fails.
    await page.getByRole("link", { name: title }).click();
    await expect(page.getByRole("heading", { name: title })).toBeVisible();
    await page.goBack();
  });

  await test.step("it survives a reload", async () => {
    await page.reload();
    await expect(page.getByLabel(`Done: ${title}`)).toBeChecked();
  });

  await test.step("delete it", async () => {
    await page.getByRole("button", { name: `Delete: ${title}` }).click();
    await expect(page.getByText(title)).toBeHidden();
  });
});

test("AC2: a duplicate title is refused with the backend's message", async ({
  page,
  uniqueName,
}) => {
  const title = uniqueName("duplicate");
  await page.goto("/todos");

  await page.getByLabel("Title").fill(title);
  await page.getByRole("button", { name: "Add" }).click();
  await expect(page.getByText(title)).toBeVisible();

  await page.getByLabel("Title").fill(title);
  await page.getByRole("button", { name: "Add" }).click();

  // The 409 the database's unique constraint produces, shown by describeError.
  await expect(alert(page)).toContainText("already exists");

  await page.getByRole("button", { name: `Delete: ${title}` }).click();
});

test("AC7: a blank title is refused in the browser", async ({ page }) => {
  await page.goto("/todos");

  await page.getByRole("button", { name: "Add" }).click();

  await expect(alert(page)).toContainText("A title is required");
});
