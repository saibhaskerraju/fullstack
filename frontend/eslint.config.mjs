import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import prettier from "eslint-config-prettier/flat";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // The pre-commit hook runs ESLint from the repo root; point Next's rules at this folder.
  { settings: { next: { rootDir: import.meta.dirname } } },
  {
    files: ["**/*.{ts,tsx,mts}"],
    rules: {
      "@typescript-eslint/consistent-type-imports": [
        "error",
        { prefer: "type-imports", fixStyle: "inline-type-imports" },
      ],
      "@typescript-eslint/no-unused-vars": [
        "error",
        {
          argsIgnorePattern: "^_",
          varsIgnorePattern: "^_",
          caughtErrorsIgnorePattern: "^_",
        },
      ],
    },
  },
  // Small functions that do one thing (decision/006).
  {
    files: ["**/*.{ts,tsx,mts}"],
    ignores: ["**/*.test.{ts,tsx}", "**/components/ui/**", "**/e2e/**"],
    rules: {
      complexity: ["error", 10],
      "max-lines-per-function": [
        "error",
        { max: 80, skipBlankLines: true, skipComments: true },
      ],
    },
  },
  // Use `log` from lib/log.ts, which also reaches Application Insights.
  {
    files: ["**/*.{ts,tsx,mts}"],
    ignores: ["**/lib/log.ts"],
    rules: { "no-console": "error" },
  },
  // Components call the typed functions in lib/api, never axios itself.
  {
    files: ["**/*.{ts,tsx}"],
    ignores: ["**/lib/api/**"],
    rules: {
      "no-restricted-imports": [
        "error",
        { name: "axios", message: "Add a function to lib/api/<resource>.ts." },
      ],
    },
  },
  // TypeScript only: any JavaScript source file is an error. Only *.config.mjs
  // (eslint/postcss config) is exempt because those tools require JS configs.
  {
    files: ["**/*.{js,jsx,cjs,mjs}"],
    ignores: ["**/*.config.mjs"],
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "Program",
          message:
            "JavaScript files are not allowed in this project. Use TypeScript (.ts/.tsx).",
        },
      ],
    },
  },
  // Must be last: disables ESLint rules that conflict with Prettier.
  prettier,
  globalIgnores([
    "**/.next/**",
    "**/out/**",
    "**/build/**",
    "**/coverage/**",
    "**/next-env.d.ts",
  ]),
]);

export default eslintConfig;
