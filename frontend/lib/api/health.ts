import { api, type Schemas } from "@/lib/api/client";

export type HealthResponse = Schemas["HealthResponse"];

/** GET /api/health: backend liveness. */
export const getHealth = async (): Promise<HealthResponse> => {
  const { data } = await api.get<HealthResponse>("/health");
  return data;
};
