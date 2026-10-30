import axios from "axios";

import { log } from "@/lib/log";

// All browser -> backend traffic goes through the Next.js proxy (see proxy.ts),
// so the base URL is the same-origin /api prefix, never the backend host.
export const api = axios.create({ baseURL: "/api" });

export type HealthResponse = { message: string };

export const getHealth = async (): Promise<HealthResponse> => {
  log.info("sending health request");
  const started = performance.now();
  try {
    const { data } = await api.get<HealthResponse>("/health");
    log.info(
      `health response received in ${Math.round(performance.now() - started)} ms`,
    );
    return data;
  } catch (error) {
    log.error("health request failed:", error);
    throw error;
  }
};
