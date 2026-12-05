import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  DFS_QB_WR1_CORRELATION_LAW,
  GPP_Q5_STACK_UPLIFT,
  STACK_COPULA_RESIDUAL_8X8,
  STACK_COPULA_SLOTS,
  WAVE3_COPULA_OOS_BENCHMARK,
  assertSlateCorrelationAcceptanceBands,
  conditionalLateSwapClamped,
  dilutedGppPayout,
  expectedDuplicateCount,
  getContestStackCopulaMatrix,
  normalizePayoutTableToRake,
  reconcileTotalToResidualCorr,
  sampleExposureBandedField,
  scaleStackMomentsByEnvironment,
  type ExposureFieldPlayer,
} from "../stack-copula.js";

const REPO_ROOT = resolve(__dirname, "../../../../..");

describe("WS5 — 8x8 Empirical Residual Copula, Duplication Dilution & Late-Swap", () => {
  it("matches expC_copula_8x8_residuals.json, keeps verified core, and applies 1.13x uplift ONLY to GPP", () => {
    const artifact = JSON.parse(
      readFileSync(resolve(REPO_ROOT, "data/engine/expC_copula_8x8_residuals.json"), "utf8"),
    ) as {
      slots: string[];
      spd_8x8: number[][];
      min_eigenvalue_after_spd: number;
    };

    expect(artifact.slots).toEqual([...STACK_COPULA_SLOTS]);
    expect(artifact.min_eigenvalue_after_spd).toBeGreaterThan(0);
    for (let i = 0; i < 8; i++) {
      for (let j = 0; j < 8; j++) {
        expect(STACK_COPULA_RESIDUAL_8X8[i]![j]!).toBeCloseTo(artifact.spd_8x8[i]![j]!, 4);
      }
    }

    // Verified core 6 pairs preserved exactly
    expect(STACK_COPULA_RESIDUAL_8X8[0]![1]).toBe(0.274);
    expect(STACK_COPULA_RESIDUAL_8X8[0]![2]).toBe(0.236);
    expect(STACK_COPULA_RESIDUAL_8X8[0]![3]).toBe(0.178);
    expect(STACK_COPULA_RESIDUAL_8X8[0]![4]).toBe(0.054);
    expect(STACK_COPULA_RESIDUAL_8X8[0]![5]).toBe(0.068);
    expect(STACK_COPULA_RESIDUAL_8X8[1]![2]).toBe(0.02);

    const cash = getContestStackCopulaMatrix("cash");
    const gpp = getContestStackCopulaMatrix("gpp");
    expect(cash.upliftFactor).toBe(1.0);
    expect(gpp.upliftFactor).toBe(GPP_Q5_STACK_UPLIFT);
    expect(cash.minEigenvalue).toBeGreaterThan(0);
    expect(gpp.minEigenvalue).toBeGreaterThan(0);
    // Cash leaves QB-WR1 un-inflated (near 0.274), GPP uplifts by 1.13x
    expect(cash.matrix[0]![1]!).toBeCloseTo(0.274, 3);
    expect(gpp.matrix[0]![1]!).toBeGreaterThan(cash.matrix[0]![1]!);
  });

  it("verifies variance-components identity r_tot = sqrt(R1^2 R2^2) r_mu + sqrt((1-R1^2)(1-R2^2)) r_eps", () => {
    const rTot = reconcileTotalToResidualCorr({
      rMu: 0.42,
      rEps: 0.274,
      r2A: 0.25,
      r2B: 0.36,
    });
    const expected = Math.sqrt(0.25 * 0.36) * 0.42 + Math.sqrt(0.75 * 0.64) * 0.274;
    expect(rTot).toBeCloseTo(expected, 12);
  });

  it("conserves exact -rake entry-weighted ROI under duplicate-diluted GPP payouts", () => {
    const nEntries = 100;
    const fee = 20;
    const rake = 0.15;
    const rawTable = Array.from({ length: nEntries }, (_, i) => (i < 20 ? 100 / (i + 1) : 0));
    const normTable = normalizePayoutTableToRake(rawTable, nEntries, fee, rake);

    expect(expectedDuplicateCount(1000, 0.004)).toBe(4);
    expect(expectedDuplicateCount(1000, 0.0001)).toBe(1);

    // Partition ranks 1..100 into rank bands with varying duplication m_b (exact sum of m_b === 100)
    const bands = [
      { rank: 1, m: 3 },
      { rank: 4, m: 5 },
      { rank: 9, m: 12 },
      { rank: 21, m: 80 },
    ];
    let totalReturned = 0;
    for (const b of bands) {
      const perEntryPayout = dilutedGppPayout(b.rank, b.m, normTable);
      totalReturned += b.m * perEntryPayout;
    }
    const fieldRoi = (totalReturned - nEntries * fee) / (nEntries * fee);
    expect(fieldRoi).toBeCloseTo(-rake, 9);
  });

  it("samples exposure-banded field filling scarce DST/TE first and clamps locked late-swap slots to 0 variance", () => {
    const players: ExposureFieldPlayer[] = [
      { id: "DST1", pos: "DST", projectedOwnership: 0.25 },
      { id: "DST2", pos: "DST", projectedOwnership: 0.25 },
      { id: "DST3", pos: "DST", projectedOwnership: 0.5 },
      { id: "TE1", pos: "TE", projectedOwnership: 0.4 },
      { id: "TE2", pos: "TE", projectedOwnership: 0.6 },
      { id: "QB1", pos: "QB", projectedOwnership: 0.5 },
      { id: "QB2", pos: "QB", projectedOwnership: 0.5 },
      { id: "RB1", pos: "RB", projectedOwnership: 0.4 },
      { id: "RB2", pos: "RB", projectedOwnership: 0.35 },
      { id: "RB3", pos: "RB", projectedOwnership: 0.25 },
      { id: "WR1", pos: "WR", projectedOwnership: 0.35 },
      { id: "WR2", pos: "WR", projectedOwnership: 0.25 },
      { id: "WR3", pos: "WR", projectedOwnership: 0.25 },
      { id: "WR4", pos: "WR", projectedOwnership: 0.15 },
    ];
    const res = sampleExposureBandedField(players, 200, { seed: 42 });
    expect(res.fillOrder.slice(0, 2)).toEqual(["DST", "TE"]);
    expect(res.lineups).toHaveLength(200);
    for (const lu of res.lineups) {
      expect(lu).toHaveLength(9);
      expect(new Set(lu).size).toBe(9);
    }

    // Reject infeasible exposure bounds cleanly instead of silent truncation
    expect(() =>
      sampleExposureBandedField(
        [
          { id: "QB_A", pos: "QB", projectedOwnership: 0.004 },
          { id: "QB_B", pos: "QB", projectedOwnership: 0.004 },
        ],
        100,
        { slotCounts: { QB: 1, RB: 0, WR: 0, TE: 0, DST: 0, FLEX: 0 } },
      ),
    ).toThrow(/infeasible/i);

    // Enforces Wave 3 Gaussian OOS dominance, mandatory 1.13x GPP uplift & flat correlation law
    expect(WAVE3_COPULA_OOS_BENCHMARK.primaryCopula).toBe("gaussian");
    expect(WAVE3_COPULA_OOS_BENCHMARK.gaussianJointLogScore).toBeGreaterThan(
      WAVE3_COPULA_OOS_BENCHMARK.vineJointLogScore,
    );
    expect(WAVE3_COPULA_OOS_BENCHMARK.vineJointLogScore).toBeGreaterThan(
      WAVE3_COPULA_OOS_BENCHMARK.studentTJointLogScore,
    );
    expect(() => getContestStackCopulaMatrix("gpp", { copulaFamily: "student_t" })).toThrow();
    expect(() => getContestStackCopulaMatrix("gpp", { copulaFamily: "vine" })).toThrow();
    expect(() => getContestStackCopulaMatrix("gpp", { allowUnupliftedGpp: true })).toThrow();

    expect(DFS_QB_WR1_CORRELATION_LAW.pooledTotalCorr2018To2024).toBeCloseTo(0.513, 3);
    expect(DFS_QB_WR1_CORRELATION_LAW.shootoutOnlyStackFilterAllowed).toBe(false);
    const scaled = scaleStackMomentsByEnvironment({
      baseMeans: [22, 16],
      baseStdDevs: [7, 6],
      environmentMultiplier: 1.15,
      corrMatrix: [
        [1, 0.513],
        [0.513, 1],
      ],
    });
    expect(scaled.means[0]).toBeCloseTo(25.3, 6);
    expect(scaled.corrMatrix).toEqual([
      [1, 0.513],
      [0.513, 1],
    ]);
    expect(() =>
      scaleStackMomentsByEnvironment({
        baseMeans: [22, 16],
        baseStdDevs: [7, 6],
        environmentMultiplier: 1.15,
        corrMatrix: [
          [1, 0.513],
          [0.513, 1],
        ],
        shootoutOnlyFilter: true,
      }),
    ).toThrow(/shootout-only/i);
    expect(() =>
      assertSlateCorrelationAcceptanceBands({
        qbWr1Corr: 0.513,
        contestType: "gpp",
        appliedTailUplift: 1.0,
      }),
    ).toThrow(/uplift/i);

    // Conditional late-swap clamping locked slot 0 (completed 1PM game) to realized 24.5 with 0 variance
    const cond = conditionalLateSwapClamped(
      [18.0, 14.0, 12.0],
      [
        [36.0, 9.0, -3.0],
        [9.0, 25.0, 2.0],
        [-3.0, 2.0, 20.0],
      ],
      [0],
      [24.5],
    );
    expect(cond.mean[0]).toBe(24.5);
    expect(cond.covariance[0]).toEqual([0, 0, 0]);
    expect(cond.covariance[1]![0]).toBe(0);
    // Free correlated partner shifts up (cov[1][0]/var[0] * (24.5 - 18.0) = 0.25 * 6.5 = +1.625)
    expect(cond.mean[1]).toBeCloseTo(15.625, 9);
    // Free variance shrinks cleanly: 25 - 81/36 = 22.75
    expect(cond.covariance[1]![1]).toBeCloseTo(22.75, 9);
  });
});
