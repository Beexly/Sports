import { describe, expect, it } from "vitest";
import { computeCfbContinuity, type CfbSnapshotPlayer } from "@/lib/picks/cfb-continuity";

describe("computeCfbContinuity (non-breaking NCAAF continuity companion)", () => {
  it("returns null cleanly with zero fallback constants when snapshots are missing", () => {
    const res = computeCfbContinuity("TEX", [], []);
    expect(res.qbStarterChanged).toBeNull();
    expect(res.offenseStarterRetentionDelta).toBeNull();
    expect(res.priorStarters).toBe(0);
    expect(res.currentStarters).toBe(0);
  });

  it("computes QB continuity change and offense starter retention delta from snapshots", () => {
    const prior: CfbSnapshotPlayer[] = [
      { team: "TEX", position: "QB", depthRank: 1, playerId: "qb1", playerName: "Arch Manning" },
      { team: "TEX", position: "RB", depthRank: 1, playerId: "rb1", playerName: "Tre Wisner" },
      { team: "TEX", position: "WR", depthRank: 1, playerId: "wr1", playerName: "Ryan Wingo" },
      { team: "TEX", position: "LT", depthRank: 1, playerId: "lt1", playerName: "Kelvin Banks" },
    ];
    const current: CfbSnapshotPlayer[] = [
      { team: "TEX", position: "QB", depthRank: 1, playerId: "qb2", playerName: "Backup QB" },
      { team: "TEX", position: "RB", depthRank: 1, playerId: "rb1", playerName: "Tre Wisner" },
      { team: "TEX", position: "WR", depthRank: 1, playerId: "wr1", playerName: "Ryan Wingo" },
      { team: "TEX", position: "LT", depthRank: 1, playerId: "lt1", playerName: "Kelvin Banks" },
    ];
    const res = computeCfbContinuity("tex", prior, current);
    expect(res.qbStarterChanged).toBe(true);
    expect(res.offenseStarterRetentionDelta).toBe(-0.25);
    expect(res.priorStarters).toBe(4);
    expect(res.currentStarters).toBe(4);
  });
});
