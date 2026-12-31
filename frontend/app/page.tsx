"use client";

// >>> layer:template
import Link from "next/link";

// <<< layer:template
import {
  Card,
  // >>> layer:api
  CardContent,
  // <<< layer:api
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
// >>> layer:api
import { HealthStatus } from "@/components/health-status";
// <<< layer:api

const TITLE = "Fullstack";

export default function Home() {
  return (
    <main className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-2xl">
        <CardHeader>
          <CardTitle className="text-3xl">{TITLE}</CardTitle>
          <CardDescription>Your app starts here.</CardDescription>
        </CardHeader>
        {/* >>> layer:api */}
        <CardContent className="space-y-2">
          <p className="text-muted-foreground">
            Response from <code>GET /api/health</code> (proxied to the FastAPI
            backend):
          </p>
          <HealthStatus />
          {/* >>> layer:template */}
          <p>
            <Link href="/todos" className="underline">
              Todos
            </Link>
            , the worked example `task init` removes.
          </p>
          {/* <<< layer:template */}
        </CardContent>
        {/* <<< layer:api */}
      </Card>
    </main>
  );
}
