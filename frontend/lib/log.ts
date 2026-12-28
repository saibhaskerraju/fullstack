import { SeverityLevel } from "@microsoft/applicationinsights-web";
import loglevel from "loglevel";

const PREFIX = "[Frontend]";
const DEFAULT_LEVEL = "INFO";

// The backend's LOG_LEVEL names, so both services take the same value.
const LEVELS: Record<string, loglevel.LogLevelDesc> = {
  DEBUG: "debug",
  INFO: "info",
  WARNING: "warn",
  ERROR: "error",
};

const SEVERITIES = {
  debug: SeverityLevel.Verbose,
  info: SeverityLevel.Information,
  warn: SeverityLevel.Warning,
  error: SeverityLevel.Error,
};

type Method = keyof typeof SEVERITIES;
export type LogSink = (message: string, severity: SeverityLevel) => void;

let sink: LogSink | null = null;
// Lines logged before App Insights finishes initializing are replayed once a
// sink is attached, so startup logs are not lost.
const pending: Array<[Method, string]> = [];

// loglevel turns every method below the level into a no-op, so nothing here
// compares levels. Two loggers, because replayed lines go to App Insights only.
const browser = loglevel.getLogger("console");
const telemetry = loglevel.getLogger("telemetry");
telemetry.methodFactory = (method) => (message: string) =>
  sink?.(message, SEVERITIES[method as Method]);

/** Sets the least serious line to write and send; an unknown name means INFO. */
export function setLogLevel(name: string | null | undefined) {
  const level = LEVELS[(name ?? DEFAULT_LEVEL).toUpperCase()] ?? "info";
  // false: do not remember the level in the visitor's browser.
  browser.setLevel(level, false);
  telemetry.setLevel(level, false);
}
setLogLevel(DEFAULT_LEVEL);

const format = (args: unknown[]) =>
  [
    PREFIX,
    ...args.map((a) =>
      a instanceof Error
        ? (a.stack ?? a.message)
        : typeof a === "string"
          ? a
          : JSON.stringify(a),
    ),
  ].join(" ");

function emit(method: Method, args: unknown[]) {
  browser[method](PREFIX, ...args);
  const message = format(args);
  if (sink) telemetry[method](message);
  else pending.push([method, message]);
}

export const log = {
  debug: (...args: unknown[]) => emit("debug", args),
  info: (...args: unknown[]) => emit("info", args),
  warn: (...args: unknown[]) => emit("warn", args),
  error: (...args: unknown[]) => emit("error", args),
};

export function setLogSink(next: LogSink | null) {
  sink = next;
  if (!sink) return;
  for (const [method, message] of pending.splice(0)) telemetry[method](message);
}
