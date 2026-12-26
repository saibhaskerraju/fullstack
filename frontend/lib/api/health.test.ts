import { expect, it, vi } from "vitest";

import { api } from "@/lib/api/client";
import { getHealth } from "@/lib/api/health";

vi.mock("@/lib/log", () => ({ log: { info: vi.fn() } }));

it("reads the backend's health through the same-origin API", async () => {
  const body = { message: "OK, I am healthy" };
  const get = vi.spyOn(api, "get").mockResolvedValue({ data: body });

  await expect(getHealth()).resolves.toEqual(body);
  expect(get).toHaveBeenCalledWith("/health");
});
