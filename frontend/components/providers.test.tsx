import { useQueryClient } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { Providers } from "@/components/providers";

vi.mock("@/components/app-insights-provider", () => ({
  AppInsightsProvider: ({ children }: { children: React.ReactNode }) =>
    children,
}));

const Child = () => <p>{useQueryClient() ? "has a query client" : ""}</p>;

it("gives every page a query client", () => {
  render(
    <Providers>
      <Child />
    </Providers>,
  );

  expect(screen.getByText("has a query client")).toBeInTheDocument();
});
