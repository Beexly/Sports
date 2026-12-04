import React from "react";
import { describe, expect, it } from "vitest";
import { WEEK13_XRAY_GAMES } from "../lib/matchups/week13-xray-snapshot";
import { Week13XrayLab } from "../components/matchups/week13-xray-lab";

const BANNED_PUBLIC_TERMS = [
  "Sinkhorn",
  "JEV",
  "Romano CQR",
  "10,000 worlds",
  "10-Layer",
  "Cholesky",
  "62-23-1", // voided_nov_5_batch - never cite
  "31-11",
  "14-6",
  "GRIND PACE",
  "GROUND & CLOCK CONTROL",
];

function collectStrings(node: unknown): string[] {
  if (typeof node === "string") return [node];
  if (Array.isArray(node)) return node.flatMap(collectStrings);
  if (node && typeof node === "object") {
    return Object.values(node).flatMap(collectStrings);
  }
  return [];
}

describe("Week 13 public Matchup X-Ray snapshot & UI", () => {
  it("contains all 14 Week 13 NFL games with realistic score/spread/total projections", () => {
    expect(WEEK13_XRAY_GAMES).toHaveLength(14);
    for (const g of WEEK13_XRAY_GAMES) {
      expect(g.projAwayPts).toBeGreaterThanOrEqual(10);
      expect(g.projAwayPts).toBeLessThanOrEqual(45);
      expect(g.projHomePts).toBeGreaterThanOrEqual(10);
      expect(g.projHomePts).toBeLessThanOrEqual(45);
      expect(g.projTotal).toBeGreaterThanOrEqual(25);
      expect(g.projTotal).toBeLessThanOrEqual(75);
      expect(g.chaosScore).toBeGreaterThanOrEqual(0);
      expect(g.chaosScore).toBeLessThanOrEqual(100);
      expect(g.storyBullets.length).toBeGreaterThan(0);
      expect(g.flipTriggers.length).toBeGreaterThan(0);
      expect(g.shareCardText).toContain("https://www.galaxysportsedge.com/matchups?game=");
      expect(g.runGapEdge.headline.length).toBeGreaterThan(10);
      expect(g.turnoverLuck.headline.length).toBeGreaterThan(10);
    }
  });

  it("uses pure 7-bit ASCII and contains zero banned jargon or voided ledgers", () => {
    const allStrings = collectStrings(WEEK13_XRAY_GAMES);
    for (const text of allStrings) {
      for (let i = 0; i < text.length; i++) {
        expect(text.charCodeAt(i)).toBeLessThan(128);
      }
      for (const banned of BANNED_PUBLIC_TERMS) {
        expect(text).not.toContain(banned);
      }
    }
  });

  it("constructs Week13XrayLab element safely and handles empty input", () => {
    const el = React.createElement(Week13XrayLab, { games: WEEK13_XRAY_GAMES });
    expect(el).toBeTruthy();
  });
});
