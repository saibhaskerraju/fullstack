import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

// Standard: no server-side rendering of app content (decision/003). Every page
// is a client component and no server actions exist.
const SOURCE_DIRS = ["app", "components", "lib"];

const sourceFiles = (dir: string): string[] =>
  readdirSync(dir, { recursive: true, encoding: "utf8" })
    .filter((file) => /\.(ts|tsx)$/.test(file))
    .map((file) => join(dir, file));

const read = (file: string) => readFileSync(file, "utf8");

describe("client-side rendering standard", () => {
  it("marks every page as a client component", () => {
    const pages = sourceFiles("app").filter((file) =>
      file.endsWith("page.tsx"),
    );

    expect(pages.length).toBeGreaterThan(0);
    for (const page of pages) {
      expect(read(page).startsWith('"use client";'), page).toBe(true);
    }
  });

  it("has no server actions", () => {
    const withServerActions = SOURCE_DIRS.flatMap(sourceFiles).filter((file) =>
      /^\s*["']use server["']/m.test(read(file)),
    );

    expect(withServerActions).toEqual([]);
  });
});
