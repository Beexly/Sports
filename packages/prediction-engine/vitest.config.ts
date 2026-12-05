import { defineConfig } from "vitest/config";

export default defineConfig({
  test: {
    globals: true,
    environment: "node",
    // `test/**` is included because the goal spec's section 6 puts the
    // PR-blocking gates there (do-calculus-verifiers.spec.ts and
    // causal-engine.mutation-v3.spec.ts). WITHOUT THIS THEY WOULD NEVER
    // RUN: the package's `npm test` is `vitest run`, and a `test/` root
    // outside the include pattern is not collected. A gate that is not
    // executed is not a gate, and this file would have sat in the
    // repository looking like one.
    include: [
      "src/__tests__/**/*.test.ts",
      "src/__tests__/**/*.spec.ts",
      "src/engine/**/*.test.ts",
      "src/engine/**/*.spec.ts",
      // The coach-sim cadence seal tests guard the money path: a Tuesday v1.0 lock
      // must advance through injury overlays with coachMindsetHash and tau
      // byte-identical. They sat outside this include list and therefore never ran
      // under `npm test`; an unexecuted gate is not a gate.
      "src/coach-sim/**/*.test.ts",
      "src/nfl/**/*.test.ts",
      "src/nfl/**/*.spec.ts",
      "src/reasoning/**/*.test.ts",
      "src/reasoning/**/*.spec.ts",
      "src/expected-metrics/**/*.test.ts",
      "src/promotion/__tests__/**/*.test.ts",
      "src/calibration/**/*.test.ts",
      "src/signals/**/*.test.ts",
      "src/edge-lab/**/*.test.ts",
      "src/public-baseline/**/*.test.ts",
      "src/weather/**/*.test.ts",
      "src/dfs/**/*.test.ts",
      "test/**/*.spec.ts",
      "test/**/*.test.ts",
    ],
    exclude: [
      "**/node_modules/**",
      // `*.node.test.ts` files are node:test suites (same pattern as the MIND
      // falsification suite): vitest collects them via the src/nfl include
      // above and fails them with "No test suite found". CI runs them under
      // `node --import tsx --test` in their own step instead.
      "**/*.node.test.ts",
      "src/reasoning/__tests__/mind-reasoning.mutation-v2.spec.ts",
    ],
    isolate: false,
    pool: "forks",
  },
});
