import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import RecordPage from "@/app/record/page";
import CalibrationProofRoomPage from "@/app/calibration/page";
import { ConfidenceTierBreakdownCard } from "@/components/record/confidence-tier-breakdown-card";
import {
  loadConfidenceTierLockSummary,
  sanitizeTierAuditCopy,
} from "@/lib/ledger/confidence-tier-lock-view";
import {
  verifiedLedger,
  type VerifiedLedger,
} from "@/lib/ledger/verified-ledger-view";
import {
  confidenceTierBreakdown,
  summarizeConfidenceTierCalibrationArtifact,
  type ConfidenceTierPickInput,
} from "@/lib/ledger/verify-math";

const WEB_ROOT = resolve(__dirname, "..");

function makePick(over: Partial<ConfidenceTierPickInput> = {}): ConfidenceTierPickInput {
  return {
    result: "WIN",
    isPublished: true,
    tier: "PREMIUM",
    pickGrade: "STRONG_PLAY",
    clvCloseLine: -2.5,
    clvClosePrice: null,
    confidence: 75,
    clvLockPrice: -110,
    ...over,
  };
}

describe("confidenceTierBreakdown math and 200-bet + min-sample gating", () => {
  it("computes counts, W-L-P, units, pricedPicks, and keeps observedWinRate null when gate is locked", () => {
    const rows: ConfidenceTierPickInput[] = [
      ...Array.from({ length: 12 }, () => makePick({ confidence: 74, result: "WIN", clvLockPrice: -110 })),
      ...Array.from({ length: 6 }, () => makePick({ confidence: 78, result: "LOSS", clvLockPrice: -110 })),
      makePick({ confidence: 72, result: "PUSH", clvLockPrice: -110 }),
      makePick({ confidence: 84, result: "WIN", clvLockPrice: 150 }),
      makePick({ confidence: 92, result: "WIN", clvLockPrice: null }), // unpriced WIN
      // Excluded rows (must never count)
      makePick({ confidence: 85, pickGrade: "PASS" }),
      makePick({ confidence: 85, tier: "FREE" }),
      makePick({ confidence: 85, isPublished: false }),
      makePick({ confidence: 85, result: "PENDING" }),
      makePick({ confidence: 85, result: "VOID" }),
    ];

    const locked = confidenceTierBreakdown(rows, false);
    expect(locked.map((b) => b.label)).toEqual(["50-59", "60-69", "70-79", "80-89", "90-100"]);

    const b70 = locked.find((b) => b.label === "70-79")!;
    expect(b70.count).toBe(19);
    expect(b70.wins).toBe(12);
    expect(b70.losses).toBe(6);
    expect(b70.pushes).toBe(1);
    expect(b70.decided).toBe(18);
    expect(b70.pricedPicks).toBe(19);
    expect(b70.units).toBeCloseTo(12 * (100 / 110) - 6, 2);
    expect(b70.observedWinRate).toBeNull();

    const b80 = locked.find((b) => b.label === "80-89")!;
    expect(b80.count).toBe(1);
    expect(b80.units).toBe(1.5);
    expect(b80.pricedPicks).toBe(1);
    expect(b80.observedWinRate).toBeNull();

    const b90 = locked.find((b) => b.label === "90-100")!;
    expect(b90.count).toBe(1);
    expect(b90.pricedPicks).toBe(0);
    expect(b90.units).toBe(0);
    expect(b90.observedWinRate).toBeNull();
  });

  it("releases observedWinRate only when gateUnlocked === true AND decided >= 15", () => {
    const rows: ConfidenceTierPickInput[] = [
      // 70-79: 15 decided (10W / 5L) + 2 pushes -> unlocks
      ...Array.from({ length: 10 }, () => makePick({ confidence: 75, result: "WIN" })),
      ...Array.from({ length: 5 }, () => makePick({ confidence: 75, result: "LOSS" })),
      ...Array.from({ length: 2 }, () => makePick({ confidence: 75, result: "PUSH" })),
      // 80-89: 14 decided + 5 pushes -> population 19, decided 14 < 15 -> still null
      ...Array.from({ length: 14 }, () => makePick({ confidence: 85, result: "WIN" })),
      ...Array.from({ length: 5 }, () => makePick({ confidence: 85, result: "PUSH" })),
    ];

    const unlocked = confidenceTierBreakdown(rows, true);
    const b70 = unlocked.find((b) => b.label === "70-79")!;
    const b80 = unlocked.find((b) => b.label === "80-89")!;

    expect(b70.decided).toBe(15);
    expect(b70.observedWinRate).toBeCloseTo(10 / 15, 4);
    expect(b80.count).toBe(19);
    expect(b80.decided).toBe(14);
    expect(b80.observedWinRate).toBeNull();
  });
});

describe("confidence-tier-lock-view loader, JSDoc header, and jargon scrubbing", () => {
  it("starts apps/web/lib/ledger/*.ts files with /** JSDoc on line 1 before imports", () => {
    for (const rel of [
      "lib/ledger/verify-math.ts",
      "lib/ledger/confidence-tier-lock-view.ts",
    ]) {
      const src = readFileSync(resolve(WEB_ROOT, rel), "utf8");
      const firstLine = src.split(/\r?\n/)[0] ?? "";
      expect(firstLine.startsWith("/**"), `${rel} must begin with /** JSDoc on line 1`).toBe(true);
    }
  });

  it("loads committed artifact cleanly and gracefully falls back when missing in stripped test envs", () => {
    const real = loadConfidenceTierLockSummary();
    expect(real.available).toBe(true);
    expect(real.totalAuditedPlays).toBe(2662);
    expect(real.highTierCappedBelow80).toBe(true);
    expect(real.markets.map((m) => m.key)).toEqual([
      "SPREAD",
      "TOTAL",
      "MONEYLINE",
      "PLAYER_PROP",
    ]);

    const missing = loadConfidenceTierLockSummary("/nonexistent-stripped-env-dir");
    expect(missing.available).toBe(false);
    expect(missing.highTierCappedBelow80).toBe(true);
    expect(missing.markets).toHaveLength(4);
  });

  it("scrubs internal modeling jargon and banned copy terms", () => {
    const dirty =
      "Brier ECE PAVA isotonic Wilson Poisson-binomial Sniper 5 JEV Sinkhorn Cholesky HMNN DropConnect Romano CQR 10,000 worlds lock";
    const scrubbed = sanitizeTierAuditCopy(dirty);
    for (const term of [
      "Brier",
      "ECE",
      "PAVA",
      "isotonic",
      "Wilson",
      "Poisson-binomial",
      "Sniper 5",
      "JEV",
      "Sinkhorn",
      "Cholesky",
      "HMNN",
      "DropConnect",
      "Romano CQR",
      "10,000 worlds",
    ]) {
      expect(scrubbed).not.toContain(term);
    }
    expect(scrubbed).not.toMatch(/\block\b/i);
  });

  it("keeps pooled high-tier rows capped unless every active market certifies 80+", () => {
    const partialCert = summarizeConfidenceTierCalibrationArtifact({
      schema: "gse.confidence_tier_calibration_lock.v1",
      config: { min_bucket_n: 30 },
      population: { decided: 120 },
      markets: {
        MONEYLINE: { settled: 60, max_certified_tier_int: 85, certified_80_plus_any: true },
        SPREAD: { settled: 60, max_certified_tier_int: 79, certified_80_plus_any: false },
        TOTAL: { settled: 0, max_certified_tier_int: 79, certified_80_plus_any: false },
        PLAYER_PROP: { settled: 0, max_certified_tier_int: 79, certified_80_plus_any: false },
      },
    });
    expect(partialCert.highTierCappedBelow80).toBe(true);

    const unlockedLedger: VerifiedLedger = {
      ...verifiedLedger,
      official: {
        ...verifiedLedger.official,
        gate: { clvBackedSettled: 210, target: 200, unlocked: true, winRate: 0.6 },
      },
    };
    const tierRecords = confidenceTierBreakdown(
      Array.from({ length: 20 }, () => makePick({ confidence: 84, result: "WIN" })),
      true,
    );
    const html = renderToStaticMarkup(
      createElement(ConfidenceTierBreakdownCard, {
        ledger: unlockedLedger,
        tierRecords,
        auditSummary: partialCert,
      }),
    );
    expect(html).toContain("High tiers earned by market sample");
  });
});

describe("<ConfidenceTierBreakdownCard /> plain-English rendering and page mounts", () => {
  it("renders all tiers, plain-English summary, collapsed audit details, and zero win-rate % while locked", () => {
    const html = renderToStaticMarkup(
      createElement(ConfidenceTierBreakdownCard, { ledger: verifiedLedger }),
    );

    expect(html).toContain('data-testid="confidence-tier-breakdown-card"');
    expect(html).toContain("Why Confidence Scores Match Real Outcomes");
    expect(html).toContain("Spreads, Totals, and Moneylines are tracked in separate buckets");
    expect(html).toContain("How Tiers Are Checked");
    expect(html).toContain("View Market Breakdown");
    expect(html).toContain("Tracked by market");
    expect(html).toContain("Tracking toward 200-play milestone");
    expect(html).not.toContain("Calibration progress");
    expect(html).not.toContain("Status: LOCKED");
    expect(html).not.toContain("Calibration Proof Room");
    expect(html).not.toContain("Market cap active");
    expect(html).not.toContain("<details open");
    expect(html).not.toMatch(/\d+(?:\.\d+)?%\s*(?:win|hit)/i);

    for (const band of ["50-59/100", "60-69/100", "70-79/100", "80-89/100", "90-100/100"]) {
      expect(html).toContain(band);
    }
    for (const marketLabel of ["Spreads", "Totals", "Moneylines", "Player Props"]) {
      expect(html).toContain(marketLabel);
    }
    for (const banned of [
      "Brier",
      "ECE",
      "PAVA",
      "isotonic",
      "Wilson",
      "Poisson-binomial",
      "Sniper 5",
      "JEV",
      "Sinkhorn",
      "Cholesky",
      "HMNN",
      "DropConnect",
      "Romano CQR",
    ]) {
      expect(html).not.toContain(banned);
    }
  });

  it("renders unlocked tier win rate only when gateUnlocked === true and tier decided >= 15", () => {
    const unlockedLedger: VerifiedLedger = {
      ...verifiedLedger,
      official: {
        ...verifiedLedger.official,
        gate: {
          clvBackedSettled: 205,
          target: 200,
          unlocked: true,
          winRate: 0.6,
        },
      },
    };
    const rows: ConfidenceTierPickInput[] = [
      ...Array.from({ length: 12 }, () => makePick({ confidence: 74, result: "WIN" })),
      ...Array.from({ length: 8 }, () => makePick({ confidence: 74, result: "LOSS" })),
      ...Array.from({ length: 4 }, () => makePick({ confidence: 64, result: "WIN" })),
    ];
    const tierRecords = confidenceTierBreakdown(rows, true);
    const html = renderToStaticMarkup(
      createElement(ConfidenceTierBreakdownCard, {
        ledger: unlockedLedger,
        tierRecords,
      }),
    );
    expect(html).toContain("60.0% hit rate");
    expect(html).toContain("Sample under 15 plays");
    expect(html).toContain("12-8-0");
  });

  it("keeps <ConfidenceTierBreakdownCard /> off public /record and /calibration until owner review", () => {
    const recordHtml = renderToStaticMarkup(createElement(RecordPage));
    const calHtml = renderToStaticMarkup(createElement(CalibrationProofRoomPage));

    expect(recordHtml).not.toContain('data-testid="confidence-tier-breakdown-card"');
    expect(recordHtml).not.toContain("Why Confidence Scores Match Real Outcomes");
    expect(recordHtml).not.toContain("Calibration progress");
    expect(recordHtml).not.toContain("Status: LOCKED");
    expect(recordHtml).not.toContain("Market cap active");
    expect(calHtml).not.toContain('data-testid="confidence-tier-breakdown-card"');
    expect(calHtml).not.toContain("Why Confidence Scores Match Real Outcomes");
    expect(calHtml).toContain("Confidence &amp; Grading");
    expect(calHtml).not.toContain("Calibration progress");
    expect(calHtml).not.toContain("Status: LOCKED");
    expect(calHtml).not.toContain("Calibration Proof Room");
    expect(calHtml).not.toContain("Market cap active");
  });
});
