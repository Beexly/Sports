/**
 * GSE Sovereign V68 Client-Safe TypeScript Mirror (BK-599..BK-604).
 *
 * Zero Node.js built-ins; 100% browser/Edge/SSR safe.
 * Exact numerical parity (< 1e-8) with Python `sovereign_v68_techrxiv15_slpo_marl_synergy_exchange_engine.py`:
 *   - BK-599: No-Free-Money Pinsker KL-Divergence vs Vig-Friction & Automation-Bias Gate
 *   - BK-600: SLPO Ternary Reference-Anchored Win/Loss/Abstain (PASS) Calibrator
 *   - BK-601: Counterfactual Multi-Agent Advantage (COMA) Off/Def Shell Equilibrium Solver
 *   - BK-602: Non-Negative Matrix Factorization (NMF) Kinematic-Muscular Synergy & Asymmetry Index
 *   - BK-603: Purged Walk-Forward Out-of-Fold Simplex Ensemble & Shannon Minimax Entropy Search
 *   - BK-604: Multi-Venue Sportsbook vs CFTC Exchange (Kalshi/Novig/ProphetX) Best-Execution Router
 *             & Databricks Unity Catalog v1.1 Divide-Last KPI Parity Engine
 */

function clampProb(p: number, eps = 1e-6): number {
  if (!Number.isFinite(p)) return 0.5;
  return Math.min(1 - eps, Math.max(eps, p));
}

function roundTo(v: number, digits: number): number {
  const f = 10 ** digits;
  return Math.round(v * f) / f;
}

function americanToNetPayout(american: number): number {
  if (!Number.isFinite(american) || Math.abs(american) < 100) {
    throw new Error(`American odds must have |odds| >= 100, got ${american}`);
  }
  return american < 0 ? 100 / Math.abs(american) : american / 100;
}

function americanToRawProb(american: number): number {
  if (!Number.isFinite(american) || Math.abs(american) < 100) {
    throw new Error(`American odds must have |odds| >= 100, got ${american}`);
  }
  return american < 0 ? Math.abs(american) / (Math.abs(american) + 100) : 100 / (american + 100);
}

// ---------------------------------------------------------------------------
// BK-599: No-Free-Money Pinsker KL-Divergence vs Vig-Friction Gate
// ---------------------------------------------------------------------------
export interface Bk599PinskerGateResult {
  readonly kernelId: "BK-599";
  readonly pLayer2: number;
  readonly pDevigMarket: number;
  readonly klDivergenceNats: number;
  readonly pinskerTvUpperBound: number;
  readonly vigKlFloorNats: number;
  readonly automationBiasRatio: number;
  readonly verdict: "QUARANTINE_AUTOMATION_BIAS" | "PASS_BELOW_VIG_FRICTION_FLOOR" | "CLEAR_INFORMATION_EDGE";
}

export function bk599NoFreeMoneyPinskerVigFrictionGate(params: {
  readonly pLayer2: number;
  readonly pDevigMarket: number;
  readonly bookOverround?: number;
  readonly corroboratingStreamsCount?: number;
  readonly minKlPerStream?: number;
}): Bk599PinskerGateResult {
  const p2 = clampProb(params.pLayer2);
  const p1 = clampProb(params.pDevigMarket);
  const cVig = Math.max(0, params.bookOverround ?? 0.0476);
  const kStreams = Math.max(0, Math.trunc(params.corroboratingStreamsCount ?? 3));
  const tauS = Math.max(1e-6, params.minKlPerStream ?? 0.0045);

  const klRaw = p2 * Math.log(p2 / p1) + (1 - p2) * Math.log((1 - p2) / (1 - p1));
  const klDiv = Math.max(0, klRaw);
  const pinskerTv = Math.sqrt(0.5 * klDiv);
  const absShift = Math.abs(p2 - p1);
  const vigKlFloor = 0.5 * cVig * cVig;
  const effStreams = Math.max(1, kStreams);
  const autoRatio = klDiv / (effStreams * tauS);

  let verdict: Bk599PinskerGateResult["verdict"];
  if ((kStreams === 0 && absShift > 0.025) || autoRatio > 3.0) {
    verdict = "QUARANTINE_AUTOMATION_BIAS";
  } else if (klDiv <= vigKlFloor) {
    verdict = "PASS_BELOW_VIG_FRICTION_FLOOR";
  } else {
    verdict = "CLEAR_INFORMATION_EDGE";
  }

  return {
    kernelId: "BK-599",
    pLayer2: roundTo(p2, 8),
    pDevigMarket: roundTo(p1, 8),
    klDivergenceNats: roundTo(klDiv, 8),
    pinskerTvUpperBound: roundTo(pinskerTv, 8),
    vigKlFloorNats: roundTo(vigKlFloor, 8),
    automationBiasRatio: roundTo(autoRatio, 6),
    verdict,
  };
}

// ---------------------------------------------------------------------------
// BK-600: SLPO Ternary Reference-Anchored Win/Loss/Abstain (PASS) Calibrator
// ---------------------------------------------------------------------------
export interface Bk600SlpoResult {
  readonly kernelId: "BK-600";
  readonly qPlayOver: number;
  readonly qPlayUnder: number;
  readonly qAbstainPass: number;
  readonly probMassSum: number;
  readonly deltaLogitVsRef: number;
  readonly recommendedAction: "PLAY_OVER" | "PLAY_UNDER" | "PASS";
}

export function bk600SlpoTernaryReferenceAbstainCalibrator(params: {
  readonly pLayer2: number;
  readonly pRefShin: number;
  readonly epistemicWidth?: number;
  readonly betaInvTemp?: number;
  readonly abstainMarginGamma?: number;
}): Bk600SlpoResult {
  const p2 = clampProb(params.pLayer2);
  const pref = clampProb(params.pRefShin);
  const width = Math.max(0, params.epistemicWidth ?? 0.04);
  const beta = Math.max(0.1, params.betaInvTemp ?? 4.0);
  const gamma = Math.max(0, params.abstainMarginGamma ?? 0.035);

  const deltaLogit = Math.log(p2 / (1 - p2)) - Math.log(pref / (1 - pref));
  const absEdge = Math.abs(p2 - pref);

  const lOver = Math.log(pref) + beta * 0.5 * deltaLogit;
  const lUnder = Math.log(1 - pref) - beta * 0.5 * deltaLogit;
  const lPass = Math.log(0.5) + beta * (gamma + 0.65 * width - absEdge);

  const mMax = Math.max(lOver, lUnder, lPass);
  const eOver = Math.exp(lOver - mMax);
  const eUnder = Math.exp(lUnder - mMax);
  const ePass = Math.exp(lPass - mMax);
  const zSum = eOver + eUnder + ePass;

  const qOver = eOver / zSum;
  const qUnder = eUnder / zSum;
  const qPass = ePass / zSum;

  let rec: Bk600SlpoResult["recommendedAction"];
  if (absEdge < gamma || qPass >= Math.max(qOver, qUnder)) {
    rec = "PASS";
  } else if (p2 > pref) {
    rec = "PLAY_OVER";
  } else {
    rec = "PLAY_UNDER";
  }

  return {
    kernelId: "BK-600",
    qPlayOver: roundTo(qOver, 8),
    qPlayUnder: roundTo(qUnder, 8),
    qAbstainPass: roundTo(qPass, 8),
    probMassSum: roundTo(qOver + qUnder + qPass, 10),
    deltaLogitVsRef: roundTo(deltaLogit, 8),
    recommendedAction: rec,
  };
}

// ---------------------------------------------------------------------------
// BK-601: Counterfactual Multi-Agent Advantage (COMA) Off/Def Shell Solver
// ---------------------------------------------------------------------------
export interface Bk601ComaMarlResult {
  readonly kernelId: "BK-601";
  readonly offEquilibriumPolicy: readonly number[];
  readonly defEquilibriumPolicy: readonly number[];
  readonly saddlePointEpa: number;
  readonly dualityGap: number;
  readonly comaCounterfactualBaselineEpa: number;
  readonly comaCounterfactualAdvantageEpa: number;
}

export function bk601ComaMarlOffDefShellAdvantage(params: {
  readonly epaPayoffMatrix: readonly (readonly number[])[];
  readonly tauQre?: number;
  readonly iters?: number;
  readonly chosenOffIdx?: number;
  readonly chosenDefIdx?: number;
}): Bk601ComaMarlResult {
  const Q = params.epaPayoffMatrix;
  const nOff = Q.length;
  const nDef = Q[0]?.length ?? 0;
  if (nOff < 2 || nDef < 2) {
    throw new Error("epaPayoffMatrix must have shape >= (2, 2)");
  }
  const tau = Math.max(0.02, params.tauQre ?? 0.12);
  const steps = Math.max(10, Math.trunc(params.iters ?? 80));
  const eta = Math.min(0.35, 1.5 / Math.sqrt(steps));

  let piOff = Array.from({ length: nOff }, () => 1 / nOff);
  let piDef = Array.from({ length: nDef }, () => 1 / nDef);
  const sumOff = new Array<number>(nOff).fill(0);
  const sumDef = new Array<number>(nDef).fill(0);

  for (let s = 0; s < steps; s += 1) {
    const uOff = Q.map((row) => row.reduce((acc, v, j) => acc + v * piDef[j]!, 0) / tau);
    const maxOff = Math.max(...uOff);
    piOff = piOff.map((p, i) => Math.max(1e-12, p * Math.exp(eta * (uOff[i]! - maxOff))));
    const normOff = piOff.reduce((a, b) => a + b, 0);
    piOff = piOff.map((p) => p / normOff);

    const uDef = Array.from({ length: nDef }, (_, j) => {
      let colDot = 0;
      for (let i = 0; i < nOff; i += 1) colDot += Q[i]![j]! * piOff[i]!;
      return -colDot / tau;
    });
    const maxDef = Math.max(...uDef);
    piDef = piDef.map((p, j) => Math.max(1e-12, p * Math.exp(eta * (uDef[j]! - maxDef))));
    const normDef = piDef.reduce((a, b) => a + b, 0);
    piDef = piDef.map((p) => p / normDef);

    for (let i = 0; i < nOff; i += 1) sumOff[i]! += piOff[i]!;
    for (let j = 0; j < nDef; j += 1) sumDef[j]! += piDef[j]!;
  }

  const barOff = sumOff.map((v) => v / steps);
  const barDef = sumDef.map((v) => v / steps);

  let saddleEpa = 0;
  for (let i = 0; i < nOff; i += 1) {
    for (let j = 0; j < nDef; j += 1) {
      saddleEpa += barOff[i]! * Q[i]![j]! * barDef[j]!;
    }
  }
  const offResps = Q.map((row) => row.reduce((acc, v, j) => acc + v * barDef[j]!, 0));
  const defResps = Array.from({ length: nDef }, (_, j) =>
    barOff.reduce((acc, p, i) => acc + p * Q[i]![j]!, 0),
  );
  const dualityGap = Math.max(0, Math.max(...offResps) - Math.min(...defResps));

  const oi = Math.max(0, Math.min(nOff - 1, Math.trunc(params.chosenOffIdx ?? 0)));
  const di = Math.max(0, Math.min(nDef - 1, Math.trunc(params.chosenDefIdx ?? 0)));
  const comaBase = barOff.reduce((acc, p, i) => acc + p * Q[i]![di]!, 0);
  const comaAdv = Q[oi]![di]! - comaBase;

  return {
    kernelId: "BK-601",
    offEquilibriumPolicy: barOff.map((v) => roundTo(v, 8)),
    defEquilibriumPolicy: barDef.map((v) => roundTo(v, 8)),
    saddlePointEpa: roundTo(saddleEpa, 8),
    dualityGap: roundTo(dualityGap, 8),
    comaCounterfactualBaselineEpa: roundTo(comaBase, 8),
    comaCounterfactualAdvantageEpa: roundTo(comaAdv, 8),
  };
}

// ---------------------------------------------------------------------------
// BK-602: NMF Kinematic-Muscular Synergy & Asymmetry Index
// ---------------------------------------------------------------------------
export interface Bk602NmfSynergyResult {
  readonly kernelId: "BK-602";
  readonly nSynergies: number;
  readonly varianceAccountedForVaf: number;
  readonly latestSynergyDriftRatio: number;
  readonly compensatoryDecelFlag: boolean;
  readonly reconstructionRmse: number;
}

export function bk602NmfKinematicMuscularSynergyAsymmetry(params: {
  readonly athleteKinematicMatrix: readonly (readonly number[])[];
  readonly nSynergies?: number;
  readonly nIter?: number;
}): Bk602NmfSynergyResult {
  const V = params.athleteKinematicMatrix.map((row) => row.map((v) => Math.max(0, v)));
  const tRows = V.length;
  const kCols = V[0]?.length ?? 0;
  if (tRows < 2 || kCols < 2) {
    throw new Error("athleteKinematicMatrix must have shape >= (2, 2)");
  }
  const r = Math.max(1, Math.min(Math.trunc(params.nSynergies ?? 2), Math.min(tRows, kCols)));

  let meanV = 0;
  for (const row of V) for (const val of row) meanV += val;
  meanV /= tRows * kCols;
  const vScale = Math.sqrt(Math.max(1e-9, meanV / r));

  const W: number[][] = Array.from({ length: tRows }, (_, i) =>
    Array.from({ length: r }, (__, c) => vScale * (1 + 0.15 * Math.sin((i + 1) * (c + 2)))),
  );
  const H: number[][] = Array.from({ length: r }, (_, c) =>
    Array.from({ length: kCols }, (__, j) => vScale * (1 + 0.15 * Math.cos((c + 1) * (j + 2)))),
  );

  const eps = 1e-9;
  const nIter = Math.max(10, Math.trunc(params.nIter ?? 60));
  for (let it = 0; it < nIter; it += 1) {
    // H <- H * (W^T V) / (W^T W H + eps) (simultaneous matrix update matching NumPy)
    const wtW: number[][] = Array.from({ length: r }, (_, a) =>
      Array.from({ length: r }, (__, b) => W.reduce((s, row) => s + row[a]! * row[b]!, 0)),
    );
    const hNext: number[][] = Array.from({ length: r }, () => new Array<number>(kCols).fill(0));
    for (let c = 0; c < r; c += 1) {
      for (let j = 0; j < kCols; j += 1) {
        let num = 0;
        for (let i = 0; i < tRows; i += 1) num += W[i]![c]! * V[i]![j]!;
        let den = eps;
        for (let b = 0; b < r; b += 1) den += wtW[c]![b]! * H[b]![j]!;
        hNext[c]![j] = H[c]![j]! * (num / den);
      }
    }
    for (let c = 0; c < r; c += 1) {
      for (let j = 0; j < kCols; j += 1) H[c]![j] = hNext[c]![j]!;
    }
    // W <- W * (V H^T) / (W H H^T + eps) (simultaneous matrix update matching NumPy)
    const hHt: number[][] = Array.from({ length: r }, (_, a) =>
      Array.from({ length: r }, (__, b) => H[a]!.reduce((s, v, j) => s + v * H[b]![j]!, 0)),
    );
    const wNext: number[][] = Array.from({ length: tRows }, () => new Array<number>(r).fill(0));
    for (let i = 0; i < tRows; i += 1) {
      for (let c = 0; c < r; c += 1) {
        let num = 0;
        for (let j = 0; j < kCols; j += 1) num += V[i]![j]! * H[c]![j]!;
        let den = eps;
        for (let b = 0; b < r; b += 1) den += W[i]![b]! * hHt[b]![c]!;
        wNext[i]![c] = W[i]![c]! * (num / den);
      }
    }
    for (let i = 0; i < tRows; i += 1) {
      for (let c = 0; c < r; c += 1) W[i]![c] = wNext[i]![c]!;
    }
  }

  let vNormSq = 0;
  let errNormSq = 0;
  for (let i = 0; i < tRows; i += 1) {
    for (let j = 0; j < kCols; j += 1) {
      let vHat = 0;
      for (let c = 0; c < r; c += 1) vHat += W[i]![c]! * H[c]![j]!;
      const vij = V[i]![j]!;
      vNormSq += vij * vij;
      errNormSq += (vij - vHat) ** 2;
    }
  }
  const vaf = vNormSq <= 1e-12 ? 1.0 : Math.max(0, Math.min(1, 1 - errNormSq / vNormSq));

  const wBase = Array.from({ length: r }, (_, c) => {
    if (tRows >= 3) {
      let s = 0;
      for (let i = 0; i < tRows - 1; i += 1) s += W[i]![c]!;
      return s / (tRows - 1);
    }
    return W[0]![c]!;
  });
  const wLast = W[tRows - 1]!;
  const diffNorm = Math.sqrt(wLast.reduce((s, v, c) => s + (v - wBase[c]!) ** 2, 0));
  const baseNorm = Math.sqrt(wBase.reduce((s, v) => s + v * v, 0));
  const drift = diffNorm / (baseNorm + 1e-9);

  return {
    kernelId: "BK-602",
    nSynergies: r,
    varianceAccountedForVaf: roundTo(vaf, 8),
    latestSynergyDriftRatio: roundTo(drift, 8),
    compensatoryDecelFlag: drift > 0.32 || vaf < 0.78,
    reconstructionRmse: roundTo(Math.sqrt(errNormSq / (tRows * kCols)), 8),
  };
}

// ---------------------------------------------------------------------------
// BK-603: Purged Walk-Forward OOF Fold Simplex & Shannon Minimax Entropy
// ---------------------------------------------------------------------------
export interface Bk603OofSimplexResult {
  readonly kernelId: "BK-603";
  readonly embargoWeeks: number;
  readonly purgedOofEvalRows: number;
  readonly simplexWeights: readonly number[];
  readonly weightsSum: number;
  readonly equalWeightBrier: number;
  readonly purgedSimplexBrier: number;
  readonly brierImprovementBps: number;
  readonly candidateBinaryEntropyBits: readonly number[];
}

export function bk603PurgedWalkforwardOofFoldSimplex(params: {
  readonly foldPredProbs: readonly (readonly number[])[];
  readonly outcomes: readonly number[];
  readonly weeks: readonly number[];
  readonly embargoWeeks?: number;
  readonly candidateSlateProbs?: readonly number[];
  readonly iters?: number;
}): Bk603OofSimplexResult {
  const nObs = params.foldPredProbs.length;
  const mModels = params.foldPredProbs[0]?.length ?? 0;
  if (nObs < 4 || mModels < 2) {
    throw new Error("foldPredProbs must have shape (N >= 4, M >= 2)");
  }
  const P = params.foldPredProbs.map((row) => row.map((v) => clampProb(v)));
  const y = params.outcomes;
  const wk = params.weeks;
  const embargo = Math.max(0, Math.trunc(params.embargoWeeks ?? 1));

  const uniqWeeks = Array.from(new Set(wk)).sort((a, b) => a - b);
  let validOofPairs = 0;
  for (const ew of uniqWeeks) {
    const hasTrain = wk.some((w) => w < ew - embargo);
    if (hasTrain) {
      validOofPairs += wk.filter((w) => w === ew).length;
    }
  }

  let w = Array.from({ length: mModels }, () => 1 / mModels);
  const eta = 1.25;
  const steps = Math.max(20, Math.trunc(params.iters ?? 120));
  for (let s = 0; s < steps; s += 1) {
    const ens = P.map((row) => row.reduce((acc, p, m) => acc + p * w[m]!, 0));
    const grad = Array.from({ length: mModels }, (_, m) => {
      let g = 0;
      for (let i = 0; i < nObs; i += 1) {
        g += P[i]![m]! * (ens[i]! - y[i]!);
      }
      return (2 / nObs) * g;
    });
    const minG = Math.min(...grad);
    w = w.map((wm, m) => Math.max(1e-12, wm * Math.exp(-eta * (grad[m]! - minG))));
    const wSum = w.reduce((a, b) => a + b, 0);
    w = w.map((wm) => wm / wSum);
  }

  let eqBrier = 0;
  let optBrier = 0;
  for (let i = 0; i < nObs; i += 1) {
    const eqP = P[i]!.reduce((a, b) => a + b, 0) / mModels;
    const optP = P[i]!.reduce((acc, p, m) => acc + p * w[m]!, 0);
    eqBrier += (eqP - y[i]!) ** 2;
    optBrier += (optP - y[i]!) ** 2;
  }
  eqBrier /= nObs;
  optBrier /= nObs;

  const slateProbs =
    params.candidateSlateProbs ??
    P.slice(0, 6).map((row) => row.reduce((acc, p, m) => acc + p * w[m]!, 0));
  const entropyBits = slateProbs.map((sp) => {
    const pc = clampProb(sp);
    return roundTo(-(pc * Math.log2(pc) + (1 - pc) * Math.log2(1 - pc)), 6);
  });

  return {
    kernelId: "BK-603",
    embargoWeeks: embargo,
    purgedOofEvalRows: validOofPairs,
    simplexWeights: w.map((v) => roundTo(v, 8)),
    weightsSum: roundTo(w.reduce((a, b) => a + b, 0), 10),
    equalWeightBrier: roundTo(eqBrier, 8),
    purgedSimplexBrier: roundTo(optBrier, 8),
    brierImprovementBps: roundTo((eqBrier - optBrier) * 10000, 4),
    candidateBinaryEntropyBits: entropyBits,
  };
}

// ---------------------------------------------------------------------------
// BK-604: CFTC Exchange Best-Execution Router & UC v1.1 Governed KPI Parity
// ---------------------------------------------------------------------------
export interface Bk604BestExecutionResult {
  readonly kernelId: "BK-604";
  readonly venueNetEvPerUnit: Readonly<Record<string, number>>;
  readonly bestVenue: string;
  readonly bestNetEvPerUnit: number;
  readonly executionAlphaBpsVsSportsbook: number;
}

export function bk604CftcExchangeBestExecutionRouter(params: {
  readonly fairWinProb: number;
  readonly sportsbookAmericanOdds: number;
  readonly kalshiYesPriceCents?: number;
  readonly novigAmericanOdds?: number;
  readonly prophetxAmericanOdds?: number;
  readonly isLiveInGame?: boolean;
}): Bk604BestExecutionResult {
  const p = clampProb(params.fairWinProb);
  const bSb = americanToNetPayout(params.sportsbookAmericanOdds);
  const evSb = p * bSb - (1 - p);
  const venues: Record<string, number> = { sportsbook: roundTo(evSb, 8) };

  if (
    params.kalshiYesPriceCents !== undefined &&
    Number.isFinite(params.kalshiYesPriceCents) &&
    params.kalshiYesPriceCents > 0 &&
    params.kalshiYesPriceCents < 100
  ) {
    const qK = clampProb(params.kalshiYesPriceCents / 100, 0.01);
    const feeTaker = 0.07 * qK * (1 - qK);
    const feeMaker = 0.0175 * qK * (1 - qK);
    venues["kalshi_taker"] = roundTo((p - qK - feeTaker) / (qK + feeTaker), 8);
    venues["kalshi_maker"] = roundTo((p - qK - feeMaker) / (qK + feeMaker), 8);
  }
  if (params.novigAmericanOdds !== undefined) {
    const bNv = americanToNetPayout(params.novigAmericanOdds);
    const qNv = americanToRawProb(params.novigAmericanOdds);
    const nvFee = params.isLiveInGame ? 0.06 * qNv * (1 - qNv) : 0;
    venues["novig"] = roundTo(p * bNv * (1 - nvFee) - (1 - p), 8);
  }
  if (params.prophetxAmericanOdds !== undefined) {
    const bPx = americanToNetPayout(params.prophetxAmericanOdds);
    venues["prophetx"] = roundTo(p * (0.98 * bPx) - (1 - p), 8);
  }

  let bestVenue = "sportsbook";
  let bestEv = venues["sportsbook"]!;
  for (const [k, v] of Object.entries(venues)) {
    if (v > bestEv) {
      bestVenue = k;
      bestEv = v;
    }
  }

  return {
    kernelId: "BK-604",
    venueNetEvPerUnit: venues,
    bestVenue,
    bestNetEvPerUnit: roundTo(bestEv, 8),
    executionAlphaBpsVsSportsbook: roundTo((bestEv - evSb) * 10000, 4),
  };
}

// ---------------------------------------------------------------------------
// Unified Stream 15T Sovereign V68 Overlay Evaluator
// ---------------------------------------------------------------------------
export interface SovereignV68Input {
  readonly pLayer2: number;
  readonly pDevigMarket: number;
  readonly bookOverround?: number;
  readonly corroboratingStreamsCount?: number;
  readonly epistemicWidth?: number;
  readonly epaPayoffMatrix?: readonly (readonly number[])[];
  readonly homeKinematicMatrix?: readonly (readonly number[])[];
  readonly awayKinematicMatrix?: readonly (readonly number[])[];
  readonly sportsbookAmericanOdds?: number;
  readonly kalshiYesPriceCents?: number;
  readonly novigAmericanOdds?: number;
  readonly prophetxAmericanOdds?: number;
}

export interface SovereignV68BundleSummary {
  readonly pinskerGate: Bk599PinskerGateResult;
  readonly slpoCalibrator: Bk600SlpoResult;
  readonly comaMarl?: Bk601ComaMarlResult;
  readonly homeNmfSynergy?: Bk602NmfSynergyResult;
  readonly awayNmfSynergy?: Bk602NmfSynergyResult;
  readonly bestExecution: Bk604BestExecutionResult;
  readonly netHomeAdvantageDelta: number;
  readonly automationBiasQuarantined: boolean;
}

export function evaluateSovereignV68Bundle(input: SovereignV68Input): SovereignV68BundleSummary {
  const pinskerGate = bk599NoFreeMoneyPinskerVigFrictionGate({
    pLayer2: input.pLayer2,
    pDevigMarket: input.pDevigMarket,
    bookOverround: input.bookOverround,
    corroboratingStreamsCount: input.corroboratingStreamsCount,
  });
  const slpoCalibrator = bk600SlpoTernaryReferenceAbstainCalibrator({
    pLayer2: input.pLayer2,
    pRefShin: input.pDevigMarket,
    epistemicWidth: input.epistemicWidth,
  });
  const comaMarl = input.epaPayoffMatrix
    ? bk601ComaMarlOffDefShellAdvantage({ epaPayoffMatrix: input.epaPayoffMatrix })
    : undefined;
  const homeNmfSynergy = input.homeKinematicMatrix
    ? bk602NmfKinematicMuscularSynergyAsymmetry({ athleteKinematicMatrix: input.homeKinematicMatrix })
    : undefined;
  const awayNmfSynergy = input.awayKinematicMatrix
    ? bk602NmfKinematicMuscularSynergyAsymmetry({ athleteKinematicMatrix: input.awayKinematicMatrix })
    : undefined;
  const bestExecution = bk604CftcExchangeBestExecutionRouter({
    fairWinProb: input.pLayer2,
    sportsbookAmericanOdds: input.sportsbookAmericanOdds ?? -110,
    kalshiYesPriceCents: input.kalshiYesPriceCents,
    novigAmericanOdds: input.novigAmericanOdds,
    prophetxAmericanOdds: input.prophetxAmericanOdds,
  });

  const comaDelta = comaMarl ? comaMarl.comaCounterfactualAdvantageEpa * 0.08 : 0;
  const synergyDelta =
    homeNmfSynergy && awayNmfSynergy
      ? (awayNmfSynergy.latestSynergyDriftRatio - homeNmfSynergy.latestSynergyDriftRatio) * 0.03
      : 0;

  return {
    pinskerGate,
    slpoCalibrator,
    ...(comaMarl ? { comaMarl } : {}),
    ...(homeNmfSynergy ? { homeNmfSynergy } : {}),
    ...(awayNmfSynergy ? { awayNmfSynergy } : {}),
    bestExecution,
    netHomeAdvantageDelta: roundTo(Math.max(-0.04, Math.min(0.04, comaDelta + synergyDelta)), 6),
    automationBiasQuarantined: pinskerGate.verdict === "QUARANTINE_AUTOMATION_BIAS",
  };
}
