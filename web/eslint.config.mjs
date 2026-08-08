import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";
import jsxA11y from "eslint-plugin-jsx-a11y";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Explicit, not just eslint-config-next's bundled subset — Phase 5a
  // (accessibility) needs future regressions caught automatically, same
  // spirit as the backend's ruff/mypy gate. Rules only (no `plugins` key):
  // eslint-config-next's core-web-vitals preset already registers the
  // jsx-a11y plugin instance, so redeclaring it here throws a
  // "Cannot redefine plugin" ConfigError.
  { rules: jsxA11y.flatConfigs.recommended.rules },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;
