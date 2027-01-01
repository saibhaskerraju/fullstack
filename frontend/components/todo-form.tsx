"use client";

// Worked example, removed by `task init`: a form, as frontend/CLAUDE.md wants
// one — react-hook-form with a zod schema, a labelled input, and errors in a
// role="alert" so a screen reader announces them.
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { Button } from "@/components/ui/button";

const TITLE_MAX = 200;

const schema = z.object({
  title: z.string().trim().min(1, "A title is required").max(TITLE_MAX),
});

type Values = z.infer<typeof schema>;

export function TodoForm({
  onAdd,
  pending,
}: {
  onAdd: (title: string) => void;
  pending: boolean;
}) {
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<Values>({ resolver: zodResolver(schema) });

  const submit = handleSubmit((values) => {
    onAdd(values.title);
    reset();
  });

  return (
    <form onSubmit={submit} className="flex flex-col gap-2">
      <label htmlFor="todo-title" className="text-sm font-medium">
        Title
      </label>
      <div className="flex gap-2">
        <input
          id="todo-title"
          className="border-input flex-1 rounded-md border px-3 py-2 text-sm"
          autoComplete="off"
          {...register("title")}
        />
        <Button type="submit" disabled={pending}>
          Add
        </Button>
      </div>
      {errors.title && (
        <p role="alert" className="text-destructive text-sm">
          {errors.title.message}
        </p>
      )}
    </form>
  );
}
