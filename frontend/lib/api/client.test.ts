import { AxiosError, type AxiosAdapter, CanceledError } from "axios";
import { beforeEach, expect, it, vi } from "vitest";

import { api } from "@/lib/api/client";
import { log } from "@/lib/log";

vi.mock("@/lib/log", () => ({ log: { info: vi.fn(), warn: vi.fn() } }));

/** Answers instead of the network; everything else in the client is real. */
const answering =
  (status: number): AxiosAdapter =>
  async (config) => {
    const response = { data: {}, status, statusText: "", headers: {}, config };
    if (status < 400) return response;
    throw new AxiosError("refused", undefined, config, undefined, response);
  };

const lines = (method: "info" | "warn") =>
  vi.mocked(log[method]).mock.calls.map(([line]) => line);

beforeEach(() => vi.clearAllMocks());

it("logs a call and its response, without what the user typed", async () => {
  await api.post(
    "/v1/things?owner=Sam",
    { title: "Buy milk" },
    { adapter: answering(201) },
  );

  expect(lines("info")).toEqual([
    "sending POST /api/v1/things",
    expect.stringMatching(
      /^POST \/api\/v1\/things response received in \d+ ms$/,
    ),
  ]);
});

it("logs a refused call as a warning and still rejects", async () => {
  const call = api.post("/v1/things", {}, { adapter: answering(409) });

  await expect(call).rejects.toThrow("refused");
  expect(lines("warn")).toEqual([
    expect.stringMatching(
      /^POST \/api\/v1\/things failed with status 409 in \d+ ms$/,
    ),
  ]);
});

it("says when there was no response at all", async () => {
  const adapter: AxiosAdapter = async (config) => {
    throw new AxiosError("Network Error", "ERR_NETWORK", config);
  };

  await expect(api.get("/v1/things", { adapter })).rejects.toThrow();
  expect(lines("warn")).toEqual([
    expect.stringMatching(/failed with no response in \d+ ms$/),
  ]);
});

it("does not report a cancelled call as a failure", async () => {
  const adapter: AxiosAdapter = async (config) => {
    throw new CanceledError(undefined, config);
  };

  await expect(api.get("/v1/things", { adapter })).rejects.toThrow();
  expect(lines("warn")).toEqual([]);
});
