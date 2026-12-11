import { isAxiosError } from "axios";

/** RFC 9457 problem details, the backend's error body. */
export type Problem = {
  type: string;
  title: string;
  status: number;
  detail?: string;
  errors?: { loc: (string | number)[]; msg: string; type: string }[];
};

const isProblem = (value: unknown): value is Problem =>
  typeof value === "object" &&
  value !== null &&
  "title" in value &&
  "status" in value;

/** A message fit to show a user for any error thrown by an API call. */
export const describeError = (error: unknown): string => {
  if (isAxiosError(error)) {
    const body: unknown = error.response?.data;
    if (isProblem(body)) return body.detail ?? body.title;
    if (error.response)
      return `${error.message} (HTTP ${error.response.status})`;
    return error.message;
  }
  return error instanceof Error ? error.message : "Unknown error";
};
