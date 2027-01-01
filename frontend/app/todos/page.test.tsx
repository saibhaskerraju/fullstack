// Worked example, removed by `task init`.
import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import TodosPage from "@/app/todos/page";

vi.mock("@/components/todo-list", () => ({
  TodoList: () => <div data-testid="todo-list" />,
}));

describe("TodosPage", () => {
  it("renders the heading and the list", () => {
    render(<TodosPage />);

    expect(screen.getByRole("heading", { name: "Todos" })).toBeInTheDocument();
    expect(screen.getByTestId("todo-list")).toBeInTheDocument();
  });
});
