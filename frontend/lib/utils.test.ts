import { expect, it } from "vitest";

import { cn } from "@/lib/utils";

it("lets a later Tailwind class override an earlier one", () => {
  expect(cn("p-2 text-sm", false, "p-4")).toBe("text-sm p-4");
});
