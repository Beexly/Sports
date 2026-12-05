import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { fractionalKellyStake } from "../kelly.js";

describe("WS3 — Architectural Wall Between ACI Uncertainty Bands & Kelly Sizing", () => {
  it("edge-lab/kelly.ts never imports conformal-kelly or passes ACI interval widths into denominators", () => {
    const src = readFileSync(resolve(__dirname, "../kelly.ts"), "utf8");
    expect(src).not.toMatch(/conformal-kelly/i);
    expect(src).not.toMatch(/intervalWidth/i);
    expect(src).not.toMatch(/gcaci/i);
    expect(fractionalKellyStake.length).toBe(2); // (p, decimalOdds, optional default lambda)
    expect(fractionalKellyStake(0.58, 1.91, 0.25)).toBeGreaterThan(0);
    expect(fractionalKellyStake(0.45, 1.91, 0.25)).toBe(0);
  });
});
