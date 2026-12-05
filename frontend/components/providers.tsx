"use client";

import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useState } from "react";

import { AppInsightsProvider } from "@/components/app-insights-provider";

/** Client-side providers shared by every page: telemetry and server state. */
export function Providers({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(() => new QueryClient());

  return (
    <AppInsightsProvider>
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    </AppInsightsProvider>
  );
}
