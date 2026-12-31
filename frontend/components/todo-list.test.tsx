// Worked example, removed by `task init`: the unit tier for a screen.
//
// What this tier owns (decision/008): the states a real browser cannot reach
// honestly. Loading needs a request that never settles; the error state needs
// the API to fail, and e2e may not mock it. The happy paths are proven by the
// end-to-end journey instead, so they are not repeated here.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TodoList } from "@/components/todo-list";
import { createTodo, deleteTodo, listTodos, updateTodo } from "@/lib/api/todos";

vi.mock("@/lib/api/todos", () => ({
  listTodos: vi.fn(),
  createTodo: vi.fn(),
  updateTodo: vi.fn(),
  deleteTodo: vi.fn(),
}));

const renderList = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <TodoList />
    </QueryClientProvider>,
  );
};

const page = (items: { id: string; title: string; done: boolean }[]) => ({
  items: items.map((item) => ({
    ...item,
    created_at: "2026-12-31T00:00:00Z",
    updated_at: "2026-12-31T00:00:00Z",
  })),
  total: items.length,
  limit: 20,
  offset: 0,
});

describe("TodoList", () => {
  beforeEach(() => {
    vi.mocked(listTodos).mockReset();
    vi.mocked(createTodo).mockReset();
    vi.mocked(updateTodo).mockReset();
    vi.mocked(deleteTodo).mockReset();
  });

  it("shows loading while the first request is in flight", () => {
    vi.mocked(listTodos).mockReturnValue(new Promise(() => {}));

    renderList();

    expect(screen.getByText("Loading…")).toBeInTheDocument();
  });

  it("shows an empty state when there is nothing to do", async () => {
    vi.mocked(listTodos).mockResolvedValue(page([]));

    renderList();

    expect(await screen.findByText("Nothing to do yet.")).toBeInTheDocument();
  });

  it("shows an error when the list cannot be read", async () => {
    vi.mocked(listTodos).mockRejectedValue(new Error("backend is down"));

    renderList();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Error: backend is down",
    );
  });

  it("shows an error when a write is refused", async () => {
    vi.mocked(listTodos).mockResolvedValue(page([]));
    vi.mocked(createTodo).mockRejectedValue(new Error("duplicate title"));

    renderList();
    await userEvent.type(
      await screen.findByLabelText("Title"),
      "something twice",
    );
    await userEvent.click(screen.getByRole("button", { name: "Add" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Error: duplicate title",
    );
  });

  it("refuses an empty title without calling the API", async () => {
    vi.mocked(listTodos).mockResolvedValue(page([]));

    renderList();
    await userEvent.click(await screen.findByRole("button", { name: "Add" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "A title is required",
    );
    expect(createTodo).not.toHaveBeenCalled();
  });

  it("lists what the API returned", async () => {
    vi.mocked(listTodos).mockResolvedValue(
      page([{ id: "a", title: "first", done: false }]),
    );

    renderList();

    expect(await screen.findByText("first")).toBeInTheDocument();
    expect(screen.getByLabelText("Done: first")).not.toBeChecked();
  });

  it("sends the opposite of the current state when the box is ticked", async () => {
    const todo = { id: "a", title: "first", done: false };
    vi.mocked(listTodos).mockResolvedValue(page([todo]));
    vi.mocked(updateTodo).mockResolvedValue({
      ...todo,
      done: true,
      created_at: "2026-12-31T00:00:00Z",
      updated_at: "2026-12-31T00:00:00Z",
    });

    renderList();
    await userEvent.click(await screen.findByLabelText("Done: first"));

    expect(updateTodo).toHaveBeenCalledWith("a", { done: true });
  });

  it("deletes the todo whose button was pressed", async () => {
    vi.mocked(listTodos).mockResolvedValue(
      page([
        { id: "a", title: "first", done: false },
        { id: "b", title: "second", done: false },
      ]),
    );
    vi.mocked(deleteTodo).mockResolvedValue();

    renderList();
    await userEvent.click(
      await screen.findByRole("button", { name: "Delete: second" }),
    );

    expect(deleteTodo).toHaveBeenCalledWith("b");
  });
});
