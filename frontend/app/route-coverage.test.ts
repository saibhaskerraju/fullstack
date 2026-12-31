import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// Standard: every screen is reachable in an end-to-end test (decision/008).
// Operation coverage catches an endpoint no screen calls; this catches a screen
// no test opens. Static, so it costs nothing to run with the unit tier.
const PAGES_DIR = "app";
const E2E_DIR = "e2e";

/** The route a page.tsx serves: app/todos/page.tsx -> /todos. */
const routeOf = (page: string): string => {
  const segments = page
    .split(/[/\\]/)
    .slice(0, -1)
    // Route groups and parallel routes add no path segment.
    .filter((segment) => !segment.startsWith("(") && !segment.startsWith("@"));
  return `/${segments.join("/")}`;
};

const pageRoutes = (): string[] =>
  readdirSync(PAGES_DIR, { recursive: true, encoding: "utf8" })
    .filter((file) => file.endsWith("page.tsx"))
    .map(routeOf);

const specText = (): string =>
  readdirSync(E2E_DIR, { recursive: true, encoding: "utf8" })
    .filter((file) => file.endsWith(".spec.ts"))
    .map((file) => readFileSync(join(E2E_DIR, file), "utf8"))
    .join("\n");

describe("route coverage standard", () => {
  it("opens every page in at least one end-to-end test", () => {
    const routes = pageRoutes();
    const specs = specText();

    expect(routes.length).toBeGreaterThan(0);
    const unvisited = routes.filter(
      (route) => !specs.includes(`goto("${route}")`),
    );
    expect(
      unvisited,
      `No e2e spec navigates to: ${unvisited.join(", ")}. Add a test that does ` +
        "(decision/008), or delete the page.",
    ).toEqual([]);
  });

  it("recognises a dynamic route and a route group", () => {
    expect(routeOf("page.tsx")).toBe("/");
    expect(routeOf("todos/page.tsx")).toBe("/todos");
    expect(routeOf("(marketing)/about/page.tsx")).toBe("/about");
  });
});
