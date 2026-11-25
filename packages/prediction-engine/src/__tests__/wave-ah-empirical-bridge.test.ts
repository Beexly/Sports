import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import { buildDetachedOts } from "../ots-anchor.js";
import {
  computeDynamicKickoffNetEp,
  computeStateMatchedCopulaCptsQuantile,
  stripTurnoverAndOpponentFgLuck,
  verifyReceiptChainAndOtsDigest,
} from "../wave-ah-empirical-bridge.js";

describe("wave-ah-empirical-bridge", () => {
  it("BK-417 dynamic 35-yd kickoff compresses net TD value vs legacy 25-yd era", () => {
    const dyn = computeDynamicKickoffNetEp({
      rawScorePts: 6,
      preSnapEp: 2.0,
      era: "dynamic_2025_2026_35yd",
    });
    const leg = computeDynamicKickoffNetEp({
      rawScorePts: 6,
      preSnapEp: 2.0,
      era: "legacy_25yd",
    });
    expect(dyn.lineFree).toBe(true);
    expect(dyn.netNextPossessionEp).toBeCloseTo(5.833857, 4);
    expect(leg.netNextPossessionEp).toBeCloseTo(6.0992, 4);
    expect(leg.netNextPossessionEp - dyn.netNextPossessionEp).toBeGreaterThan(0.25);
  });

  it("BK-418 strips excess fumble losses and opponent FG luck symmetrically", () => {
    const unluckyTeam = stripTurnoverAndOpponentFgLuck({
      rawMargin: -4.0,
      teamFumblesLost: 2,
      totalFumblesInGame: 2,
      oppFgMadePoints: 9,
      oppFgExpectedPoints: 6.4,
    });
    expect(unluckyTeam.lineFree).toBe(true);
    expect(unluckyTeam.totalLuckComponentPts).toBeLessThan(-6.0);
    expect(unluckyTeam.luckAdjustedMargin).toBeGreaterThan(2.5);
  });

  it("BK-419 CopulaCPTS + state-matching stays narrower than or equal to Bonferroni", () => {
    const res = computeStateMatchedCopulaCptsQuantile({
      calibResidualsMulti: [
        [2, 5, 7, 10],
        [4, 6, 8, 12],
        [3, 4, 9, 11],
        [6, 10, 14, 18],
        [1, 3, 5, 8],
        [5, 8, 11, 15],
        [3, 7, 9, 13],
        [2, 4, 6, 9],
      ],
      calibStates: [
        [1, 0, 70],
        [1, 0, 70],
        [1, 0, 71],
        [0, 22, 34],
        [1, 0, 70],
        [0, 15, 42],
        [1, 0, 69],
        [1, 0, 70],
      ],
      targetState: [1, 0, 70],
      alpha: 0.2,
      bandwidth: 1.5,
    });
    expect(res.horizons).toBe(4);
    expect(res.effectiveSampleSize).toBeGreaterThan(2.0);
    for (let j = 0; j < 4; j++) {
      expect(res.copulaRadii[j]!).toBeLessThanOrEqual(res.bonferroniRadii[j]! + 1e-9);
    }
  });

  it("BK-427 verifies hash-chain, pre-kickoff SEALED privacy, and .ots commitment", () => {
    const canonicalJson = '{"model":"track1","pick_id":"gse_w12_01"}';
    const contentHashHex = createHash("sha256").update(canonicalJson, "utf8").digest("hex");
    const otsBytes = buildDetachedOts(contentHashHex, [
      "https://alice.btc.calendar.opentimestamps.org",
    ]);

    const ok = verifyReceiptChainAndOtsDigest({
      entries: [
        {
          canonicalJson,
          contentHashHex,
          prevHashHex: "0".repeat(64),
          kickoffUtc: "2026-11-29T18:00:00Z",
          publicDisclosedSelection: null,
        },
      ],
      verifyAtUtc: "2026-11-25T08:00:00Z",
      otsBytes,
      expectedOtsDigestHex: contentHashHex,
    });
    expect(ok.chainValid).toBe(true);
    expect(ok.sealedPreKickoffCount).toBe(1);
    expect(ok.otsDigestMatches).toBe(true);
    expect(ok.otsBitcoinAttested).toBe(false);

    const leaked = verifyReceiptChainAndOtsDigest({
      entries: [
        {
          canonicalJson,
          contentHashHex,
          prevHashHex: "0".repeat(64),
          kickoffUtc: "2026-11-29T18:00:00Z",
          publicDisclosedSelection: "HOME -3.5",
        },
      ],
      verifyAtUtc: "2026-11-25T08:00:00Z",
    });
    expect(leaked.chainValid).toBe(false);
  });
});
