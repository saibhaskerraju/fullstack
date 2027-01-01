// What every end-to-end test gets, whether it asks for it or not.
//
// - `recordApiCalls` records every /api/* request the browser makes, so the teardown
//   project can fail the run when an operation in the contract is exercised by
//   no test (see global.teardown.ts).
// - `lastScreen` saves a picture of the screen each passing test ends on, so a
//   reviewer can see the UI and not only read its code.
// - `uniqueName` namespaces whatever a test writes. Playwright gives each test
//   an isolated browser context but never an isolated database, and the stack
//   keeps its rows, so parallel workers would otherwise collide.
import fs from "node:fs";
import path from "node:path";

import { test as base } from "@playwright/test";

// Playwright's second fixture argument is called `use` in its own docs. It is
// named runTest here because eslint's react-hooks rule reads a bare `use(...)`
// call as React's `use` hook and fails the lint.

/** Where each worker appends the calls its tests made. */
export const CALLS_DIR = path.resolve(__dirname, "../test-results/api-calls");

/** One picture per passing test. Playwright empties test-results on each run. */
const SCREENS_DIR = path.resolve(__dirname, "../test-results/screens");

type Fixtures = {
  recordApiCalls: void;
  lastScreen: void;
  uniqueName: (label: string) => string;
};

export const test = base.extend<Fixtures>({
  recordApiCalls: [
    async ({ page }, runTest, testInfo) => {
      const calls = new Set<string>();
      page.on("request", (request) => {
        const { pathname } = new URL(request.url());
        if (pathname.startsWith("/api/")) {
          calls.add(`${request.method()} ${pathname}`);
        }
      });

      await runTest();

      if (calls.size === 0) return;
      fs.mkdirSync(CALLS_DIR, { recursive: true });
      const name = `${testInfo.parallelIndex}-${process.pid}.json`;
      const file = path.join(CALLS_DIR, name);
      const seen: string[] = fs.existsSync(file)
        ? (JSON.parse(fs.readFileSync(file, "utf8")) as string[])
        : [];
      const merged = [...new Set([...seen, ...calls])].sort();
      fs.writeFileSync(file, JSON.stringify(merged), "utf8");
    },
    { auto: true },
  ],

  lastScreen: [
    async ({ page }, runTest, testInfo) => {
      await runTest();

      if (testInfo.status !== "passed" || page.isClosed()) return;
      const name = testInfo.titlePath
        .join(" ")
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, "-")
        .slice(0, 150);
      await page.screenshot({
        path: path.join(SCREENS_DIR, `${name}.png`),
        fullPage: true,
        animations: "disabled",
      });
    },
    { auto: true },
  ],

  uniqueName: async ({}, runTest, testInfo) => {
    const worker = testInfo.parallelIndex;
    let next = 0;
    await runTest((label) => `e2e-${worker}-${label}-${next++}`);
  },
});

export { expect, type Page } from "@playwright/test";
