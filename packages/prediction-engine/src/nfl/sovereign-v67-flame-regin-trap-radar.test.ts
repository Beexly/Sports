import { describe, expect, it } from "vitest";
import {
  bk587FlameIncrementalCholeskyRidgeUpdater,
  bk588FlaGatedDeltaRuleRegimeMemory,
  bk588WsdSeasonalSchedule,
  bk589YaraAstBookmakerTrapRadar,
  bk590ReginTreenavAntiskipAndRoundsToDone,
  bk591CryptographicStageProvenanceDriftChain,
  bk592ProRetentionLtvAndNondilutiveGrantScorer,
  evaluateSovereignV67Bundle,
  sha256AsciiHex,
} from "./sovereign-v67-flame-regin-trap-radar.js";

describe("Sovereign V67 FLAME Cholesky, FLA Gated Delta-Rule, YARA Trap Radar & Regin TreeNav", () => {
  it("verifies pure client-safe FIPS SHA-256 test vector and BK-591 stage provenance root", () => {
    expect(sha256AsciiHex("abc")).toBe(
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    );
    const chain = bk591CryptographicStageProvenanceDriftChain({
      stage0_roster: "espn_w12_live_2026_11_26",
      stage1_context: "pbp_w1_w11_parquet",
      stage2_priors: "coach_14stream_antisym_v67",
      stage3_sim: "jev_score_conditioned_sinkhorn",
      stage4_calibration: "v66_props_4block_fwl_cvap_beta",
      stage5_card: "sniper5_yara_trap_radar_v67",
    });
    expect(chain.status).toBe("CLEAN_LOCKSTEP");
    expect(chain.chainRootSha256).toBe(
      "fbcbc42f9f9ad2a8d63b2723588270a07dffcef8e6063fee229601a5bae86b58",
    );

    const drifted = bk591CryptographicStageProvenanceDriftChain(
      {
        stage0_roster: "espn_w11_stale",
        stage1_context: "pbp_w1_w11_parquet",
        stage2_priors: "coach_14stream_antisym_v67",
        stage3_sim: "jev_score_conditioned_sinkhorn",
        stage4_calibration: "v66_props_4block_fwl_cvap_beta",
        stage5_card: "sniper5_yara_trap_radar_v67",
      },
      chain.chainRootSha256,
    );
    expect(drifted.status).toBe("STALE_UPSTREAM_DRIFT");
    expect(drifted.driftDetected).toBe(true);
  });

  it("verifies BK-587 FLAME incremental Cholesky update and LOWO hyperbolic downdate", () => {
    const xBase = [
      [1.0, 0.2],
      [0.5, -0.4],
      [-0.8, 0.9],
      [0.3, 0.7],
    ];
    const yBase = [0.6, 0.1, -0.2, 0.4];
    const xNew = [
      [0.9, -0.1],
      [-0.3, 0.5],
    ];
    const yNew = [0.45, 0.05];
    const res = bk587FlameIncrementalCholeskyRidgeUpdater({
      xBase,
      yBase,
      xNewWeek: xNew,
      yNewWeek: yNew,
      ridgeDiag: [1.0, 1.5],
      xDowndateFold: xNew,
      yDowndateFold: yNew,
    });
    // Adding xNew then downdating xNew must recover exact base ridge solution
    const baseOnly = bk587FlameIncrementalCholeskyRidgeUpdater({
      xBase,
      yBase,
      xNewWeek: [],
      yNewWeek: [],
      ridgeDiag: [1.0, 1.5],
    });
    expect(Math.abs(res.lowoDowndateBeta![0]! - baseOnly.betaIncremental[0]!)).toBeLessThan(1e-11);
    expect(Math.abs(res.lowoDowndateBeta![1]! - baseOnly.betaIncremental[1]!)).toBeLessThan(1e-11);
  });

  it("verifies BK-588 FLA Gated Delta-Rule crushes post-shock MSE vs scalar EWMA while keeping orthogonal axis clean", () => {
    expect(bk588WsdSeasonalSchedule(1)).toBeLessThan(bk588WsdSeasonalSchedule(4));
    expect(bk588WsdSeasonalSchedule(8)).toBeCloseTo(0.28, 8);
    expect(bk588WsdSeasonalSchedule(18)).toBeLessThan(0.28);

    const keys = [
      [1, 0],
      [0, 1],
      [1, 0],
      [1, 0],
      [1, 0],
    ];
    const values = [
      [1.0, 0.7],
      [0.7, 0.7],
      [-0.9, 0.7],
      [-0.9, 0.7],
      [-0.9, 0.7],
    ];
    const out = bk588FlaGatedDeltaRuleRegimeMemory({
      keys,
      values,
      queries: keys,
      shockFlags: [false, false, true, false, false],
    });
    const postShockDeltaErr = Math.abs(out.pregamePredictionsGatedDelta[3]![0]! - -0.9);
    const postShockEwmaErr = Math.abs(out.pregamePredictionsScalarEwma[3]![0]! - -0.9);
    expect(postShockDeltaErr).toBeLessThan(postShockEwmaErr * 0.25);
  });

  it("verifies BK-589 YARA-AST Trap Radar vetoes decoy OVER & -300 heavy juice with jargon-free customer badges", () => {
    const decoy = bk589YaraAstBookmakerTrapRadar({
      side: "OVER",
      americanOdds: -115,
      isQuestionable: true,
      limitedOrDnpPractice: true,
      lineShadedBelowL4Pct: 0.12,
    });
    expect(decoy.action).toBe("PASS_TRAP_VETO");
    expect(decoy.customerBadges).toContain("Snap-Cap Decoy Risk");

    const heavyJuice = bk589YaraAstBookmakerTrapRadar({
      side: "OVER",
      americanOdds: -300,
    });
    expect(heavyJuice.action).toBe("PASS_TRAP_VETO");
    expect(heavyJuice.customerBadges).toContain("Heavy-Juice Tax Warning");
  });

  it("verifies BK-590 Regin TreeNav Anti-Skip Gate, BK-592 LTV lift & Stream 15S swap antisymmetry", () => {
    const rPass = bk590ReginTreenavAntiskipAndRoundsToDone({
      sessionId: "sess-1",
      subsystem: "stage5_sniper_gate",
      leaf: "hard_conjunction_and_juice",
      traceReadSpans: ["tree:stage5_sniper_gate/hard_conjunction_and_juice"],
    });
    expect(rPass.antiSkipGateVerdict).toBe("PASS");
    expect(rPass.roundsToDone).toBe(1);

    const rFail = bk590ReginTreenavAntiskipAndRoundsToDone({
      sessionId: "sess-1",
      subsystem: "stage5_sniper_gate",
      leaf: "hard_conjunction_and_juice",
      traceReadSpans: [],
    });
    expect(rFail.antiSkipGateVerdict).toBe("FAIL");

    const ltv = bk592ProRetentionLtvAndNondilutiveGrantScorer();
    expect(ltv.trapRadarSubscriberLtvUsd).toBeGreaterThan(ltv.baseSubscriberLtvUsd);
    expect(ltv.ltvLiftPct).toBeGreaterThan(25);

    const a = evaluateSovereignV67Bundle({
      homePassProtShock: true,
      awayPassProtShock: false,
      homeRecentPassProtEpa: -0.18,
      awayRecentPassProtEpa: 0.09,
    });
    const b = evaluateSovereignV67Bundle({
      homePassProtShock: false,
      awayPassProtShock: true,
      homeRecentPassProtEpa: 0.09,
      awayRecentPassProtEpa: -0.18,
    });
    expect(Math.abs(a.homeMinusAwayRegimeDelta + b.homeMinusAwayRegimeDelta)).toBeLessThan(1e-12);
  });
});
