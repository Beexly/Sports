/**
 * Sovereign V60 TypeScript Mirror (BK-541..BK-546) - Wed Nov 25 AM X Sweep & Anti-Grift Self-Audit.
 * Pure 7-bit ASCII, < 1e-9 parity with `intelligence/kernels/x_sweep_nov25_am_bayesian_qb_wowy_pgwe_fg55_v60.py`.
 */

export interface BayesianQbPosterior {
  readonly posteriorMean: number;
  readonly posteriorMeanSd: number;
  readonly predictiveScale: number;
  readonly dfNu: number;
  readonly ci90Low: number;
  readonly ci90High: number;
  readonly shrinkageWeightData: number;
}

export function computeBayesianQbPosterior(
  sampleMeanEpa: number,
  sampleSdEpa: number,
  nDropbacks: number,
  priorMean = 0.015,
  priorKappa = 85.0,
  priorAlpha = 42.5,
  priorBeta = 72.25,
): BayesianQbPosterior {
  const n = Math.max(0, Math.trunc(nDropbacks));
  const r6 = (x: number) => Math.round(x * 1e6) / 1e6;
  const r4 = (x: number) => Math.round(x * 1e4) / 1e4;
  if (n === 0) {
    const df = 2.0 * priorAlpha;
    const scale = Math.sqrt((priorBeta * (priorKappa + 1.0)) / (priorAlpha * priorKappa));
    const meanSe = Math.sqrt(priorBeta / (priorAlpha * priorKappa));
    return {
      posteriorMean: r6(priorMean),
      posteriorMeanSd: r6(meanSe),
      predictiveScale: r6(scale),
      dfNu: r4(df),
      ci90Low: r6(priorMean - 1.644854 * meanSe),
      ci90High: r6(priorMean + 1.644854 * meanSe),
      shrinkageWeightData: 0.0,
    };
  }
  const s2 = Math.max(0.25, sampleSdEpa * sampleSdEpa);
  const kappaN = priorKappa + n;
  const muN = (priorKappa * priorMean + n * sampleMeanEpa) / kappaN;
  const alphaN = priorAlpha + 0.5 * n;
  const ssWithin = 0.5 * Math.max(0, n - 1) * s2;
  const ssBetween = 0.5 * ((priorKappa * n) / kappaN) * (sampleMeanEpa - priorMean) ** 2;
  const betaN = priorBeta + ssWithin + ssBetween;
  const dfNu = 2.0 * alphaN;
  const meanVar = betaN / (Math.max(1.0, alphaN - 1.0) * kappaN);
  const meanSd = Math.sqrt(Math.max(1e-9, meanVar));
  const predScale = Math.sqrt(Math.max(1e-9, (betaN * (kappaN + 1.0)) / (alphaN * kappaN)));
  const t90 = 1.644854 * (1.0 + 1.0 / Math.max(4.0, dfNu));
  return {
    posteriorMean: r6(muN),
    posteriorMeanSd: r6(meanSd),
    predictiveScale: r6(predScale),
    dfNu: r4(dfNu),
    ci90Low: r6(muN - t90 * meanSd),
    ci90High: r6(muN + t90 * meanSd),
    shrinkageWeightData: r6(n / kappaN),
  };
}

export function computeWowyHapmStabilityBlend(
  seasonPerGame: number,
  recentL4PerGame: number,
  gamesPlayed: number,
  recentGames = 4,
  withoutTeammateDelta = 0.0,
  withoutTeammateSnaps = 0,
  hapmRidgeTauSnaps = 140.0,
  roleShiftTauGames = 3.5,
) {
  const r4 = (x: number) => Math.round(x * 1e4) / 1e4;
  const gp = Math.max(1, Math.trunc(gamesPlayed));
  const rGp = Math.max(0, Math.min(gp, Math.trunc(recentGames)));
  let wL4 = gp < 4 ? 0.0 : rGp / (rGp + roleShiftTauGames);
  wL4 = Math.min(0.56, wL4);
  const baseRoleRate = (1.0 - wL4) * seasonPerGame + wL4 * recentL4PerGame;
  const nWo = Math.max(0, Math.trunc(withoutTeammateSnaps));
  const wWowy = nWo / (nWo + hapmRidgeTauSnaps);
  const stabilizedWowyDelta = wWowy * withoutTeammateDelta;
  const projectedRate = Math.max(0.0, baseRoleRate + stabilizedWowyDelta);
  return {
    seasonPerGame: r4(seasonPerGame),
    recentL4PerGame: r4(recentL4PerGame),
    l4BlendWeight: r4(wL4),
    baseRoleStabilized: r4(baseRoleRate),
    wowyShrinkageFactor: r4(wWowy),
    stabilizedWowyDelta: r4(stabilizedWowyDelta),
    hapmProjectedPerGame: r4(projectedRate),
  };
}

export function computePgweSingleGameProb(
  netEpaPerPlay: number,
  netSuccessRate: number,
  netTurnovers: number,
): number {
  const z = 8.4 * netEpaPerPlay + 5.2 * netSuccessRate + 0.18 * netTurnovers;
  const zClamped = Math.max(-12.0, Math.min(12.0, z));
  return 1.0 / (1.0 + Math.exp(-zClamped));
}

export function computeFg55EraRegimeShiftPrior(
  kickDistanceYds: number,
  season = 2026,
  isIndoor = true,
  windMph = 0.0,
) {
  const r4 = (x: number) => Math.round(x * 1e4) / 1e4;
  const r1 = (x: number) => Math.round(x * 10) / 10;
  const modernEraShiftLogit = season >= 2025 ? 0.72 : season >= 2021 ? 0.34 : 0.0;
  const domeLogit = isIndoor ? 0.22 : -0.045 * Math.max(0.0, windMph - 8.0);
  const legacyLogit = 0.58 - 0.128 * (kickDistanceYds - 52.0) + domeLogit;
  const modernSlopeRelief = season >= 2025 ? 0.042 * Math.max(0.0, kickDistanceYds - 50.0) : 0.0;
  const modernLogit = legacyLogit + modernEraShiftLogit + modernSlopeRelief;
  const pLegacy = 1.0 / (1.0 + Math.exp(-Math.max(-10.0, Math.min(10.0, legacyLogit))));
  const pModern = 1.0 / (1.0 + Math.exp(-Math.max(-10.0, Math.min(10.0, modernLogit))));
  return {
    kickDistanceYds: r1(kickDistanceYds),
    legacyPre2021MakeProb: r4(pLegacy),
    modernEraMakeProb: r4(pModern),
    regimeShiftProbGain: r4(pModern - pLegacy),
    expectedFgPointsModern: r4(3.0 * pModern),
  };
}
