import {
  type AxiosInstance,
  type InternalAxiosRequestConfig,
  isAxiosError,
  isCancel,
} from "axios";

import { log } from "@/lib/log";

const started = new WeakMap<InternalAxiosRequestConfig, number>();

/** "POST /api/v1/todos": never the query string or the body. */
const describe = ({ method, baseURL, url }: InternalAxiosRequestConfig) =>
  `${method?.toUpperCase()} ${baseURL ?? ""}${url?.split("?")[0] ?? ""}`;

const elapsed = (config: InternalAxiosRequestConfig) =>
  `${Math.round(performance.now() - (started.get(config) ?? performance.now()))} ms`;

function logFailure(error: unknown) {
  if (!isAxiosError(error) || !error.config || isCancel(error)) return;
  const status = error.response
    ? `status ${error.response.status}`
    : "no response";
  log.warn(
    `${describe(error.config)} failed with ${status} in ${elapsed(error.config)}`,
  );
}

/** Logs every call this client makes, so no API function has to. */
export function logRequests(client: AxiosInstance) {
  client.interceptors.request.use((config) => {
    started.set(config, performance.now());
    log.info(`sending ${describe(config)}`);
    return config;
  });
  client.interceptors.response.use(
    (response) => {
      log.info(
        `${describe(response.config)} response received in ${elapsed(response.config)}`,
      );
      return response;
    },
    (error: unknown) => {
      logFailure(error);
      return Promise.reject(error);
    },
  );
}
