import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { FRONTIER_SIGNAL_CATALOG, findFrontierSignal } from "../frontier-signal-catalog.js";

const REPO_ROOT = resolve(__dirname, "../../../..");

describe("FRONTIER_SIGNAL_CATALOG", () => {
  it("contains strength.opp_adj_epa and all 5 core frontier signals backed by real files", () => {
    expect(FRONTIER_SIGNAL_CATALOG.length).toBe(5);
    expect(findFrontierSignal("strength.opp_adj_epa")).toBeDefined();
    for (const spec of FRONTIER_SIGNAL_CATALOG) {
      expect(existsSync(resolve(REPO_ROOT, spec.modulePath))).toBe(true);
      expect(existsSync(resolve(REPO_ROOT, spec.testPath))).toBe(true);
    }
  });
});
