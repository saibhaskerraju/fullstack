"use client";

// Worked example, removed by `task init`: the four states every screen handles
// (frontend/CLAUDE.md) — loading, empty, error and success — with the server
// read and both writes going through TanStack Query.
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";

import { TodoForm } from "@/components/todo-form";
import { Button } from "@/components/ui/button";
import { describeError } from "@/lib/api/problem";
import {
  createTodo,
  deleteTodo,
  listTodos,
  updateTodo,
  type Todo,
} from "@/lib/api/todos";

const KEY = ["todos"];

export function TodoList() {
  const client = useQueryClient();
  const todos = useQuery({ queryKey: KEY, queryFn: listTodos });
  const invalidate = () => client.invalidateQueries({ queryKey: KEY });

  const add = useMutation({
    mutationFn: (title: string) => createTodo({ title }),
    onSuccess: invalidate,
  });
  const toggle = useMutation({
    mutationFn: (todo: Todo) => updateTodo(todo.id, { done: !todo.done }),
    onSuccess: invalidate,
  });
  const remove = useMutation({
    mutationFn: (todo: Todo) => deleteTodo(todo.id),
    onSuccess: invalidate,
  });

  const failure = add.error ?? toggle.error ?? remove.error ?? todos.error;

  return (
    <div className="space-y-4">
      <TodoForm onAdd={add.mutate} pending={add.isPending} />

      {failure && (
        <p role="alert" className="text-destructive text-sm">
          Error: {describeError(failure)}
        </p>
      )}

      {todos.isPending && <p className="text-muted-foreground">Loading…</p>}

      {todos.data?.items.length === 0 && (
        <p className="text-muted-foreground">Nothing to do yet.</p>
      )}

      {todos.data && todos.data.items.length > 0 && (
        <ul className="divide-border divide-y">
          {todos.data.items.map((todo) => (
            <li key={todo.id} className="flex items-center gap-3 py-2">
              <input
                type="checkbox"
                checked={todo.done}
                aria-label={`Done: ${todo.title}`}
                onChange={() => toggle.mutate(todo)}
              />
              <Link href={`/todos/${todo.id}`} className="flex-1 underline">
                {todo.title}
              </Link>
              <Button
                variant="ghost"
                aria-label={`Delete: ${todo.title}`}
                onClick={() => remove.mutate(todo)}
              >
                Delete
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
