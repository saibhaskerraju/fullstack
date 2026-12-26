import react from "@vitejs/plugin-react";
import tsconfigPaths from "vite-tsconfig-paths";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [tsconfigPaths(), react()],
  test: {
    environment: "jsdom",
    setupFiles: ["./vitest.setup.ts"],
    include: ["**/*.test.{ts,tsx}"],
    exclude: ["node_modules/**", ".next/**", "e2e/**"],
    // Measured by `task test` (vitest run --coverage), not by a plain run.
    coverage: {
      include: ["{app,components,lib}/**/*.{ts,tsx}"],
      exclude: [
        "**/*.test.{ts,tsx}",
        "components/ui/**", // shadcn/ui, added by its CLI
        "lib/api/schema.d.ts", // generated
        // Template code that no app changes.
        "app/layout.tsx",
        "app/config/route.ts",
        "components/app-insights-provider.tsx",
        "lib/log.ts",
      ],
      reporter: ["text"],
      thresholds: { lines: 80, functions: 80, branches: 80, statements: 80 },
    },
  },
});
