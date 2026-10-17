import { type NextRequest, NextResponse } from "next/server";

// Rewrites /api/* to ${BACKEND_BASEURL}/api/* so the browser only ever talks to
// the Next.js origin. BACKEND_BASEURL is the backend as seen from the Next.js
// server.
function getBackendUrl(): URL {
  const backendBaseUrl = process.env.BACKEND_BASEURL;
  if (!backendBaseUrl) {
    throw new Error(
      "BACKEND_BASEURL environment variable is not set; it is required to proxy /api requests to the backend.",
    );
  }
  return new URL(backendBaseUrl);
}

export function proxy(request: NextRequest) {
  const target = new URL(
    request.nextUrl.pathname + request.nextUrl.search,
    getBackendUrl(),
  );
  return NextResponse.rewrite(target);
}

export const config = {
  matcher: "/api/:path*",
};
