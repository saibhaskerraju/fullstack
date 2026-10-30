import { SeverityLevel } from "@microsoft/applicationinsights-web";

const PREFIX = "[Frontend]";

export type LogSink = (message: string, severity: SeverityLevel) => void;

let sink: LogSink | null = null;
// Lines logged before App Insights finishes initializing are replayed once a
// sink is attached, so startup logs are not lost.
const pending: Array<[string, SeverityLevel]> = [];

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

function emit(
  method: "info" | "warn" | "error",
  severity: SeverityLevel,
  args: unknown[],
) {
  console[method](PREFIX, ...args);
  const message = format(args);
  if (sink) sink(message, severity);
  else pending.push([message, severity]);
}

export const log = {
  info: (...args: unknown[]) => emit("info", SeverityLevel.Information, args),
  warn: (...args: unknown[]) => emit("warn", SeverityLevel.Warning, args),
  error: (...args: unknown[]) => emit("error", SeverityLevel.Error, args),
};

export function setLogSink(next: LogSink | null) {
  sink = next;
  if (!sink) return;
  for (const [message, severity] of pending.splice(0)) sink(message, severity);
}
