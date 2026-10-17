"use client";

import { isAxiosError } from "axios";
import { useEffect, useState } from "react";

import { getHealth, type HealthResponse } from "@/lib/api";

type HealthState =
  | { status: "loading" }
  | { status: "ok"; data: HealthResponse }
  | { status: "error"; message: string };

export default function Home() {
  const [health, setHealth] = useState<HealthState>({ status: "loading" });

  useEffect(() => {
    let cancelled = false;
    getHealth()
      .then((data) => {
        if (!cancelled) setHealth({ status: "ok", data });
      })
      .catch((error: unknown) => {
        if (cancelled) return;
        const message = isAxiosError(error)
          ? `${error.message}${error.response ? ` (HTTP ${error.response.status})` : ""}`
          : error instanceof Error
            ? error.message
            : "Unknown error";
        setHealth({ status: "error", message });
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <main className="page-shell">
      <section className="page-card">
        <h1 className="page-title">Backend health</h1>
        <p className="page-description">
          Response from <code>GET /api/health</code> (proxied to the FastAPI
          backend):
        </p>
        {health.status === "loading" && (
          <p className="page-description">Loading…</p>
        )}
        {health.status === "error" && (
          <p className="page-description">Error: {health.message}</p>
        )}
        {health.status === "ok" && (
          <pre className="page-description">
            {JSON.stringify(health.data, null, 2)}
          </pre>
        )}
      </section>
    </main>
  );
}
