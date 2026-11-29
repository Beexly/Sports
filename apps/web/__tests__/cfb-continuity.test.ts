import { describe, expect, it } from "vitest";
import { computeCfbContinuity } from "../lib/picks/cfb-continuity";

describe("cfb-continuity", () => {
  it("returns null continuity cleanly when snapshots are empty", () => {
    const res = computeCfbContinuity("UGA", [], []);
    expect(res.qbStarterChanged).toBeNull();
    expect(res.qbStatus).toBe("NO_QB_SNAPSHOT");
    expect(res.offenseStarterRetentionDelta).toBeNull();
  });

  it("ignores defensive/ST starters, trims name punctuation, and flags missing QB fail-closed", () => {
    const prior = [
      { team: "ARIZ", position: "QB", depthRank: 1, playerId: null, playerName: "Noah Fifita Jr." },
      { team: "ARIZ", position: "WR", depthRank: 1, playerId: null, playerName: "Tetairoa McMillan" },
      { team: "ARIZ", position: "LB", depthRank: 1, playerId: null, playerName: "Linebacker A" },
      { team: "ARIZ", position: "K", depthRank: 1, playerId: null, playerName: "Kicker A" },
    ];
    const currentUnchanged = [
      { team: "ARI", position: "QB", depthRank: 1, playerId: null, playerName: "Noah Fifita Jr" },
      { team: "ARI", position: "WR", depthRank: 1, playerId: null, playerName: "Tetairoa McMillan" },
      { team: "ARI", position: "LB", depthRank: 1, playerId: null, playerName: "Different LB" },
    ];
    const resOk = computeCfbContinuity("ARIZ", prior, currentUnchanged);
    expect(resOk.priorStarters).toBe(2);
    expect(resOk.currentStarters).toBe(2);
    expect(resOk.qbStarterChanged).toBe(false);
    expect(resOk.qbStatus).toBe("UNCHANGED");
    expect(resOk.offenseStarterRetentionDelta).toBe(0);

    // Current QB missing when prior QB existed MUST fail closed (qbStarterChanged = true)
    const currentMissingQb = [
      { team: "ARI", position: "WR", depthRank: 1, playerId: null, playerName: "Tetairoa McMillan" },
    ];
    const resMissing = computeCfbContinuity("ARI", prior, currentMissingQb);
    expect(resMissing.qbStarterChanged).toBe(true);
    expect(resMissing.qbStatus).toBe("CURRENT_QB_MISSING");

    // Empty playerNames without playerId must not fabricate a match
    const emptyNames = [
      { team: "ARI", position: "WR", depthRank: 1, playerId: null, playerName: "   " },
    ];
    const resEmpty = computeCfbContinuity("ARI", emptyNames, emptyNames);
    expect(resEmpty.offenseStarterRetentionDelta).toBeNull();
  });
});
