"use client";

// Worked example, removed by `task init`: the detail screen that pairs with the
// list. Every endpoint needs a screen behind it — the operation-coverage gate
// fails `task e2e` otherwise (decision/008).
import { useParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";

import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { describeError } from "@/lib/api/problem";
import { getTodo } from "@/lib/api/todos";

export default function TodoDetailPage() {
  const { id } = useParams<{ id: string }>();
  const todo = useQuery({
    queryKey: ["todos", id],
    queryFn: () => getTodo(id),
  });

  return (
    <main className="flex min-h-screen items-start justify-center p-4">
      <Card className="mt-16 w-full max-w-2xl">
        <CardHeader>
          <CardTitle className="text-3xl">
            <h1>{todo.data?.title ?? "Todo"}</h1>
          </CardTitle>
          <CardDescription>One todo, read by its own endpoint.</CardDescription>
        </CardHeader>
        <CardContent>
          {todo.isPending && <p className="text-muted-foreground">Loading…</p>}
          {todo.isError && (
            <p role="alert" className="text-destructive">
              Error: {describeError(todo.error)}
            </p>
          )}
          {todo.data && (
            <dl className="grid grid-cols-[6rem_1fr] gap-y-2 text-sm">
              <dt className="text-muted-foreground">Done</dt>
              <dd>{todo.data.done ? "Yes" : "No"}</dd>
              <dt className="text-muted-foreground">Created</dt>
              <dd>{todo.data.created_at}</dd>
            </dl>
          )}
        </CardContent>
      </Card>
    </main>
  );
}
