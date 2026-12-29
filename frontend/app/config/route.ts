import { NextResponse } from "next/server";

// Served at request time so the App Insights connection string comes from the
// container's runtime env, not the build.
export const dynamic = "force-dynamic";

export function GET() {
  return NextResponse.json(
    {
      connectionString:
        process.env.APPLICATIONINSIGHTS_CONNECTION_STRING ?? null,
      environment: process.env.ENV_MODE ?? null,
      logLevel: process.env.LOG_LEVEL ?? null,
      serviceNamespace: process.env.OTEL_SERVICE_NAMESPACE ?? null,
      serviceName: process.env.OTEL_SERVICE_NAME ?? null,
      serviceInstanceId: process.env.OTEL_SERVICE_INSTANCE_ID ?? null,
    },
    { headers: { "Cache-Control": "no-store" } },
  );
}
