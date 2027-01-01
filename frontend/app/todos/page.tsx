"use client";

// Worked example, removed by `task init`: a client-rendered screen (ADR-003)
// whose data comes from the API through the proxy.
import { TodoList } from "@/components/todo-list";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

export default function TodosPage() {
  return (
    <main className="flex min-h-screen items-start justify-center p-4">
      <Card className="mt-16 w-full max-w-2xl">
        <CardHeader>
          {/* CardTitle renders a div, so the heading is spelled out here: every
              screen needs one real heading to be navigable. */}
          <CardTitle className="text-3xl">
            <h1>Todos</h1>
          </CardTitle>
          <CardDescription>
            An example resource: every endpoint, every state.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <TodoList />
        </CardContent>
      </Card>
    </main>
  );
}
