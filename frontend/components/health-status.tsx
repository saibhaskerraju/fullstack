"use client";

import { useQuery } from "@tanstack/react-query";

import { getHealth } from "@/lib/api/health";
import { describeError } from "@/lib/api/problem";

/** Shows the backend liveness probe, with loading and error states. */
export function HealthStatus() {
  const health = useQuery({ queryKey: ["health"], queryFn: getHealth });

  if (health.isPending)
    return <p className="text-muted-foreground">Loading…</p>;
  if (health.isError)
    return (
      <p role="alert" className="text-destructive">
        Error: {describeError(health.error)}
      </p>
    );
  return (
    <pre className="rounded-md bg-muted p-4 text-sm">
      {JSON.stringify(health.data, null, 2)}
    </pre>
  );
}
