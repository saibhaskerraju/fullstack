import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { HealthStatus } from "@/components/health-status";
import { getHealth } from "@/lib/api/health";

vi.mock("@/lib/api/health", () => ({ getHealth: vi.fn() }));

const renderWithQueryClient = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <HealthStatus />
    </QueryClientProvider>,
  );
};

describe("HealthStatus", () => {
  beforeEach(() => {
    vi.mocked(getHealth).mockReset();
  });

  it("shows loading while the request is in flight", () => {
    vi.mocked(getHealth).mockReturnValue(new Promise(() => {}));

    renderWithQueryClient();

    expect(screen.getByText("Loading…")).toBeInTheDocument();
  });

  it("shows the backend response", async () => {
    vi.mocked(getHealth).mockResolvedValue({ message: "OK, I am healthy" });

    renderWithQueryClient();

    expect(await screen.findByText(/OK, I am healthy/)).toBeInTheDocument();
  });

  it("shows an error when the request fails", async () => {
    vi.mocked(getHealth).mockRejectedValue(new Error("network down"));

    renderWithQueryClient();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Error: network down",
    );
  });
});
