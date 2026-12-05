"use client";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
// >>> layer:api
import { HealthStatus } from "@/components/health-status";
// <<< layer:api

export default function Home() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-2xl">
        <CardHeader>
          <CardTitle className="text-3xl">Fullstack</CardTitle>
          <CardDescription>Your app starts here.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-2">
          {/* >>> layer:api */}
          <p className="text-muted-foreground">
            Response from <code>GET /api/health</code> (proxied to the FastAPI
            backend):
          </p>
          <HealthStatus />
          {/* <<< layer:api */}
        </CardContent>
      </Card>
    </main>
  );
}
