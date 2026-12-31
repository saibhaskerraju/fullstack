import { defineConfig, devices } from "@playwright/test";

// Runs against a stack that is already up (task e2e starts it).
//
// Project dependencies, not globalSetup/globalTeardown: Playwright documents
// those as lacking features, and the gate in global.teardown.ts wants the full
// test runtime. `setup` proves the operation-coverage rule can fail; `coverage`
// applies it once every browser test has run. Never pass --no-deps: it skips
// the teardown project, and so the gate.
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  forbidOnly: true,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? "http://localhost:3000",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "setup",
      testMatch: /global\.setup\.ts/,
      teardown: "coverage",
    },
    {
      name: "coverage",
      testMatch: /global\.teardown\.ts/,
    },
    {
      name: "chromium",
      use: { ...devices["Desktop Chrome"] },
      testIgnore: /global\.(setup|teardown)\.ts/,
      dependencies: ["setup"],
    },
  ],
});
