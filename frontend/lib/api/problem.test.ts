import { AxiosError, AxiosHeaders } from "axios";
import { describe, expect, it } from "vitest";

import { describeError } from "@/lib/api/problem";

const axiosErrorWith = (status: number, data: unknown) =>
  new AxiosError("Request failed", "ERR_BAD_RESPONSE", undefined, undefined, {
    status,
    statusText: "",
    data,
    headers: {},
    config: { headers: new AxiosHeaders() },
  });

describe("describeError", () => {
  it("uses the problem detail when the backend sends one", () => {
    const error = axiosErrorWith(404, {
      type: "about:blank",
      title: "Not Found",
      status: 404,
      detail: "thing 7 does not exist",
    });

    expect(describeError(error)).toBe("thing 7 does not exist");
  });

  it("falls back to the problem title without a detail", () => {
    const error = axiosErrorWith(500, {
      type: "about:blank",
      title: "Internal Server Error",
      status: 500,
    });

    expect(describeError(error)).toBe("Internal Server Error");
  });

  it("reports the HTTP status for a non-problem error body", () => {
    expect(describeError(axiosErrorWith(502, "Bad gateway"))).toBe(
      "Request failed (HTTP 502)",
    );
  });

  it("uses the message of a plain error", () => {
    expect(describeError(new Error("boom"))).toBe("boom");
  });
});
