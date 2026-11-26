import { describe, expect, it } from "vitest";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import {
  CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE,
  SOVEREIGN_V57_CLEAN_ROOM_POLICY,
  computeKinematicEllipsoidPassingSaddle,
  compute6RungStadiumPhysicsAdjustment,
  computeGervEndgameResourceValue,
  computeOlccContagionCascade,
  computeDsohDefensiveOxygenDebtHazard,
  computeSmcrInjuryDecoyAdjustment,
  computeBccrAndEfronLfdrSniperController,
  SOVEREIGN_V57_SIGNAL_ADAPTERS,
} from "../sovereign-v57-universal-solutions.js";
import { isObservation, isFailClosed } from "../engine/universal-adapter.js";
import { MODEL_VERSION } from "../constants.js";

const REPO_ROOT = resolve(__dirname, "../../../..");
const PYTHON_BIN = process.env.PYTHON_BIN || (process.platform === "win32" ? "python" : "python3");

describe("Sovereign V57 Universal Clean-Room Solutions & Real Signal Adapters", () => {
  it("enforces verbatim OpenAlex, arXiv, and CC-BY-NC-4.0 / copyleft clean-room notices", () => {
    expect(CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE).toContain("https://help.openalex.org/");
    expect(CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE).toContain("https://info.arxiv.org/help/api/index.html");
    expect(CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE).toContain("thank you to arXiv for open-access interoperability");
    expect(CANONICAL_TERMS_AND_CLEAN_ROOM_NOTICE).toContain("commercial_runtime_allowed: false");
    expect(SOVEREIGN_V57_CLEAN_ROOM_POLICY.kaggleBdbCcByNcCommercialRuntimeAllowed).toBe(false);
    expect(SOVEREIGN_V57_CLEAN_ROOM_POLICY.copyleftOrUnlicensedCommercialRuntimeAllowed).toBe(false);
    expect(SOVEREIGN_V57_CLEAN_ROOM_POLICY.gseProprietaryCleanRoomAdjustedMathAllowed).toBe(true);
    expect(MODEL_VERSION).toBe("v5.3.1");
  });

  it("matches Python V57 kernels within < 1e-9 across Kinematic Ellipsoid, 6-Rung Stadium, GERV, OLCC, and DSOH", () => {
    const pyJson = execFileSync(
      PYTHON_BIN,
      [
        "-c",
        [
          "import json, numpy as np",
          "from intelligence.kernels.sovereign_solutions_mrsc_ioshmm_smcr_kintda_cdim_v57 import (",
          "  compute_kinematic_ellipsoid_passing_saddle,",
          "  compute_6rung_stadium_physics_adjustment,",
          "  compute_gerv_endgame_resource_value,",
          "  compute_olcc_contagion_cascade,",
          "  compute_dsoh_defensive_oxygen_debt_hazard,",
          ")",
          "kin = compute_kinematic_ellipsoid_passing_saddle([25.0, 26.6], [8.2, 1.1], [5.0, 26.6], np.array([[27.5, 25.0], [23.0, 28.5]]), np.array([[5.5, 1.2], [-6.0, -1.5]]), 0.85)",
          "stad = compute_6rung_stadium_physics_adjustment('DEN', 'outdoors', 'grass', 42.0, 16.0, 16.25)",
          "gerv = compute_gerv_endgame_resource_value(2, 7.0, 38.0, 145.0, 2)",
          "olcc = compute_olcc_contagion_cascade(['LT', 'LG', 'RT'], 1.2)",
          "dsoh = compute_dsoh_defensive_oxygen_debt_hazard(27.0, 1609.0, 82.0)",
          "print(json.dumps({'kin': kin, 'stad': stad, 'gerv': gerv, 'olcc': olcc, 'dsoh': dsoh}))",
        ].join("\n"),
      ],
      { cwd: REPO_ROOT, env: { ...process.env, PYTHONPATH: REPO_ROOT }, encoding: "utf-8" },
    );
    const py = JSON.parse(pyJson.trim());

    const tsKin = computeKinematicEllipsoidPassingSaddle({
      receiverXy: [25.0, 26.6],
      receiverVel: [8.2, 1.1],
      defendersXy: [[27.5, 25.0], [23.0, 28.5]],
      defendersVel: [[5.5, 1.2], [-6.0, -1.5]],
      ballFlightSec: 0.85,
    });
    expect(Math.abs(tsKin.kinematicBracketSaddleRadius - py.kin.kinematic_bracket_saddle_radius)).toBeLessThan(1e-9);
    expect(Math.abs(tsKin.adjustedCompletionProb - py.kin.adjusted_completion_prob)).toBeLessThan(1e-9);

    const tsStad = compute6RungStadiumPhysicsAdjustment({
      homeTeam: "DEN",
      roof: "outdoors",
      surface: "grass",
      tempF: 42.0,
      windMph: 16.0,
      kickoffHourEt: 16.25,
    });
    expect(Math.abs(tsStad.airDensityKgM3 - py.stad.air_density_kg_m3)).toBeLessThan(1e-9);
    expect(Math.abs(tsStad.netTotalPointsAdjustment - py.stad.net_total_points_adjustment)).toBeLessThan(1e-9);

    const tsGerv = computeGervEndgameResourceValue(2, 7.0, 38.0, 145.0, 2);
    expect(Math.abs(tsGerv - py.gerv)).toBeLessThan(1e-9);

    const tsOlcc = computeOlccContagionCascade(["LT", "LG", "RT"], 1.2);
    expect(Math.abs(tsOlcc.totalPressureRateDelta - py.olcc.total_pressure_rate_delta)).toBeLessThan(1e-9);
    expect(Math.abs(tsOlcc.expectedMarginPenaltyPts - py.olcc.expected_margin_penalty_pts)).toBeLessThan(1e-9);

    const tsDsoh = computeDsohDefensiveOxygenDebtHazard(27.0, 1609.0, 82.0);
    expect(Math.abs(tsDsoh.oxygenDebtHazard - py.dsoh.oxygen_debt_hazard)).toBeLessThan(1e-9);
    expect(Math.abs(tsDsoh.expectedEpaPerPlayBoost - py.dsoh.expected_epa_per_play_boost)).toBeLessThan(1e-9);
  });

  it("computes SMCR injury decoy haircut and BCCR + Efron Local-FDR selection discipline", () => {
    const decoy = computeSmcrInjuryDecoyAdjustment({
      baselineSnapShare: 0.85,
      status: "Questionable",
      isSoftTissueOrHighAnkle: true,
    });
    expect(decoy.smcrAdjustedExpectedSnapShare).toBeLessThan(decoy.naiveBinaryExpectedSnapShare);
    expect(decoy.propOverProbabilityHaircut).toBeLessThan(-0.05);

    const probs = [
      [0.51, 0.50, 0.52, 0.49, 0.51, 0.50],
      [0.50, 0.49, 0.50, 0.51, 0.49, 0.50],
      [0.60, 0.61, 0.59, 0.60, 0.61, 0.60], // strong consensus +8% edge inside [3.5%, 12%]
      [0.48, 0.47, 0.49, 0.48, 0.49, 0.48],
      [0.52, 0.51, 0.51, 0.52, 0.50, 0.51],
    ];
    const mkt = [0.51, 0.50, 0.52, 0.50, 0.51];
    const bccr = computeBccrAndEfronLfdrSniperController(probs, mkt, 0.10);
    expect(bccr.bordaScores[2]).toBe(1.0);
    expect(bccr.copelandScores[2]).toBe(1.0);
    expect(bccr.selectedIndices).toContain(2);
    expect(bccr.selectedIndices).not.toContain(0);
  });

  it("wires all 7 SOVEREIGN_V57_SIGNAL_ADAPTERS directly to real underlying modules with fail-closed safety", () => {
    const epaObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.realOpponentAdjustedEpa(
      [
        {
          team: "DET",
          opponent: "CHI",
          offDropbackPlays: 35,
          offDropbackEpaPerPlay: 0.24,
          offRushPlays: 28,
          offRushEpaPerPlay: 0.08,
          defDropbackPlays: 36,
          defDropbackEpaPerPlayAllowed: -0.12,
          defRushPlays: 22,
          defRushEpaPerPlayAllowed: -0.06,
        },
        {
          team: "CHI",
          opponent: "DET",
          offDropbackPlays: 36,
          offDropbackEpaPerPlay: -0.12,
          offRushPlays: 22,
          offRushEpaPerPlay: -0.06,
          defDropbackPlays: 35,
          defDropbackEpaPerPlayAllowed: 0.24,
          defRushPlays: 28,
          defRushEpaPerPlayAllowed: 0.08,
        },
      ],
      "DET",
    );
    expect(isObservation(epaObs)).toBe(true);
    if (isObservation(epaObs)) {
      expect(epaObs.provenance).toBe("signals/opponent-adjusted-epa.ts#computeOpponentAdjustedEpa");
      expect(epaObs.value).toBeGreaterThan(0);
    }

    const tlObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.realTurnoverLuckDecomposition({
      team: "CIN",
      defensivePlays: 620,
      opponentDropbacks: 360,
      fumblesForced: 12,
      fumblesRecoveredByTeam: 3,
      interceptions: 8,
    });
    expect(isObservation(tlObs)).toBe(true);

    const pmObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.pressureMatchup({
      home: { teamId: "DET", passBlockDropbacks: 280, pressuresAllowed: 72, passRushDropbacks: 290, pressuresGenerated: 112 },
      away: { teamId: "CHI", passBlockDropbacks: 275, pressuresAllowed: 108, passRushDropbacks: 270, pressuresGenerated: 82 },
    });
    expect(isObservation(pmObs)).toBe(true);

    const qbObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.qbEpaCpoe({
      homeQb: { teamId: "DET", qbName: "J.Goff", dropbacks: 320, passEpaPerPlay: 0.22, cpoePctPoints: 4.1 },
      awayQb: { teamId: "CHI", qbName: "C.Williams", dropbacks: 310, passEpaPerPlay: 0.02, cpoePctPoints: -1.4 },
    });
    expect(isObservation(qbObs)).toBe(true);

    const clvObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.marketClvFeatures({
      market: "SPREAD",
      side: "HOME",
      decisionPriceDecimal: 1.95,
      closingPriceDecimal: 1.83,
      decisionLine: -3.0,
      closingLine: -4.5,
    });
    expect(isObservation(clvObs)).toBe(true);

    const hrObs = SOVEREIGN_V57_SIGNAL_ADAPTERS.verifiedHorseraceMetrics([0.7, 0.25, 0.65], [1, 0, 1]);
    expect(isObservation(hrObs)).toBe(true);

    expect(isFailClosed(SOVEREIGN_V57_SIGNAL_ADAPTERS.realOpponentAdjustedEpa(null, "DET"))).toBe(true);
    expect(isFailClosed(SOVEREIGN_V57_SIGNAL_ADAPTERS.pressureMatchup(null))).toBe(true);
    expect(
      isFailClosed(
        SOVEREIGN_V57_SIGNAL_ADAPTERS.realTurnoverLuckDecomposition({
          team: "CIN",
          defensivePlays: 50,
          opponentDropbacks: 30,
          fumblesForced: 1,
          fumblesRecoveredByTeam: 0,
          interceptions: 1,
        }),
      ),
    ).toBe(true);
  });
});
