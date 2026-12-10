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
