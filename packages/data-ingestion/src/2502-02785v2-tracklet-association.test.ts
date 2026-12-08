/**
 * Tests for ./2502-02785v2-tracklet-association (arXiv:2502.02785v2, lane=tracking).
 *
 * ACCEPTANCE GATE: ADOPT the UIED/SAR schema pattern for GSE's data layer if a 2-week prototype converts nflverse + NGS into a single queryable play/frame schema with <1% row loss on joins; REJECT porting any OpenSTARLab model to NFL data.
 */

import { describe, expect, it } from "vitest";
import * as mod from "./2502-02785v2-tracklet-association";

describe("2502-02785v2 OpenSTARLab: Open Approach for Spatio-Temporal Agent", () => {
  it("cosine distance: identical=0, orthogonal=1, invalid=null", () => {
    expect(mod.cosineDistance([1, 0], [1, 0])).toBeCloseTo(0, 10);
    expect(mod.cosineDistance([1, 0], [0, 1])).toBeCloseTo(1, 10);
    expect(mod.cosineDistance([1, 2], [1])).toBeNull();
    expect(mod.cosineDistance([0, 0], [1, 1])).toBeNull();
  });
  it("field-coordinate gate respects max distance", () => {
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, 5)).toBe(true);
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, 4.9)).toBe(false);
    expect(mod.fieldCoordinateGate({ x: 0, y: 0 }, { x: 3, y: 4 }, -1)).toBeNull();
  });
  it("jersey-number score flips on digit disagreement", () => {
    expect(mod.jerseyNumberMatchScore(0.9, true)).toBeCloseTo(0.9, 10);
    expect(mod.jerseyNumberMatchScore(0.9, false)).toBeCloseTo(0.1, 10);
    expect(mod.jerseyNumberMatchScore(1.5, true)).toBeNull();
  });
  it("greedy assignment picks the minimum-cost pairing", () => {
    const a = mod.greedyBipartiteAssignment([[1, 5], [4, 2]]);
    expect(a).not.toBeNull();
    expect(a!.map((x) => x.col)).toEqual([0, 1]);
    expect(a!.reduce((s, x) => s + x.cost, 0)).toBe(3);
    expect(mod.greedyBipartiteAssignment([[1, 2], [3]])).toBeNull();
  });
  it("gap interpolation hits the midpoint", () => {
    const p = mod.interpolateTrackletGap({ x: 0, y: 0, t: 0 }, { x: 10, y: 20, t: 10 }, 5);
    expect(p).not.toBeNull();
    expect(p!.x).toBeCloseTo(5, 10);
    expect(p!.y).toBeCloseTo(10, 10);
    expect(mod.interpolateTrackletGap({ x: 0, y: 0, t: 0 }, { x: 10, y: 20, t: 10 }, 11)).toBeNull();
  });
  it("validates UIED/SAR join loss gate under 1% and fails closed on losses", () => {
    const events = [
      { playId: "p1", eventTs: 1.0, eventType: "snap" },
      { playId: "p2", eventTs: 2.0, eventType: "throw" },
    ];
    const frames = [
      { playId: "p1", frameTs: 1.02, x: 25, y: 26 },
      { playId: "p2", frameTs: 1.98, x: 35, y: 12 },
    ];
    const okJoin = mod.joinUiedSarPlayFrames(events, frames, 0.05)!;
    expect(okJoin.rowLossRate).toBe(0);
    expect(okJoin.passesJoinLossGate).toBe(true);
    expect(okJoin.joinedRows).toHaveLength(2);

    const badJoin = mod.joinUiedSarPlayFrames(events, [frames[0]!], 0.05)!;
    expect(badJoin.unmatchedEvents).toBe(1);
    expect(badJoin.passesJoinLossGate).toBe(false);
    expect(mod.joinUiedSarPlayFrames([], frames)).toBeNull();
  });
  it("conserves terminal delta-EPA under gamma=1 dense per-frame reward shaping", () => {
    const res = mod.shapeDensePerFrameEpaRewards([0.0, 0.25, 0.85, 1.4], 2.1, 1.0)!;
    expect(res.perFrameRewards).toHaveLength(3);
    expect(res.conservationResidual).toBeLessThan(1e-12);
    expect(mod.shapeDensePerFrameEpaRewards([0.1], 1.0, 1.0)).toBeNull();
  });
});
