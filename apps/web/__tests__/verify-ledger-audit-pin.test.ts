import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  AUDITED_BASELINE_CUTOFF_ISO,
  AUDITED_BASELINE_PIN,
  applyAuditedBaselinePin,
  type AuditedPinPickRow,
} from "../lib/ledger/audited-baseline-pin";

const makeRow = (over: Partial<AuditedPinPickRow> = {}): AuditedPinPickRow => ({
  result: "WIN",
  isPublished: true,
  tier: "PREMIUM",
  pickGrade: "STRONG_PLAY",
  clvCloseLine: -3.5,
  clvClosePrice: -110,
  clvLockPrice: -110,
  entryOdds: -110,
  settledAt: "2026-12-03T18:00:00.000Z",
  ...over,
});

describe("durable audited baseline ledger pin", () => {
  it("preserves exact 38-13-1 (+22.85u) baseline when 0 post-cutoff rows exist alongside pre-cutoff and legacy VOID rows", () => {
    const legacyRows: AuditedPinPickRow[] = [
      makeRow({ result: "VOID", settledAt: "2026-11-14 02:35:37.137" }),
      makeRow({ result: "LOSS", settledAt: "2026-11-20 05:52:11.503" }),
      makeRow({ result: "WIN", settledAt: AUDITED_BASELINE_CUTOFF_ISO }),
      makeRow({ result: "WIN", settledAt: null }),
    ];

    const settledOnly = legacyRows.filter(
      (r) => r.result === "WIN" || r.result === "LOSS" || r.result === "PUSH",
    );
    const pinned = applyAuditedBaselinePin(settledOnly, legacyRows);

    expect(pinned.cutoffIso).toBe(AUDITED_BASELINE_CUTOFF_ISO);
    expect(pinned.postCutoffSettledCount).toBe(0);
    expect(pinned.wlp).toEqual({
      wins: 38,
      losses: 13,
      pushes: 1,
      settled: 52,
    });
    expect(pinned.units).toEqual({
      total: 22.85,
      coveredPicks: 75,
    });
    expect(pinned.gate).toEqual({
      clvBackedSettled: 53,
      target: 200,
      unlocked: false,
      winRate: null,
    });
  });

  it("advances W-L-P, units, and clvBackedSettled additively for verified post-cutoff settlements", () => {
    const preCutoffVoid = makeRow({
      result: "VOID",
      settledAt: "2026-11-14 02:35:37.137",
    });
    const postWin = makeRow({
      result: "WIN",
      clvLockPrice: 150,
      clvCloseLine: null,
      clvClosePrice: 120,
      settledAt: "2026-12-04 04:15:00.000",
    });
    const postLossNoClv = makeRow({
      result: "LOSS",
      clvLockPrice: -110,
      clvCloseLine: null,
      clvClosePrice: null,
      settledAt: "2026-12-04T05:00:00.000Z",
    });
    const postPassIgnored = makeRow({
      result: "WIN",
      pickGrade: "PASS",
      settledAt: "2026-12-04T06:00:00.000Z",
    });

    const allOfficial = [preCutoffVoid, postWin, postLossNoClv, postPassIgnored];
    const settledOfficial = [postWin, postLossNoClv, postPassIgnored];

    const pinned = applyAuditedBaselinePin(settledOfficial, allOfficial);

    expect(pinned.postCutoffSettledCount).toBe(2);
    expect(pinned.wlp).toEqual({
      wins: AUDITED_BASELINE_PIN.wins + 1,
      losses: AUDITED_BASELINE_PIN.losses + 1,
      pushes: AUDITED_BASELINE_PIN.pushes,
      settled: AUDITED_BASELINE_PIN.settled + 2,
    });
    // +1.50u for +150 WIN, -1.00u for LOSS => +0.50u net => 22.85 + 0.50 = 23.35
    expect(pinned.units).toEqual({
      total: 23.35,
      coveredPicks: AUDITED_BASELINE_PIN.coveredPicks + 2,
    });
    // Only postWin has CLV backing; postLossNoClv has null closing line & price.
    expect(pinned.gate).toEqual({
      clvBackedSettled: AUDITED_BASELINE_PIN.clvBackedSettled + 1,
      target: 200,
      unlocked: false,
      winRate: null,
    });
  });

  it("verify-ledger.ts wires applyAuditedBaselinePin and plain-English commitments scope", () => {
    const scriptPath = resolve(__dirname, "..", "..", "..", "scripts", "verify-ledger.ts");
    const source = readFileSync(scriptPath, "utf8");
    expect(source).toContain("applyAuditedBaselinePin");
    expect(source).not.toContain("contentHash is the Merkle leaf hash");
  });

  it("counts post-cutoff CLV backfills on pre-cutoff settlements exactly once without double-counting", () => {
    const preCutoffAlreadyGraded = makeRow({
      id: "pick-pre-graded",
      result: "WIN",
      settledAt: "2026-11-20T05:52:11.503Z",
      clvGradedAt: "2026-11-20T06:00:00.000Z",
      clvCloseLine: -3.5,
      clvClosePrice: -110,
    });
    const preCutoffBackfilledPostAudit = makeRow({
      id: "pick-pre-backfill",
      result: "WIN",
      settledAt: "2026-11-25T05:52:11.503Z",
      clvGradedAt: "2026-12-04T12:00:00.000Z",
      clvCloseLine: null,
      clvClosePrice: -108,
    });
    const preCutoffBackfillMissingClv = makeRow({
      id: "pick-pre-no-clv",
      result: "LOSS",
      settledAt: "2026-11-26T05:52:11.503Z",
      clvGradedAt: "2026-12-04T12:00:00.000Z",
      clvCloseLine: null,
      clvClosePrice: null,
    });
    const postCutoffBothTimestamps = makeRow({
      id: "pick-post-both",
      result: "WIN",
      settledAt: "2026-12-04T04:15:00.000Z",
      clvGradedAt: "2026-12-04T04:20:00.000Z",
      clvCloseLine: -2.5,
      clvClosePrice: -112,
    });
    const postCutoffDuplicate = makeRow({
      ...postCutoffBothTimestamps,
    });

    const allOfficial = [
      preCutoffAlreadyGraded,
      preCutoffBackfilledPostAudit,
      preCutoffBackfillMissingClv,
      postCutoffBothTimestamps,
      postCutoffDuplicate,
    ];
    const settledOfficial = [
      preCutoffAlreadyGraded,
      preCutoffBackfilledPostAudit,
      preCutoffBackfillMissingClv,
      postCutoffBothTimestamps,
    ];

    const pinned = applyAuditedBaselinePin(settledOfficial, allOfficial);

    // W-L-P and units only count the single post-cutoff settlement.
    expect(pinned.postCutoffSettledCount).toBe(1);
    expect(pinned.wlp).toEqual({
      wins: AUDITED_BASELINE_PIN.wins + 1,
      losses: AUDITED_BASELINE_PIN.losses,
      pushes: AUDITED_BASELINE_PIN.pushes,
      settled: AUDITED_BASELINE_PIN.settled + 1,
    });

    // Gate counts preCutoffBackfilledPostAudit (+1) + postCutoffBothTimestamps (+1) = +2 once each;
    // preCutoffAlreadyGraded (already in 53 pin), preCutoffBackfillMissingClv, and duplicate are excluded.
    expect(pinned.gate).toEqual({
      clvBackedSettled: AUDITED_BASELINE_PIN.clvBackedSettled + 2,
      target: 200,
      unlocked: false,
      winRate: null,
    });
  });
});
