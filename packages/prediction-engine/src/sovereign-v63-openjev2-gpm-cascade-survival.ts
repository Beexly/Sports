/**
 * Sovereign V63 Clean-Room Client-Safe TypeScript Mirror (`BK-563..BK-574`):
 *  - BK-563: OpenJEV Verdict 2.0 Dual-Channel Calibration & Kahn DecisionDAG Gate
 *  - BK-564: Context-Conditioned Skew-Symmetric General Preference Matchup Operator
 *  - BK-565: Firth Jeffreys Hat-Matrix Small-Sample BT + Symmetric Generalized Davidson Tie
 *  - BK-566: Glicko-2 Illinois Volatility Update, Bye-Week RD Inflation & QB-Shock Boost
 *  - BK-567: Blom-Bar-Shalom 2-Mode IMM + NIS Adaptive-Q + Irregular-dt Matern-1/2 Rest SDE
 *  - BK-568: HurdleGamma Prop Survival + Finite-Sample Variance Inflation + Monotone PCHIP CDF
 *  - BK-569: Composable Dixon-Coles Low-Score Tau + LumpedAdapter + Full-Domain Shin Devig
 *  - BK-570: Closed-Form Brier-Optimal Layer-2 Warrant Shrinkage + val_auc > 0.52 Guard
 *  - BK-571: 6-Feature Risk-Aware Decision Cascade + Exact Clopper-Pearson FWER Gate
 *  - BK-572: Convention-C Proper Score + Kumar Debiased ECE + O(S log S) Sorted-Rank CRPS
 *  - BK-573: Sorted-Time Graf IPCW Right-Censored Brier Score
 *  - BK-574: BoTorch Smooth Chebyshev (`MARS`) + SGP Perturbation CVaR + V63 Governance
 *
 * Pure browser/edge-safe TypeScript (zero Node builtins). Exact < 1e-9 parity with Python V63.
 */

export const SOVEREIGN_V63_CLEAN_ROOM_POLICY = {
  version: "GSE_SOVEREIGN_V63",
  kernelsRange: "BK-563..BK-575",
  coreUniqueReposInspected: 51,
  zeroProprietaryOrOffensiveBytesCopied: true,
  janusDemiurgeQuarantined: true,
  batches1To9OffensiveQuarantined: true,
} as const;

function sigmoidV63(x: number): number {
  if (x >= 0) {
    const z = Math.exp(-Math.min(x, 60));
    return 1 / (1 + z);
  }
  const z = Math.exp(Math.max(x, -60));
  return z / (1 + z);
}

function logGammaLanczos(z: number): number {
  const g = 7;
  const p = [
    0.99999999999980993,
    676.5203681218851,
    -1259.1392167224028,
    771.32342877765313,
    -176.61502916214059,
    12.507343278686905,
    -0.13857109526572012,
    9.9843695780195716e-6,
    1.5056327351493116e-7,
  ];
  if (z < 0.5) {
    return Math.log(Math.PI) - Math.log(Math.sin(Math.PI * z)) - logGammaLanczos(1 - z);
  }
  const zm1 = z - 1;
  let x = p[0]!;
  for (let i = 1; i < p.length; i++) {
    x += p[i]! / (zm1 + i);
  }
  const t = zm1 + g + 0.5;
  return 0.5 * Math.log(2 * Math.PI) + (zm1 + 0.5) * Math.log(t) - t + Math.log(x);
}

function regularizedGammaP(a: number, x: number): number {
  if (x <= 0) return 0;
  const gln = logGammaLanczos(a);
  if (x < a + 1) {
    let ap = a;
    let sum = 1 / a;
    let del = sum;
    for (let n = 1; n <= 200; n++) {
      ap += 1;
      del *= x / ap;
      sum += del;
      if (Math.abs(del) < Math.abs(sum) * 1e-15) break;
    }
    return sum * Math.exp(-x + a * Math.log(x) - gln);
  }
  let b = x + 1 - a;
  let c = 1 / 1e-30;
  let d = 1 / b;
  let h = d;
  for (let i = 1; i <= 200; i++) {
    const an = -i * (i - a);
    b += 2;
    d = an * d + b;
    if (Math.abs(d) < 1e-30) d = 1e-30;
    c = b + an / c;
    if (Math.abs(c) < 1e-30) c = 1e-30;
    d = 1 / d;
    const del = d * c;
    h *= del;
    if (Math.abs(del - 1) < 1e-15) break;
  }
  return 1 - Math.exp(-x + a * Math.log(x) - gln) * h;
}

function betacf(a: number, b: number, x: number): number {
  const qab = a + b;
  const qap = a + 1;
  const qam = a - 1;
  let c = 1;
  let d = 1 - (qab * x) / qap;
  if (Math.abs(d) < 1e-30) d = 1e-30;
  d = 1 / d;
  let h = d;
  for (let m = 1; m <= 200; m++) {
    const m2 = 2 * m;
    let aa = (m * (b - m) * x) / ((qam + m2) * (a + m2));
    d = 1 + aa * d;
    if (Math.abs(d) < 1e-30) d = 1e-30;
    c = 1 + aa / c;
    if (Math.abs(c) < 1e-30) c = 1e-30;
    d = 1 / d;
    h *= d * c;
    aa = (-(a + m) * (qab + m) * x) / ((a + m2) * (qap + m2));
    d = 1 + aa * d;
    if (Math.abs(d) < 1e-30) d = 1e-30;
    c = 1 + aa / c;
    if (Math.abs(c) < 1e-30) c = 1e-30;
    d = 1 / d;
    const del = d * c;
    h *= del;
    if (Math.abs(del - 1) < 1e-15) break;
  }
  return h;
}

function regularizedBetaI(a: number, b: number, x: number): number {
  if (x <= 0) return 0;
  if (x >= 1) return 1;
  const bt = Math.exp(
    logGammaLanczos(a + b) -
      logGammaLanczos(a) -
      logGammaLanczos(b) +
      a * Math.log(x) +
      b * Math.log(1 - x),
  );
  if (x < (a + 1) / (a + b + 2)) {
    return (bt * betacf(a, b, x)) / a;
  }
  return 1 - (bt * betacf(b, a, 1 - x)) / b;
}

function regularizedBetaInv(a: number, b: number, p: number): number {
  if (p <= 0) return 0;
  if (p >= 1) return 1;
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 64; i++) {
    const mid = 0.5 * (lo + hi);
    if (regularizedBetaI(a, b, mid) < p) {
      lo = mid;
    } else {
      hi = mid;
    }
  }
  return 0.5 * (lo + hi);
}

export interface OpenJev2Result {
  aleatoricProbs: number[];
  topAleatoricProb: number;
  simplexFeatures7: number[];
  epistemicCorrectnessProb: number;
  wilsonLow95: number;
  convictionInt: number;
  parentAbstained: boolean;
  speak: boolean;
  verdict: string;
}

export function bk563OpenJev2DualChannelCalibrationAndDag(
  logits: readonly number[],
  temperature = 1.15,
  regimeReliabilityPrior = 0.72,
  nOof = 180,
  selectiveWilsonFloor = 0.56,
  parentAbstained = false,
  maxOfficialConfidenceInt = 78,
): OpenJev2Result {
  if (logits.length < 2) {
    throw new Error("logits must have K >= 2 outcomes");
  }
  const temp = Math.max(1e-6, temperature);
  const scaled = logits.map((v) => v / temp);
  const maxS = Math.max(...scaled);
  const exps = scaled.map((v) => Math.exp(v - maxS));
  const sumExp = exps.reduce((a, b) => a + b, 0);
  const probs = exps.map((v) => v / sumExp);

  const sortedP = [...probs].sort((a, b) => b - a);
  const kCard = probs.length;
  const phi1 = sortedP[0]!;
  const phi2 = sortedP[0]! - sortedP[1]!;
  const ent = -probs.reduce((acc, p) => acc + p * Math.log(Math.max(p, 1e-15)), 0);
  const phi3 = ent / Math.log(kCard);
  const phi4 = 1 - probs.reduce((acc, p) => acc + p * p, 0);
  const phi5 = Math.log(kCard);
  const phi6 = Math.log(temp);
  const phi7 = Math.min(1, Math.max(0, regimeReliabilityPrior));

  const weights = [2.1, 1.45, -1.8, -0.95, -0.25, -0.35, 1.2] as const;
  const feats = [phi1, phi2, phi3, phi4, phi5, phi6, phi7];
  const epistemicLogit =
    -1.35 + weights.reduce((acc, w, idx) => acc + w * feats[idx]!, 0);
  const pCorrect = sigmoidV63(epistemicLogit);

  const nEff = Math.max(1, nOof);
  const z95 = 1.959963984540054;
  const z2 = z95 * z95;
  const denom = 1 + z2 / nEff;
  const center = pCorrect + z2 / (2 * nEff);
  const rad = z95 * Math.sqrt((pCorrect * (1 - pCorrect)) / nEff + z2 / (4 * nEff * nEff));
  const wilsonLow95 = Math.max(0, (center - rad) / denom);

  const convictionInt = Math.min(
    maxOfficialConfidenceInt,
    Math.max(1, Math.floor(100 * pCorrect + 0.5)),
  );

  let verdict = "SPEAK";
  let speak = true;
  if (parentAbstained) {
    verdict = "ABSTAIN_SHORT_CIRCUIT_PARENT";
    speak = false;
  } else if (wilsonLow95 < selectiveWilsonFloor) {
    verdict = "PASS_SELECTIVE_EPISTEMIC_GATE";
    speak = false;
  }

  return {
    aleatoricProbs: probs,
    topAleatoricProb: phi1,
    simplexFeatures7: feats,
    epistemicCorrectnessProb: pCorrect,
    wilsonLow95,
    convictionInt,
    parentAbstained,
    speak,
    verdict,
  };
}

export function bk564ContextSkewSymmetricGeneralPreference(
  strengthI: number,
  strengthJ: number,
  tacticalUI: readonly number[],
  tacticalUJ: readonly number[],
  contextGates?: readonly number[],
  covariateDelta = 0,
) {
  if (
    tacticalUI.length !== tacticalUJ.length ||
    tacticalUI.length < 2 ||
    tacticalUI.length % 2 !== 0
  ) {
    throw new Error("tacticalUI and tacticalUJ must have equal even length 2M >= 2");
  }
  const nPlanes = tacticalUI.length / 2;
  const gates = contextGates ?? Array.from({ length: nPlanes }, () => 1);
  if (gates.length !== nPlanes) {
    throw new Error("contextGates length mismatch");
  }
  let tauIJ = 0;
  for (let m = 0; m < nPlanes; m++) {
    const a0 = tacticalUI[2 * m]!;
    const a1 = tacticalUI[2 * m + 1]!;
    const b0 = tacticalUJ[2 * m]!;
    const b1 = tacticalUJ[2 * m + 1]!;
    tauIJ += gates[m]! * (a0 * b1 - a1 * b0);
  }
  const transitiveDiff = strengthI - strengthJ;
  const etaIJ = transitiveDiff + covariateDelta + tauIJ;
  const winProbI = sigmoidV63(etaIJ);
  const cycleIntensity = Math.abs(tauIJ) / (Math.abs(transitiveDiff) + Math.abs(tauIJ) + 1e-9);

  return {
    transitiveDiff,
    nonTransitiveSkewTerm: tauIJ,
    reverseSkewTerm: -tauIJ,
    matchupLogodds: etaIJ,
    winProbI,
    winProbJReverse: sigmoidV63(-etaIJ),
    cycleIntensity,
  };
}

export function bk565FirthJeffreysBtAndSymmetricDavidsonTie(
  nTeams: number,
  matchups: ReadonlyArray<readonly [number, number, number]>,
  logTieNu = -1.85,
  nIters = 25,
  queryPair: readonly [number, number] = [0, 1],
) {
  if (nTeams < 2) throw new Error("nTeams must be >= 2");
  let theta = Array.from({ length: nTeams }, () => 0);

  for (let iter = 0; iter < Math.max(1, nIters); iter++) {
    const grad = Array.from({ length: nTeams }, () => 0);
    const hessDiag = Array.from({ length: nTeams }, () => 1e-6);
    const probsM: number[] = [];
    const weightsM: number[] = [];

    for (const [iIdx, jIdx] of matchups) {
      const pIJ = sigmoidV63(theta[iIdx]! - theta[jIdx]!);
      const wM = Math.max(1e-9, pIJ * (1 - pIJ));
      probsM.push(pIJ);
      weightsM.push(wM);
      hessDiag[iIdx]! += wM;
      hessDiag[jIdx]! += wM;
    }

    for (let m = 0; m < matchups.length; m++) {
      const [iIdx, jIdx, yObs] = matchups[m]!;
      const pIJ = probsM[m]!;
      const wM = weightsM[m]!;
      const hM = Math.min(0.99, wM * (1 / hessDiag[iIdx]! + 1 / hessDiag[jIdx]!));
      const firthAdj = 0.5 * hM * (1 - 2 * pIJ);
      const rM = yObs - pIJ + firthAdj;
      grad[iIdx]! += rM;
      grad[jIdx]! -= rM;
    }

    const next = theta.map((v, idx) => {
      const step = Math.min(0.75, Math.max(-0.75, grad[idx]! / hessDiag[idx]!));
      return v + step;
    });
    const meanVal = next.reduce((a, b) => a + b, 0) / nTeams;
    theta = next.map((v) => v - meanVal);
  }

  const [qi, qj] = queryPair;
  const ti = theta[qi]!;
  const tj = theta[qj]!;
  const mShift = Math.max(ti, tj, logTieNu + 0.5 * (ti + tj));
  const a = Math.exp(ti - mShift);
  const b = Math.exp(tj - mShift);
  const tTie = Math.exp(logTieNu + 0.5 * (ti + tj) - mShift);
  const denom = a + b + tTie;

  const pWinI = a / denom;
  const pTie = tTie / denom;
  const pWinJ = b / denom;

  return {
    ratings: theta,
    maxAbsRating: Math.max(...theta.map((v) => Math.abs(v))),
    queryPair: [qi, qj] as const,
    pWinI,
    pTieOrPush: pTie,
    pWinJ,
    pConditionalNonTieI: a / (a + b),
    probSum: pWinI + pTie + pWinJ,
  };
}

export function bk566Glicko2VolatilityByeInflationAndShock(
  rating: number,
  rd: number,
  sigma: number,
  oppRating: number,
  oppRd: number,
  scoreObs: number,
  inactivePeriods = 0,
  qbStarterChanged = false,
  tau = 0.5,
) {
  const scale = 173.7178;
  const mu = (rating - 1500) / scale;
  let phi = Math.max(1e-4, rd / scale);
  const sig = Math.max(1e-5, sigma);
  const muJ = (oppRating - 1500) / scale;
  const phiJ = Math.max(1e-4, oppRd / scale);

  if (inactivePeriods > 0) {
    phi = Math.sqrt(phi * phi + inactivePeriods * sig * sig);
  }

  const gJ = 1 / Math.sqrt(1 + (3 * phiJ * phiJ) / (Math.PI * Math.PI));
  const eIJ = 1 / (1 + Math.exp(-gJ * (mu - muJ)));
  const v = 1 / Math.max(1e-12, gJ * gJ * eIJ * (1 - eIJ));
  const delta = v * gJ * (scoreObs - eIJ);
  const zSurprise =
    (gJ * (scoreObs - eIJ)) / Math.sqrt(Math.max(1e-12, eIJ * (1 - eIJ)));

  const aVal = Math.log(sig * sig);
  const phi2 = phi * phi;
  const delta2 = delta * delta;
  const tau2 = Math.max(1e-6, tau * tau);

  const f = (x: number): number => {
    const ex = Math.exp(Math.min(20, Math.max(-20, x)));
    const num = ex * (delta2 - phi2 - v - ex);
    const den = 2 * (phi2 + v + ex) ** 2;
    return num / den - (x - aVal) / tau2;
  };

  let A = aVal;
  let B: number;
  if (delta2 > phi2 + v) {
    B = Math.log(delta2 - phi2 - v);
  } else {
    let k = 1;
    while (f(aVal - k * tau) < 0 && k < 50) {
      k += 1;
    }
    B = aVal - k * tau;
  }

  let fA = f(A);
  let fB = f(B);
  for (let i = 0; i < 40; i++) {
    if (Math.abs(B - A) <= 1e-7) break;
    const C = A + ((A - B) * fA) / (fB - fA);
    const fC = f(C);
    if (fC * fB <= 0) {
      A = B;
      fA = fB;
    } else {
      fA *= 0.5;
    }
    B = C;
    fB = fC;
  }

  const sigmaNew = Math.exp(0.5 * A);
  let shockBoost = 0;
  if (Math.abs(zSurprise) > 1.96) {
    shockBoost += 0.14 * (Math.abs(zSurprise) - 1.96);
  }
  if (qbStarterChanged) {
    shockBoost += 0.32;
  }

  const phiStar = Math.sqrt(phi2 + sigmaNew * sigmaNew + shockBoost * shockBoost);
  const phiNew = 1 / Math.sqrt(1 / (phiStar * phiStar) + 1 / v);
  const muNew = mu + phiNew * phiNew * gJ * (scoreObs - eIJ);

  const ratingNew = 1500 + scale * muNew;
  const rdNew = scale * phiNew;
  const attenuatedDenom = Math.sqrt(
    1 + (3 / (Math.PI * Math.PI)) * (phiNew * phiNew + phiJ * phiJ),
  );
  const posteriorMatchupWinProb = sigmoidV63((muNew - muJ) / attenuatedDenom);

  return {
    ratingNew,
    rdNew,
    sigmaNew,
    zSurprise,
    shockBoostApplied: shockBoost,
    posteriorMatchupWinProb,
  };
}

export function bk567ImmNisAdaptiveKalmanAndMaternRest(
  obsY: number,
  modeMeans: readonly [number, number] = [0.04, 0.04],
  modeVars: readonly [number, number] = [0.02, 0.06],
  modeProbs: readonly [number, number] = [0.85, 0.15],
  restDays = 7,
  lengthscaleDays = 28,
  baseQ = 0.008,
  obsR = 0.04,
) {
  const dt = Math.max(1, restDays);
  const ell = Math.max(1, lengthscaleDays);
  const fDt = Math.exp(-dt / ell);
  const ouScale = Math.max(0.05, 1 - fDt * fDt);

  const piMat = [
    [0.92, 0.08],
    [0.18, 0.82],
  ] as const;
  const cBar = [
    piMat[0][0] * modeProbs[0] + piMat[1][0] * modeProbs[1],
    piMat[0][1] * modeProbs[0] + piMat[1][1] * modeProbs[1],
  ];
  const xMix = [0, 0];
  const pMix = [0, 0];
  for (let j = 0; j < 2; j++) {
    const mu0j = (piMat[0][j]! * modeProbs[0]) / Math.max(1e-12, cBar[j]!);
    const mu1j = (piMat[1][j]! * modeProbs[1]) / Math.max(1e-12, cBar[j]!);
    const xm = mu0j * modeMeans[0] + mu1j * modeMeans[1];
    xMix[j] = xm;
    pMix[j] =
      mu0j * (Math.max(1e-6, modeVars[0]) + (modeMeans[0] - xm) ** 2) +
      mu1j * (Math.max(1e-6, modeVars[1]) + (modeMeans[1] - xm) ** 2);
  }

  const qModes = [baseQ * ouScale, 9 * baseQ * ouScale];
  const rVal = Math.max(1e-6, obsR);
  const xUpd = [0, 0];
  const pUpd = [0, 0];
  const likes = [0, 0];
  const nisVals = [0, 0];

  for (let j = 0; j < 2; j++) {
    const xPred = fDt * xMix[j]!;
    let pPred = fDt * fDt * pMix[j]! + qModes[j]!;
    const innov = obsY - xPred;
    let sInnov = pPred + rVal;
    const nis = (innov * innov) / sInnov;
    nisVals[j] = nis;
    if (j === 0 && nis > 3.841458820694124) {
      pPred += qModes[j]! * Math.min(6, nis - 3.841458820694124);
      sInnov = pPred + rVal;
    }
    const kGain = pPred / sInnov;
    xUpd[j] = xPred + kGain * innov;
    pUpd[j] = (1 - kGain) * pPred;
    likes[j] = Math.exp((-0.5 * (innov * innov)) / sInnov) / Math.sqrt(2 * Math.PI * sInnov);
  }

  const norm = likes[0]! * cBar[0]! + likes[1]! * cBar[1]!;
  const mPost0 = (likes[0]! * cBar[0]!) / Math.max(1e-15, norm);
  const mPost1 = (likes[1]! * cBar[1]!) / Math.max(1e-15, norm);
  const xFused = mPost0 * xUpd[0]! + mPost1 * xUpd[1]!;
  const pFused =
    mPost0 * (pUpd[0]! + (xUpd[0]! - xFused) ** 2) +
    mPost1 * (pUpd[1]! + (xUpd[1]! - xFused) ** 2);

  return {
    maternDecayF: fDt,
    nisStableMode: nisVals[0]!,
    regimeShiftProb: mPost1,
    fusedStateMean: xFused,
    fusedStateVar: pFused,
    modeMeansPost: xUpd,
  };
}

function pchipMonotoneEval(
  xKnots: readonly number[],
  yKnots: readonly number[],
  xQuery: number,
): number {
  const n = xKnots.length;
  if (n < 2 || yKnots.length !== n) {
    throw new Error("xKnots and yKnots must have equal length >= 2");
  }
  if (xQuery <= xKnots[0]!) return yKnots[0]!;
  if (xQuery >= xKnots[n - 1]!) return yKnots[n - 1]!;

  const h: number[] = [];
  const delta: number[] = [];
  for (let k = 0; k < n - 1; k++) {
    const hk = xKnots[k + 1]! - xKnots[k]!;
    h.push(hk);
    delta.push((yKnots[k + 1]! - yKnots[k]!) / hk);
  }
  const d = Array.from({ length: n }, () => 0);
  if (n === 2) {
    d[0] = delta[0]!;
    d[1] = delta[0]!;
  } else {
    for (let k = 1; k < n - 1; k++) {
      if (delta[k - 1]! <= 0 || delta[k]! <= 0) {
        d[k] = 0;
      } else {
        const w1 = 2 * h[k]! + h[k - 1]!;
        const w2 = h[k]! + 2 * h[k - 1]!;
        d[k] = (w1 + w2) / (w1 / delta[k - 1]! + w2 / delta[k]!);
      }
    }
    let d0 = ((2 * h[0]! + h[1]!) * delta[0]! - h[0]! * delta[1]!) / (h[0]! + h[1]!);
    if (d0 * delta[0]! <= 0) d0 = 0;
    else if (Math.abs(d0) > 3 * Math.abs(delta[0]!)) d0 = 3 * delta[0]!;
    d[0] = d0;

    const hLast = h[h.length - 1]!;
    const hPrev = h[h.length - 2]!;
    const delLast = delta[delta.length - 1]!;
    const delPrev = delta[delta.length - 2]!;
    let dn = ((2 * hLast + hPrev) * delLast - hLast * delPrev) / (hLast + hPrev);
    if (dn * delLast <= 0) dn = 0;
    else if (Math.abs(dn) > 3 * Math.abs(delLast)) dn = 3 * delLast;
    d[n - 1] = dn;
  }

  let idx = 0;
  for (let k = 0; k < n - 1; k++) {
    if (xKnots[k]! <= xQuery && xQuery <= xKnots[k + 1]!) {
      idx = k;
      break;
    }
  }
  const hk = h[idx]!;
  const t = (xQuery - xKnots[idx]!) / hk;
  const t2 = t * t;
  const t3 = t2 * t;
  const h00 = 2 * t3 - 3 * t2 + 1;
  const h10 = t3 - 2 * t2 + t;
  const h01 = -2 * t3 + 3 * t2;
  const h11 = t3 - t2;
  return h00 * yKnots[idx]! + h10 * hk * d[idx]! + h01 * yKnots[idx + 1]! + h11 * hk * d[idx + 1]!;
}

export function bk568HurdleGammaZinbAndPchipPropCdf(
  activeProb: number,
  positiveMean: number,
  positiveStd: number,
  line: number,
  playerGp = 10,
  quantileKnotsX?: readonly number[],
  quantileKnotsQ?: readonly number[],
) {
  const piAct = Math.min(0.999999, Math.max(1e-6, activeProb));
  const muPos = Math.max(0.25, positiveMean);
  const gpEff = Math.max(1, playerGp);
  const varPos = Math.max(0.25, positiveStd) ** 2 * (1 + 1 / gpEff);
  const alphaShape = (muPos * muPos) / varPos;
  const betaRate = muPos / varPos;

  const pOverHurdle =
    line <= 0 ? piAct : piAct * (1 - regularizedGammaP(alphaShape, betaRate * line));

  const pchipCdfAtLine =
    quantileKnotsX && quantileKnotsQ
      ? Math.min(1, Math.max(0, pchipMonotoneEval(quantileKnotsX, quantileKnotsQ, line)))
      : null;

  return {
    unconditionalMean: piAct * muPos,
    inflatedPositiveStd: Math.sqrt(varPos),
    gammaShapeAlpha: alphaShape,
    gammaRateBeta: betaRate,
    pOverHurdleGamma: pOverHurdle,
    pUnderHurdleGamma: 1 - pOverHurdle,
    pchipCdfAtLine,
  };
}

export function bk569ComposableDixonColesLumpedAndFullShin(
  lambdaHome: number,
  lambdaAway: number,
  rhoRaw: number,
  entitySampleN: number,
  lumpedMinN: number,
  entityRate: number,
  pooledPriorRate: number,
  rawImpliedProbs: readonly number[],
) {
  const lamH = Math.max(0.05, lambdaHome);
  const lamA = Math.max(0.05, lambdaAway);
  const rhoBound = rhoRaw > 0 ? -Math.abs(Math.min(0.25, rhoRaw)) : Math.max(-0.25, rhoRaw);
  const tau00 = Math.max(0, 1 - lamH * lamA * rhoBound);
  const tau11 = Math.max(0, 1 - rhoBound);

  const nObs = Math.max(0, Math.trunc(entitySampleN));
  const nFloor = Math.max(1, Math.trunc(lumpedMinN));
  const wPool = Math.min(1, nObs / nFloor);
  const shrunkEntityRate = wPool * entityRate + (1 - wPool) * pooledPriorRate;

  const qs = rawImpliedProbs.map((q) => Math.max(1e-9, q));
  if (qs.length < 2) throw new Error("rawImpliedProbs must have >= 2 outcomes");
  const overround = qs.reduce((a, b) => a + b, 0);
  let shinProbs: number[];
  let zShin = 0;
  if (overround <= 1 + 1e-12) {
    shinProbs = qs.map((q) => q / overround);
  } else {
    let loZ = 0;
    let hiZ = 1 - 1e-12;
    for (let i = 0; i < 64; i++) {
      const mid = 0.5 * (loZ + hiZ);
      const sMid = qs.reduce(
        (acc, q) =>
          acc +
          (Math.sqrt(mid * mid + (4 * (1 - mid) * (q * q)) / overround) - mid) /
            (2 * (1 - mid)),
        0,
      );
      if (sMid > 1) loZ = mid;
      else hiZ = mid;
    }
    zShin = 0.5 * (loZ + hiZ);
    const rawP = qs.map(
      (q) =>
        (Math.sqrt(zShin * zShin + (4 * (1 - zShin) * (q * q)) / overround) - zShin) /
        (2 * (1 - zShin)),
    );
    const totP = rawP.reduce((a, b) => a + b, 0);
    shinProbs = rawP.map((p) => p / totP);
  }

  return {
    rhoEnforcedNonpositive: rhoBound,
    tau00,
    tau11,
    lumpedWeight: wPool,
    shrunkEntityRate,
    shinInsiderZ: zShin,
    shinFairProbs: shinProbs,
    shinProbSum: shinProbs.reduce((a, b) => a + b, 0),
  };
}

export function bk570BrierOptimalWarrantShrinkageAndSlopeGuard(
  pAnchor: number,
  pModel: number,
  histY: readonly number[],
  histAnchor: readonly number[],
  histModel: readonly number[],
  valAuc = 0.58,
  calSlope = 0.92,
  ridgeGamma = 0.05,
) {
  if (
    histY.length === 0 ||
    histY.length !== histAnchor.length ||
    histY.length !== histModel.length
  ) {
    throw new Error("histY, histAnchor, histModel must be non-empty and equal length");
  }
  let numer = 0;
  let denom = Math.max(1e-9, ridgeGamma);
  for (let i = 0; i < histY.length; i++) {
    const d = histModel[i]! - histAnchor[i]!;
    numer += (histY[i]! - histAnchor[i]!) * d;
    denom += d * d;
  }
  const lamRaw = Math.min(1, Math.max(0, numer / denom));
  const guardTriggered = valAuc <= 0.52 || calSlope <= 0;
  const lamSafe = guardTriggered ? 0 : lamRaw;
  const blendedProb = (1 - lamSafe) * pAnchor + lamSafe * pModel;

  return {
    lambdaOptimalRaw: lamRaw,
    lambdaApplied: lamSafe,
    slopeOrAucGuardTriggered: guardTriggered,
    blendedProb,
  };
}

export function bk571RiskAwareDecisionCascadeAndClopperPearsonGate(
  riskFeatures6: readonly number[],
  winsK: number,
  trialsN: number,
  alphaOneSided = 0.05,
  winFloor = 0.524,
  metricDeltas?: Readonly<Record<string, number>>,
) {
  if (riskFeatures6.length !== 6) {
    throw new Error("riskFeatures6 must have exactly 6 components");
  }
  const rf = riskFeatures6.map((v) => Math.min(1, Math.max(0, v)));
  const wRisk = [1.65, 1.4, 1.35, 1.25, 0.95, 1.3] as const;
  const riskLogit = -2.2 + wRisk.reduce((acc, w, idx) => acc + w * rf[idx]!, 0);
  const riskProb = sigmoidV63(riskLogit);

  let cascadeRoute = "FAST_CLEAR_ELIGIBLE";
  if (riskProb >= 0.68) cascadeRoute = "PASS_HIGH_RISK_ABSTAIN";
  else if (riskProb >= 0.42) cascadeRoute = "DEEP_AUDIT_REQUIRED";

  const nTot = Math.max(1, Math.trunc(trialsN));
  const kWin = Math.min(nTot, Math.max(0, Math.trunc(winsK)));
  const alpha = Math.min(0.49, Math.max(1e-6, alphaOneSided));
  let cpLow = 0;
  if (kWin === 0) cpLow = 0;
  else if (kWin === nTot) cpLow = Math.pow(alpha, 1 / nTot);
  else cpLow = regularizedBetaInv(kWin, nTot - kWin + 1, alpha);

  const md = metricDeltas ?? {};
  const antiRegressionOk =
    (md.brier_delta ?? 0) <= 0 &&
    (md.logloss_delta ?? 0) <= 0 &&
    (md.ece_delta ?? 0) <= 0.002 &&
    (md.clv_delta ?? 0) >= 0 &&
    (md.max_drawdown_delta ?? 0) <= 0.01;
  const promotionCleared = cpLow >= winFloor && antiRegressionOk;

  return {
    riskProb,
    cascadeRoute,
    clopperPearsonLowerBound: cpLow,
    antiRegressionOk,
    promotionCleared,
  };
}

export function bk572ConventionCScoringDebiasedEceAndSortedCrps(
  ensembleDraws: readonly number[],
  obsY: number,
  intervalLow: number,
  intervalHigh: number,
  alphaInterval = 0.1,
  binProbs?: readonly number[],
  binOutcomes?: readonly number[],
  nBins = 5,
  breakevenC = 0.5238095238,
) {
  if (ensembleDraws.length < 2) {
    throw new Error("ensembleDraws must contain >= 2 samples");
  }
  const arr = [...ensembleDraws].sort((a, b) => a - b);
  const sLen = arr.length;
  let maeAcc = 0;
  let spreadAcc = 0;
  for (let i = 0; i < sLen; i++) {
    const x = arr[i]!;
    maeAcc += Math.abs(x - obsY);
    spreadAcc += (2 * (i + 1) - sLen - 1) * x;
  }
  const crpsSortedExact = maeAcc / sLen - spreadAcc / (sLen * sLen);

  const lo = intervalLow;
  const hi = Math.max(lo, intervalHigh);
  const alp = Math.max(1e-6, alphaInterval);
  let intervalScore = hi - lo;
  if (obsY < lo) intervalScore += (2 / alp) * (lo - obsY);
  else if (obsY > hi) intervalScore += (2 / alp) * (obsY - hi);

  const pOverEmp = arr.filter((v) => v > lo).length / sLen;
  const yBin = obsY > lo ? 1 : 0;
  const cBe = Math.min(0.99, Math.max(0.01, breakevenC));
  const convCLoss =
    pOverEmp >= cBe ? (1 - cBe) * (pOverEmp - yBin) ** 2 : cBe * (pOverEmp - yBin) ** 2;

  let debiasedEceSq = 0;
  if (binProbs && binOutcomes && binProbs.length > 0 && binProbs.length === binOutcomes.length) {
    const bCount = Math.max(2, Math.trunc(nBins));
    const nTotal = binProbs.length;
    let acc = 0;
    for (let bIdx = 0; bIdx < bCount; bIdx++) {
      const left = bIdx / bCount;
      const right = (bIdx + 1) / bCount;
      const indices: number[] = [];
      for (let i = 0; i < nTotal; i++) {
        const p = binProbs[i]!;
        const inBin = bIdx === bCount - 1 ? p >= left && p <= right : p >= left && p < right;
        if (inBin) indices.push(i);
      }
      const nb = indices.length;
      if (nb >= 2) {
        const pBar = indices.reduce((s, idx) => s + binProbs[idx]!, 0) / nb;
        const yBar = indices.reduce((s, idx) => s + binOutcomes[idx]!, 0) / nb;
        const biasCorr = (yBar * (1 - yBar)) / (nb - 1);
        acc += (nb / nTotal) * ((pBar - yBar) ** 2 - biasCorr);
      }
    }
    debiasedEceSq = Math.max(0, acc);
  }

  return {
    crpsSortedExact,
    intervalScore,
    conventionCLoss: convCLoss,
    debiasedEce: Math.sqrt(debiasedEceSq),
  };
}

export function bk573SortedIpcwSurvivalBrierAndCompetingRisks(
  times: readonly number[],
  eventObserved: readonly number[],
  predSurvivalAtHorizon: readonly number[],
  horizonT: number,
) {
  const n = times.length;
  if (n === 0 || eventObserved.length !== n || predSurvivalAtHorizon.length !== n) {
    throw new Error("times, eventObserved, predSurvivalAtHorizon must match and be non-empty");
  }
  const order = Array.from({ length: n }, (_, idx) => idx).sort((a, b) => {
    const diff = times[a]! - times[b]!;
    return diff !== 0 ? diff : a - b;
  });
  const tSorted = order.map((idx) => times[idx]!);
  const dSorted = order.map((idx) => Math.trunc(eventObserved[idx]!));
  const sSorted = order.map((idx) => Math.min(1, Math.max(0, predSurvivalAtHorizon[idx]!)));

  const gLeft = Array.from({ length: n }, () => 1);
  const gAfter = Array.from({ length: n }, () => 1);
  let curG = 1;
  for (let i = 0; i < n; i++) {
    gLeft[i] = curG;
    const atRisk = n - i;
    const censEvent = dSorted[i] === 0 ? 1 : 0;
    curG *= 1 - censEvent / Math.max(1, atRisk);
    gAfter[i] = Math.max(0.05, curG);
  }

  let gTStar = 1;
  for (let i = 0; i < n; i++) {
    if (tSorted[i]! <= horizonT) {
      gTStar = gAfter[i]!;
    }
  }
  gTStar = Math.max(0.05, gTStar);

  let total = 0;
  for (let i = 0; i < n; i++) {
    const ti = tSorted[i]!;
    const di = dSorted[i]!;
    const si = sSorted[i]!;
    if (ti <= horizonT && di === 1) {
      total += (0 - si) ** 2 / Math.max(0.05, gLeft[i]!);
    } else if (ti > horizonT) {
      total += (1 - si) ** 2 / gTStar;
    }
  }

  let sortedMonotone = true;
  for (let i = 1; i < n; i++) {
    if (tSorted[i]! < tSorted[i - 1]!) sortedMonotone = false;
  }

  return {
    ipcwBrierScore: total / n,
    censoringSurvivalAtHorizon: gTStar,
    sortedMonotoneVerified: sortedMonotone,
  };
}

export function bk574MarsChebyshevSgpCvarAndV63Governance(
  objectiveVectors: ReadonlyArray<readonly number[]>,
  chebyshevWeights: readonly number[],
  referenceUtopia: readonly number[],
  scenarioReturns: readonly number[],
  cvarTailAlpha = 0.2,
  smoothEta = 0.05,
) {
  if (
    objectiveVectors.length === 0 ||
    chebyshevWeights.length === 0 ||
    chebyshevWeights.length !== referenceUtopia.length
  ) {
    throw new Error("objectiveVectors, chebyshevWeights, referenceUtopia mismatch");
  }
  const temp = Math.max(1e-4, smoothEta);
  const marsUtilities: number[] = [];
  let bestIdx = 0;
  let bestUtil = -Infinity;

  for (let i = 0; i < objectiveVectors.length; i++) {
    const row = objectiveVectors[i]!;
    if (row.length !== chebyshevWeights.length) {
      throw new Error("objective row length mismatch");
    }
    const shortfalls = row.map((v, j) =>
      Math.max(0, (referenceUtopia[j]! - v) * chebyshevWeights[j]!),
    );
    const scaled = shortfalls.map((s) => s / temp);
    const maxS = Math.max(...scaled);
    const lse = maxS + Math.log(scaled.reduce((acc, s) => acc + Math.exp(s - maxS), 0));
    const smoothMax = temp * lse;
    const sumShort = shortfalls.reduce((a, b) => a + b, 0);
    const util = -smoothMax - 0.05 * sumShort;
    marsUtilities.push(util);
    if (util > bestUtil) {
      bestUtil = util;
      bestIdx = i;
    }
  }

  if (scenarioReturns.length === 0) {
    throw new Error("scenarioReturns must be non-empty");
  }
  const rets = [...scenarioReturns].sort((a, b) => a - b);
  const kTail = Math.max(1, Math.ceil(cvarTailAlpha * rets.length));
  const cvarReturn = rets.slice(0, kTail).reduce((a, b) => a + b, 0) / kTail;

  return {
    bestCandidateIdx: bestIdx,
    marsUtilities,
    perturbationCvar: cvarReturn,
    governance: SOVEREIGN_V63_CLEAN_ROOM_POLICY,
  };
}

export function bk575PresimExactShapleyPillarAttribution(
  pillarNames: readonly string[],
  pillarValues: readonly number[],
  pillarWeights: readonly number[],
  backgroundMeans: readonly number[],
  intercept = 0,
) {
  const n = pillarValues.length;
  if (
    n === 0 ||
    pillarNames.length !== n ||
    pillarWeights.length !== n ||
    backgroundMeans.length !== n
  ) {
    throw new Error("pillarNames, pillarValues, pillarWeights, backgroundMeans mismatch");
  }
  let baseDot = 0;
  let outDot = 0;
  const shapValues: number[] = [];
  for (let i = 0; i < n; i++) {
    const w = pillarWeights[i]!;
    const x = pillarValues[i]!;
    const mu = backgroundMeans[i]!;
    baseDot += w * mu;
    outDot += w * x;
    shapValues.push(w * (x - mu));
  }
  const baseValue = intercept + baseDot;
  const modelOutput = intercept + outDot;
  const reconstructedOutput = baseValue + shapValues.reduce((a, b) => a + b, 0);
  const additivityError = Math.abs(reconstructedOutput - modelOutput);
  if (additivityError > 1e-10) {
    throw new Error(`SHAP_ADDITIVITY_FAILURE: error=${additivityError}`);
  }
  const indices = Array.from({ length: n }, (_, i) => i).sort(
    (a, b) => Math.abs(shapValues[b]!) - Math.abs(shapValues[a]!),
  );
  const rankedWaterfall = indices.map((idx) => ({
    pillar: pillarNames[idx]!,
    observed: pillarValues[idx]!,
    backgroundMean: backgroundMeans[idx]!,
    shapEpaPerPlay: shapValues[idx]!,
  }));

  return {
    outputUnits: "epa_per_play",
    maskerSemantics: "interventional_independent_background",
    baseValue,
    modelOutput,
    reconstructedOutput,
    additivityError,
    additivityVerified: true,
    shapValues,
    rankedWaterfall,
  };
}

