import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const PYTHON_BIN = process.env.PYTHON_BIN || (process.platform === "win32" ? "python" : "python3");
import {
  agarwalContinuousGeometryGuard,
  aggregateLeapCrowdLogOdds,
  certifyBettingSampleSizePower,
  compute199BinCrps,
  compute20PillarCredalPolytope,
  compute5SurfaceCoupledEquilibrium,
  computeBarberNonExchangeableConformal,
  computeBdb2027CutForceBrkKtd,
  computeCoffinCornerPuntAndKickerIcing,
  computeDomeSilentCountAndBoundedOrdinal,
  computeExactMurphyBrier,
  computeMaxEntIrlPlayCallProb,
  computeWhoBlocksWhomAndStrain,
  d2EquivariantBallNodeTrajectory,
  entmax15,
  evaluateGhostbustersAndRedEpa,
  evaluateSovereignV55MasterBridge,
  psdProject2x2Covariance,
  reallocateDirichletStickyShareVacancy,
  shrinkMarcelRushingYpc,
  simulateStepAndTurnMto,
  updateDynamicKernelBradleyTerry,
  zooSymmetricRelationalPool,
} from "../sovereign-v55-master-bridge.js";

const REPO_ROOT = resolve(__dirname, "../../../..");

describe("Sovereign V55/V56 Master Bridge - 9 Kernel Families + Python Parity", () => {
  it("verifies BDB 2019-2027 9-stage snap physics invariants", () => {
    const a = zooSymmetricRelationalPool([
      [1.2, 3.4, -0.5, 2.1],
      [2.8, 1.0, 0.5, 4.3],
    ]);
    const b = zooSymmetricRelationalPool([
      [2.8, 1.0, 0.5, 4.3],
      [1.2, 3.4, -0.5, 2.1],
    ]);
    expect(a).toEqual(b);

    const stepCdf = Array.from({ length: 199 }, (_, i) => (i - 99 >= 5 ? 1 : 0));
    expect(compute199BinCrps(stepCdf, 5)).toBeCloseTo(0, 12);

    const strain = computeWhoBlocksWhomAndStrain([1.8, 3.2], [4.5, 2.1], [0.58, 0.81]);
    expect(strain.peakStrain).toBeCloseTo(2.5, 6);
    expect(strain.weakLinkCollapseProb).toBeGreaterThan(0.2);

    const pEnt = entmax15([3.0, 1.2, -5.0]);
    expect(pEnt[2]).toBe(0);
    expect(pEnt[0]! + pEnt[1]! + pEnt[2]!).toBeCloseTo(1, 7);

    const fwd = d2EquivariantBallNodeTrajectory(40, 12.0, 6.0, 2.5, 1.4);
    const refl = d2EquivariantBallNodeTrajectory(40, 53.3 - 12.0, 6.0, -2.5, 1.4);
    expect(fwd.landingX).toBeCloseTo(refl.landingX, 10);
    expect(fwd.landingY + refl.landingY).toBeCloseTo(53.3, 10);

    const gb = evaluateGhostbustersAndRedEpa(0.41, 0.56, [0.5, 0.3, 0.2], [0.4, 0.1, -0.2]);
    expect(gb.coverageExecutionDelta).toBeCloseTo(0.15, 8);
    expect(gb.redEpa).toBeCloseTo(0.19, 8);

    const ag = agarwalContinuousGeometryGuard([1.4, 2.8, 4.1]);
    expect(ag.topologicalBettiUsed).toBe(false);
    expect(ag.softMinSeparation).toBeGreaterThan(1.0);

    expect(simulateStepAndTurnMto(75, 6.2, 1.15)).toBeGreaterThan(
      simulateStepAndTurnMto(10, 2.5, 0.85),
    );

    const st = computeCoffinCornerPuntAndKickerIcing(58, 4.65, 48, true);
    expect(st.expectedPinInside20Prob).toBeGreaterThan(0.5);
    expect(Math.abs(st.icingDelta)).toBeLessThan(0.015);

    const bdb27 = computeBdb2027CutForceBrkKtd(98, 7.8, 2.1, 0.85);
    expect(bdb27.cutForceNewtons).toBeGreaterThan(1500);
    expect(bdb27.ktdDifficulty).toBeGreaterThan(0.6);
  });

  it("verifies Credal Polytope, 5-Surface Conservation, Murphy Brier, Barber Conformal, Dynamic BT, Vacancy, Dome, RobustDFS, and MaxEnt IRL", () => {
    const credal = compute20PillarCredalPolytope(
      Array.from({ length: 20 }, (_, i) => 0.59 + (i - 10) * 0.004),
    );
    expect(credal.pillarCount).toBe(20);
    expect(credal.credalLowerProb).toBeLessThanOrEqual(credal.linearPoolProb);
    expect(credal.credalUpperProb).toBeGreaterThanOrEqual(credal.linearPoolProb);
    expect(credal.sniperGateCleared).toBe(true);

    const coupled = compute5SurfaceCoupledEquilibrium(47.5, 3.5, [0.38, 0.27, 0.2, 0.15]);
    expect(coupled.exactTdConservationVerified).toBe(true);
    expect(coupled.showdownCaptainDfsMultiplier).toBe(1.5);

    const murphy = computeExactMurphyBrier([0.18, 0.24, 0.61, 0.68, 0.82], [0, 1, 1, 0, 1], 5);
    expect(murphy.exactIdentityResidual).toBeLessThan(1e-12);

    const barber = computeBarberNonExchangeableConformal([0.1, 0.2, 0.35, 0.5, 0.8], 0.96, 0.2);
    expect(barber.radius).toBeGreaterThanOrEqual(0.5);

    const cert = certifyBettingSampleSizePower(0.55, -110);
    expect(cert.nMinOneSided95).toBeGreaterThanOrEqual(970);
    expect(cert.nMinOneSided95).toBeLessThanOrEqual(995);
    expect(cert.certifiedAt500Bets).toBe(false);

    const bt = updateDynamicKernelBradleyTerry(0.25, -0.1, 10);
    expect(bt.updatedHomeRating).toBeGreaterThan(0.25);

    const vac = reallocateDirichletStickyShareVacancy(
      { WR1: 0.28, WR2: 0.22, TE1: 0.18, RB1: 0.16, WR3: 0.16 },
      ["WR1"],
    );
    expect(vac.WR1).toBe(0);
    expect(Object.values(vac).reduce((a, b) => a + b, 0)).toBeCloseTo(1, 12);
    expect(shrinkMarcelRushingYpc(6.8, 22)).toBeLessThan(5.0);

    const dome = computeDomeSilentCountAndBoundedOrdinal(true, 0.25, 1.2);
    expect(dome.falseStartAndUnblockedRushPenaltyEpa).toBeLessThan(-0.05);
    expect(dome.boundedOrdinalScore0To100).toBeGreaterThan(70);

    const psd = psdProject2x2Covariance([
      [1.0, 2.0],
      [2.0, 1.0],
    ]);
    const det = psd[0][0] * psd[1][1] - psd[0][1] * psd[1][0];
    expect(det).toBeGreaterThan(0);

    const leap = aggregateLeapCrowdLogOdds(0.52, [0.62, 0.65, 0.6]);
    expect(leap).toBeGreaterThan(0.52);
    expect(leap).toBeLessThan(0.65);

    expect(computeMaxEntIrlPlayCallProb(false, false, true, false)).toBeGreaterThan(
      computeMaxEntIrlPlayCallProb(true, false, false, true),
    );

    const receipt = evaluateSovereignV55MasterBridge({ anchorProb: 0.61, isLoudDome: true });
    expect(receipt.coupled5Surface.exactTdConservationVerified).toBe(true);
  });

  it("matches Python sample_size_edge_certification and Murphy Brier to < 1e-9", () => {
    const pyOut = execFileSync(
      PYTHON_BIN,
      [
        "-c",
        [
          "import json, numpy as np",
          "from intelligence.kernels.sweep60day_ep_net_kickoff_robustdfs_leap_covshift_v52 import sample_size_edge_certification",
          "c = sample_size_edge_certification(0.55, -110.0)",
          "p = np.array([0.18, 0.24, 0.61, 0.68, 0.82]); y = np.array([0, 1, 1, 0, 1])",
          "print(json.dumps({'cert': c, 'raw_brier': float(np.mean((p - y)**2))}))",
        ].join("; "),
      ],
      { cwd: REPO_ROOT, env: { ...process.env, PYTHONPATH: REPO_ROOT }, encoding: "utf-8" },
    );
    const parsed = JSON.parse(pyOut) as {
      cert: { breakeven_prob: number; n_min_one_sided_95: number };
      raw_brier: number;
    };
    const tsCert = certifyBettingSampleSizePower(0.55, -110);
    expect(Math.abs(Number(tsCert.breakevenProb.toFixed(6)) - parsed.cert.breakeven_prob)).toBeLessThan(1e-9);
    expect(tsCert.nMinOneSided95).toBe(parsed.cert.n_min_one_sided_95);
    const tsMurphy = computeExactMurphyBrier([0.18, 0.24, 0.61, 0.68, 0.82], [0, 1, 1, 0, 1], 5);
    expect(Math.abs(tsMurphy.rawBrier - parsed.raw_brier)).toBeLessThan(1e-12);
  }, 20_000);
});
