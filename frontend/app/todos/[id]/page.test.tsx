// Worked example, removed by `task init`: the detail screen's loading and
// error states, which an end-to-end test cannot reach without mocking the API.
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import TodoDetailPage from "@/app/todos/[id]/page";
import { getTodo } from "@/lib/api/todos";

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: "abc" }),
}));
vi.mock("@/lib/api/todos", () => ({ getTodo: vi.fn() }));

const renderPage = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <TodoDetailPage />
    </QueryClientProvider>,
  );
};

describe("TodoDetailPage", () => {
  beforeEach(() => {
    vi.mocked(getTodo).mockReset();
  });

  it("shows loading while the request is in flight", () => {
    vi.mocked(getTodo).mockReturnValue(new Promise(() => {}));

    renderPage();

    expect(screen.getByText("Loading…")).toBeInTheDocument();
  });

  it("shows the todo it was asked for", async () => {
    vi.mocked(getTodo).mockResolvedValue({
      id: "abc",
      title: "read me",
      done: true,
      created_at: "2026-12-31T00:00:00Z",
      updated_at: "2026-12-31T00:00:00Z",
    });

    renderPage();

    expect(
      await screen.findByRole("heading", { name: "read me" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Yes")).toBeInTheDocument();
    expect(getTodo).toHaveBeenCalledWith("abc");
  });

  it("shows an error when the todo cannot be read", async () => {
    vi.mocked(getTodo).mockRejectedValue(new Error("No todo with id abc"));

    renderPage();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Error: No todo with id abc",
    );
  });
});
