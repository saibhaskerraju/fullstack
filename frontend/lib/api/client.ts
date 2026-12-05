import axios from "axios";

import type { components } from "@/lib/api/schema";

// All browser -> backend traffic goes through the Next.js proxy (see proxy.ts),
// so the base URL is the same-origin /api prefix, never the backend host.
export const api = axios.create({ baseURL: "/api" });

/** Request and response shapes generated from contract/openapi.json. */
export type Schemas = components["schemas"];
