import { api, type Schemas } from "@/lib/api/client";
import { log } from "@/lib/log";

export type HealthResponse = Schemas["HealthResponse"];

/** GET /api/health: backend liveness. */
export const getHealth = async (): Promise<HealthResponse> => {
  log.info("sending health request");
  const started = performance.now();
  const { data } = await api.get<HealthResponse>("/health");
  log.info(
    `health response received in ${Math.round(performance.now() - started)} ms`,
  );
  return data;
};
