// Worked example, removed by `task init`: every function in a resource module
// calls the path the contract says it does, through the same-origin proxy.
import { afterEach, describe, expect, it, vi } from "vitest";

import { api } from "@/lib/api/client";
import {
  createTodo,
  deleteTodo,
  getTodo,
  listTodos,
  updateTodo,
} from "@/lib/api/todos";

const todo = {
  id: "11111111-1111-1111-1111-111111111111",
  title: "written",
  done: false,
  created_at: "2026-12-31T00:00:00Z",
  updated_at: "2026-12-31T00:00:00Z",
};

afterEach(() => {
  vi.restoreAllMocks();
});

describe("todos api", () => {
  it("lists a page", async () => {
    const body = { items: [todo], total: 1, limit: 20, offset: 0 };
    const get = vi.spyOn(api, "get").mockResolvedValue({ data: body });

    await expect(listTodos()).resolves.toEqual(body);
    expect(get).toHaveBeenCalledWith("/v1/todos");
  });

  it("reads one", async () => {
    const get = vi.spyOn(api, "get").mockResolvedValue({ data: todo });

    await expect(getTodo(todo.id)).resolves.toEqual(todo);
    expect(get).toHaveBeenCalledWith(`/v1/todos/${todo.id}`);
  });

  it("creates one", async () => {
    const post = vi.spyOn(api, "post").mockResolvedValue({ data: todo });

    await expect(createTodo({ title: "written" })).resolves.toEqual(todo);
    expect(post).toHaveBeenCalledWith("/v1/todos", { title: "written" });
  });

  it("patches one", async () => {
    const patch = vi.spyOn(api, "patch").mockResolvedValue({ data: todo });

    await expect(updateTodo(todo.id, { done: true })).resolves.toEqual(todo);
    expect(patch).toHaveBeenCalledWith(`/v1/todos/${todo.id}`, { done: true });
  });

  it("deletes one", async () => {
    const remove = vi.spyOn(api, "delete").mockResolvedValue({ data: null });

    await expect(deleteTodo(todo.id)).resolves.toBeUndefined();
    expect(remove).toHaveBeenCalledWith(`/v1/todos/${todo.id}`);
  });
});
