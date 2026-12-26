import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
// >>> layer:api
import { vi } from "vitest";
// <<< layer:api

import Home from "@/app/page";

// >>> layer:api
vi.mock("@/components/health-status", () => ({
  HealthStatus: () => <p>health</p>,
}));

// <<< layer:api
it("shows the start card", () => {
  render(<Home />);

  expect(screen.getByText("Your app starts here.")).toBeInTheDocument();
});
