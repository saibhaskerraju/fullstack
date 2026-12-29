import { SeverityLevel } from "@microsoft/applicationinsights-web";
import { afterEach, expect, it, vi } from "vitest";

import { log, setLogLevel, setLogSink } from "@/lib/log";

function logOneOfEach() {
  log.debug("d");
  log.info("i");
  log.warn("w");
  log.error("e");
}

afterEach(() => {
  setLogSink(vi.fn()); // empties what is still waiting
  setLogSink(null);
  setLogLevel("INFO");
});

it.each([
  ["DEBUG", ["d", "i", "w", "e"]],
  ["INFO", ["i", "w", "e"]],
  ["WARNING", ["w", "e"]],
  ["ERROR", ["e"]],
  ["error", ["e"]],
  ["LOUD", ["i", "w", "e"]],
  [null, ["i", "w", "e"]],
])("at %s sends only that level and above", (level, expected) => {
  const sink = vi.fn();
  setLogLevel(level);
  setLogSink(sink);

  logOneOfEach();

  expect(sink.mock.calls.map(([message]) => message)).toEqual(
    expected.map((line) => `[Frontend] ${line}`),
  );
});

it("applies the level to lines logged before App Insights was ready", () => {
  const sink = vi.fn();
  logOneOfEach();

  setLogLevel("ERROR");
  setLogSink(sink);

  expect(sink.mock.calls).toEqual([["[Frontend] e", SeverityLevel.Error]]);
});

it("applies the level to the browser's console", () => {
  const info = vi.spyOn(console, "info").mockImplementation(() => {});
  const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
  setLogLevel("WARNING");

  log.info("i");
  log.warn("w");

  expect(info).not.toHaveBeenCalled();
  expect(warn).toHaveBeenCalledWith("[Frontend]", "w");
  vi.restoreAllMocks();
});
