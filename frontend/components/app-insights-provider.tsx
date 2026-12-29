"use client";

import { ApplicationInsights } from "@microsoft/applicationinsights-web";
import { useEffect } from "react";

import { log, setLogLevel, setLogSink } from "@/lib/log";

// Mirrors the backend's OTel resource (OTEL_SERVICE_* env, served via /config):
// cloud_RoleName "<namespace>.<name>" so both services are distinguishable in
// the same App Insights resource.
const ENVIRONMENT_ATTRIBUTE = "deployment.environment";

type RuntimeConfig = {
  connectionString: string | null;
  environment: string | null;
  logLevel: string | null;
  serviceNamespace: string | null;
  serviceName: string | null;
  serviceInstanceId: string | null;
};

const cloudRoleName = ({ serviceNamespace, serviceName }: RuntimeConfig) =>
  [serviceNamespace, serviceName].filter(Boolean).join(".") || null;

export function AppInsightsProvider({
  children,
}: {
  children: React.ReactNode;
}) {
  useEffect(() => {
    let cancelled = false;
    fetch("/config")
      .then((res) => res.json())
      .then((config: RuntimeConfig) => {
        if (cancelled) return;
        const { connectionString, environment, serviceInstanceId } = config;
        setLogLevel(config.logLevel);
        const role = cloudRoleName(config);
        if (!connectionString) {
          log.warn("App Insights disabled: no connection string from /config");
          return;
        }
        const appInsights = new ApplicationInsights({
          config: {
            connectionString,
            enableCorsCorrelation: true,
            enableRequestHeaderTracking: true,
          },
        });
        appInsights.loadAppInsights();
        appInsights.addTelemetryInitializer((envelope) => {
          envelope.tags = envelope.tags ?? {};
          if (role) envelope.tags["ai.cloud.role"] = role;
          if (serviceInstanceId)
            envelope.tags["ai.cloud.roleInstance"] = serviceInstanceId;
          if (environment) {
            envelope.data = envelope.data ?? {};
            envelope.data[ENVIRONMENT_ATTRIBUTE] = environment;
          }
        });
        appInsights.trackPageView();
        // Route log.* to the traces table (mirrors the backend's logging export).
        setLogSink((message, severityLevel) =>
          appInsights.trackTrace({ message, severityLevel }),
        );
        log.info("App Insights initialized");
      })
      .catch((error: unknown) => {
        // Telemetry is best-effort; never break the app over it.
        log.error("App Insights init failed:", error);
      });
    return () => {
      cancelled = true;
      setLogSink(null);
    };
  }, []);

  return <>{children}</>;
}
