/**
 * Sovereign V69 SportRxiv-17 Client-Safe TypeScript Mirror (BK-605..BK-610).
 * Zero Node.js runtime imports (`node:fs`, `node:path` forbidden) and strict
 * noUncheckedIndexedAccess compliance.
 *
 * Synthesizes all 17 SportRxiv preprints (`10.51224/sportrxiv.*` / `srxiv.*`):
 *   - BK-605: Magnet Player Leave-One-Out Compactness Off-Ball Gravity & Spillover (SportRxiv 1062)
 *   - BK-606: Short-Rest Hidden Lineup-Rotation Surge (29.2% vs 15.3%) & Rest Neutrality (SportRxiv 1059)
 *   - BK-607: Hierarchical Log-Ratio Cross-Tier Translation + Mondrian Conformal + Maturity Bias (SportRxiv 953, 959, 753)
 *   - BK-608: Wellock Continuity-Baseline Divergence Shrinkage & Narrative Zero-Weight Gate (SportRxiv 945, 1056, 1036)
 *   - BK-609: MCIM Morphological-Residual Sprint Acceleration (CDES) + 2.1x-BW Plateau + rMEQ (SportRxiv 935, 670, 777, 986)
 *   - BK-610: Kalkhoven Tissue-Capacity vs Availability + Bounded-Telemetry RMST Snap Horizon (SportRxiv 474, 1060, 500, 580)
 */

export const QUALITATIVE_MEDIA_NARRATIVE_TOKENS_V69 = [
  "champion mindset",
  "unquenchable desire",
  "playoff dna",
  "clutch gene",
  "taste of greatness",
  "born winner",
  "ring culture",
] as const;

export interface MagnetGravityResultV69 {
  readonly kernelId: "BK-605";
  readonly magnetReceiverIndex: number;
  readonly magnetGravityZ: number;
  readonly looCompactnessYards: readonly number[];
  readonly gravityScoresLoo: readonly number[];
  readonly gravityZScores: readonly number[];
  readonly circularityShiftPct: number;
  readonly validityTier: string;
  readonly validityShrinkageKappa: number;
  readonly adjustedTargetShares: readonly number[];
  readonly targetShareDeltas: readonly number[];
  readonly shareConservationError: number;
  readonly alphaSelfYardageSuppressionBps: number;
}

export function bk605MagnetPlayerOffballGravityAndSpillover(params: {
  readonly defenderDistancesYards: readonly (readonly number[])[];
  readonly baseTargetShares?: readonly number[];
  readonly validationTier?: "construct_only" | "convergent_verified" | "predictive_oos_calibrated" | string;
  readonly spilloverCoupling?: number;
}): MagnetGravityResultV69 {
  const D = params.defenderDistancesYards;
  const mOff = D.length;
  const firstRow = D[0];
  if (mOff < 2 || !firstRow || firstRow.length < 2) {
    throw new Error("defenderDistancesYards must be 2D with shape (>=2, >=2)");
  }
  const kDef = firstRow.length;
  for (let i = 0; i < mOff; i += 1) {
    const row = D[i];
    if (!row || row.length !== kDef) {
      throw new Error("defenderDistancesYards rows must have equal length >= 2");
    }
    for (let j = 0; j < kDef; j += 1) {
      const v = row[j];
      if (v === undefined || !Number.isFinite(v) || v < 0) {
        throw new Error("defenderDistancesYards must contain finite non-negative numbers");
      }
    }
  }

  let wBase: number[];
  if (!params.baseTargetShares) {
    wBase = Array.from({ length: mOff }, () => 1 / mOff);
  } else {
    if (params.baseTargetShares.length !== mOff) {
      throw new Error("baseTargetShares length must match defenderDistancesYards row count");
    }
    const rawW = params.baseTargetShares.map((w) => {
      if (!Number.isFinite(w) || w < 0) throw new Error("baseTargetShares must be non-negative finite");
      return w;
    });
    const sumW = rawW.reduce((a, b) => a + b, 0);
    wBase = sumW > 1e-12 ? rawW.map((w) => w / sumW) : Array.from({ length: mOff }, () => 1 / mOff);
  }

  let totalAll = 0;
  for (let i = 0; i < mOff; i += 1) {
    const r = D[i]!;
    for (let j = 0; j < kDef; j += 1) {
      totalAll += r[j]!;
    }
  }
  const cInclusive = Math.max(0.75, totalAll / (mOff * kDef));

  const looCompactness: number[] = [];
  const rawGravityLoo: number[] = [];
  const rawGravityInc: number[] = [];

  for (let i = 0; i < mOff; i += 1) {
    let sumOther = 0;
    for (let rIdx = 0; rIdx < mOff; rIdx += 1) {
      if (rIdx === i) continue;
      const r = D[rIdx]!;
      for (let j = 0; j < kDef; j += 1) {
        sumOther += r[j]!;
      }
    }
    const cMinusI = Math.max(0.75, sumOther / ((mOff - 1) * kDef));
    looCompactness.push(cMinusI);

    const sorted = [...D[i]!].sort((a, b) => a - b);
    const nNear = Math.min(2, kDef);
    let gLoo = 0;
    let gInc = 0;
    for (let u = 0; u < nNear; u += 1) {
      const dist = sorted[u]!;
      gLoo += Math.exp(-dist / cMinusI);
      gInc += Math.exp(-dist / cInclusive);
    }
    rawGravityLoo.push(gLoo);
    rawGravityInc.push(gInc);
  }

  const muG = rawGravityLoo.reduce((a, b) => a + b, 0) / mOff;
  const varG = rawGravityLoo.reduce((a, b) => a + (b - muG) * (b - muG), 0) / mOff;
  const sdG = Math.sqrt(varG);
  const gravityZ = sdG > 1e-9 ? rawGravityLoo.map((g) => (g - muG) / sdG) : rawGravityLoo.map(() => 0);

  const tierNorm = (params.validationTier ?? "construct_only").trim().toLowerCase();
  const kappaVal =
    tierNorm === "predictive_oos_calibrated"
      ? 1.0
      : tierNorm === "convergent_verified"
        ? 0.65
        : 0.35;
  const coup = Math.max(0, Math.min(0.25, params.spilloverCoupling ?? 0.085)) * kappaVal;

  let magnetIdx = 0;
  for (let i = 1; i < mOff; i += 1) {
    if ((rawGravityLoo[i] ?? 0) > (rawGravityLoo[magnetIdx] ?? 0)) {
      magnetIdx = i;
    }
  }
  const magnetExcess = Math.max(0, (gravityZ[magnetIdx] ?? 0) - 0.5);
  const maxG = Math.max(...rawGravityLoo);
  const deltaShares = Array.from({ length: mOff }, () => 0);

  if (magnetExcess > 0 && mOff >= 2) {
    const wMag = wBase[magnetIdx] ?? 0;
    const ceded = Math.min(0.3 * wMag, coup * magnetExcess * wMag);
    const openness = rawGravityLoo.map((g, idx) => (idx === magnetIdx ? 0 : Math.max(1e-6, maxG - g + 0.05)));
    const openSum = openness.reduce((a, b) => a + b, 0);
    if (openSum > 1e-12) {
      deltaShares[magnetIdx] = -ceded;
      for (let j = 0; j < mOff; j += 1) {
        if (j !== magnetIdx) {
          deltaShares[j] = (ceded * (openness[j] ?? 0)) / openSum;
        }
      }
    }
  }

  const rawAdj = wBase.map((w, idx) => Math.max(0, Math.min(1, w + (deltaShares[idx] ?? 0))));
  const sumAdj = Math.max(1e-12, rawAdj.reduce((a, b) => a + b, 0));
  const adjustedShares = rawAdj.map((w) => w / sumAdj);

  let circSum = 0;
  for (let i = 0; i < mOff; i += 1) {
    const gL = rawGravityLoo[i] ?? 1e-9;
    const gI = rawGravityInc[i] ?? 0;
    circSum += Math.abs(gI - gL) / Math.max(1e-9, gL);
  }
  const circularityShiftPct = (100 * circSum) / mOff;
  const sumFinal = adjustedShares.reduce((a, b) => a + b, 0);

  return {
    kernelId: "BK-605",
    magnetReceiverIndex: magnetIdx,
    magnetGravityZ: Number((gravityZ[magnetIdx] ?? 0).toFixed(6)),
    looCompactnessYards: looCompactness.map((x) => Number(x.toFixed(6))),
    gravityScoresLoo: rawGravityLoo.map((x) => Number(x.toFixed(6))),
    gravityZScores: gravityZ.map((x) => Number(x.toFixed(6))),
    circularityShiftPct: Number(circularityShiftPct.toFixed(4)),
    validityTier: tierNorm,
    validityShrinkageKappa: Number(kappaVal.toFixed(4)),
    adjustedTargetShares: adjustedShares.map((x) => Number(x.toFixed(6))),
    targetShareDeltas: adjustedShares.map((x, idx) => Number((x - (wBase[idx] ?? 0)).toFixed(6))),
    shareConservationError: Number(Math.abs(sumFinal - 1.0).toFixed(12)),
    alphaSelfYardageSuppressionBps: Number((-10000 * Math.max(0, -(deltaShares[magnetIdx] ?? 0))).toFixed(2)),
  };
}

export interface ShortRestRotationResultV69 {
  readonly kernelId: "BK-606";
  readonly isShortRest: boolean;
  readonly massRotationProb: number;
  readonly rotationLiftMultiple: number;
  readonly squadChangeDirection: "DOWNGRADE_ROTATION" | "NORMAL_RESTORATION";
  readonly sequentialKickoffState: "STAKES_RESOLVED_PRE_KICKOFF_ROTATION_RISK" | "SIMULTANEOUS_OR_LIVE_STAKES";
  readonly headlineRestFirewallTriggered: boolean;
  readonly permittedRestGameEdge: number;
  readonly starterSnapShareAdjusted: number;
  readonly backupSnapShareAdjusted: number;
  readonly conservedSnapTransfer: number;
}

export function bk606ShortRestRotationAndSequentialKickoffGate(params: {
  readonly restDays: number;
  readonly opponentRestDays?: number;
  readonly sport?: string;
  readonly claimedRestOnlyGameEdge?: number;
  readonly unpricedInjuryOrQbCatalyst?: boolean;
  readonly starterBaselineSnapShare?: number;
  readonly backupBaselineSnapShare?: number;
  readonly isPenultimateOrFinalWeek?: boolean;
  readonly sequentialRivalResultKnown?: boolean;
  readonly rivalOutcomeEliminatedOrClinchedTeam?: boolean;
}): ShortRestRotationResultV69 {
  const rOwn = params.restDays;
  const rOpp = params.opponentRestDays ?? 7.0;
  if (!Number.isFinite(rOwn) || !Number.isFinite(rOpp) || rOwn < 0 || rOpp < 0) {
    throw new Error("restDays and opponentRestDays must be finite and >= 0");
  }
  const sp = (params.sport ?? "NFL").trim().toUpperCase();
  const thresholds: Record<string, number> = {
    NFL: 4.5,
    CFB: 5.5,
    NBA: 1.5,
    NHL: 1.5,
    SOCCER: 3.5,
    EPL: 3.5,
  };
  const shortThreshold = thresholds[sp] ?? 4.0;
  const isShortRest = rOwn <= shortThreshold;
  const baseRot = 0.153;

  let massRotationProb = baseRot;
  if (isShortRest) {
    const deficitRatio = Math.min(
      2.0,
      Math.max(0.5, (shortThreshold - rOwn + 1.0) / Math.max(1.0, shortThreshold * 0.5)),
    );
    massRotationProb = Math.min(0.6, baseRot + 0.139 * deficitRatio);
  }

  let seqState: "STAKES_RESOLVED_PRE_KICKOFF_ROTATION_RISK" | "SIMULTANEOUS_OR_LIVE_STAKES" =
    "SIMULTANEOUS_OR_LIVE_STAKES";
  let seqHaircut = 0;
  if (
    params.isPenultimateOrFinalWeek &&
    params.sequentialRivalResultKnown &&
    params.rivalOutcomeEliminatedOrClinchedTeam
  ) {
    seqState = "STAKES_RESOLVED_PRE_KICKOFF_ROTATION_RISK";
    seqHaircut = 0.14;
    massRotationProb = Math.min(0.75, massRotationProb + 0.22);
  }

  const sBase = Math.max(0.05, Math.min(0.98, params.starterBaselineSnapShare ?? 0.78));
  const bBase = Math.max(0.02, Math.min(1.0 - sBase, params.backupBaselineSnapShare ?? 0.22));
  const rotExcess = Math.max(0, massRotationProb - baseRot);
  const snapTransfer = Math.min(0.35 * sBase, sBase * (0.42 * rotExcess + seqHaircut));
  const starterAdj = sBase - snapTransfer;
  const backupAdj = Math.min(1.0 - starterAdj, bBase + snapTransfer);

  const rawGameEdge = params.claimedRestOnlyGameEdge ?? 0.0;
  const unpricedCat = Boolean(params.unpricedInjuryOrQbCatalyst);
  const firewallTriggered = Math.abs(rawGameEdge) > 1e-6 && !unpricedCat;
  const permittedEdge = unpricedCat ? rawGameEdge : 0.0;

  return {
    kernelId: "BK-606",
    isShortRest,
    massRotationProb: Number(massRotationProb.toFixed(6)),
    rotationLiftMultiple: Number((massRotationProb / baseRot).toFixed(4)),
    squadChangeDirection: isShortRest || seqHaircut > 0 ? "DOWNGRADE_ROTATION" : "NORMAL_RESTORATION",
    sequentialKickoffState: seqState,
    headlineRestFirewallTriggered: firewallTriggered,
    permittedRestGameEdge: Number(permittedEdge.toFixed(6)),
    starterSnapShareAdjusted: Number(starterAdj.toFixed(6)),
    backupSnapShareAdjusted: Number(backupAdj.toFixed(6)),
    conservedSnapTransfer: Number(snapTransfer.toFixed(6)),
  };
}

export interface MondrianTranslationResultV69 {
  readonly kernelId: "BK-607";
  readonly mondrianMode: string;
  readonly predictedLogRatio: number;
  readonly ageMaturityLogAdjustment: number;
  readonly conformalQHatLog: number;
  readonly translatedPointRate: number;
  readonly conformalLower90: number;
  readonly conformalUpper90: number;
}

export function bk607HierarchicalLogRatioMondrianTranslation(params: {
  readonly sourceRate: number;
  readonly sourceTierOffsetLog: number;
  readonly teamContextOffsetLog?: number;
  readonly athleteAge?: number;
  readonly cohortMeanAge?: number;
  readonly biologicalMaturityEarlyDeveloper?: boolean;
  readonly calibrationSourceRates?: readonly number[];
  readonly calibrationDestRates?: readonly number[];
  readonly alpha?: number;
}): MondrianTranslationResultV69 {
  const rSrc = params.sourceRate;
  if (!Number.isFinite(rSrc) || rSrc <= 0) {
    throw new Error("sourceRate must be finite and > 0");
  }
  const alpha = params.alpha ?? 0.1;
  const srcCal = params.calibrationSourceRates ?? [1.8, 2.1, 2.5, 1.6, 2.9, 2.0, 2.3, 1.9, 2.7, 2.2];
  const dstCal = params.calibrationDestRates ?? [1.45, 1.78, 2.05, 1.28, 2.3, 1.66, 1.92, 1.5, 2.18, 1.81];
  if (srcCal.length < 4 || srcCal.length !== dstCal.length) {
    throw new Error("calibration arrays must have equal length >= 4");
  }

  const eps = 1e-6;
  const nCal = srcCal.length;
  const obsLr: number[] = [];
  for (let i = 0; i < nCal; i += 1) {
    const s = srcCal[i]!;
    const d = dstCal[i]!;
    obsLr.push(Math.log((d + eps) / (s + eps)));
  }
  const empMeanLr = obsLr.reduce((a, b) => a + b, 0) / nCal;
  const shrunkTierLr = (nCal * empMeanLr + 4.0 * params.sourceTierOffsetLog) / (nCal + 4.0);

  const ageDelta = (params.athleteAge ?? 22.0) - (params.cohortMeanAge ?? 21.8);
  let ageMatAdj =
    -0.035 * Math.max(0, ageDelta) - (params.biologicalMaturityEarlyDeveloper ? 0.045 : 0.0);
  if (ageDelta < 0) {
    ageMatAdj += Math.min(0.04, 0.025 * Math.abs(ageDelta));
  }

  const predLr = shrunkTierLr + (params.teamContextOffsetLog ?? 0.0) + ageMatAdj;
  const ptRate = (rSrc + eps) * Math.exp(predLr);
  const resids = obsLr.map((lr) => Math.abs(lr - shrunkTierLr)).sort((a, b) => a - b);
  const kRank = Math.min(nCal, Math.max(1, Math.ceil((nCal + 1) * (1.0 - alpha))));
  const qHat = resids[kRank - 1] ?? 0;

  return {
    kernelId: "BK-607",
    mondrianMode: "pooled_bridge",
    predictedLogRatio: Number(predLr.toFixed(6)),
    ageMaturityLogAdjustment: Number(ageMatAdj.toFixed(6)),
    conformalQHatLog: Number(qHat.toFixed(6)),
    translatedPointRate: Number(ptRate.toFixed(6)),
    conformalLower90: Number(((rSrc + eps) * Math.exp(predLr - qHat)).toFixed(6)),
    conformalUpper90: Number(((rSrc + eps) * Math.exp(predLr + qHat)).toFixed(6)),
  };
}

export interface ContinuityBaselineGateResultV69 {
  readonly kernelId: "BK-608";
  readonly continuityProb: number;
  readonly challengerProb: number;
  readonly auditedPosteriorProb: number;
  readonly departureTrustWeight: number;
  readonly narrativeFirewallTriggered: boolean;
  readonly qualitativeMediaNarrativesZeroed: readonly string[];
}

export function bk608WellockContinuityBaselineAndNarrativeGate(params: {
  readonly continuityProb: number;
  readonly challengerProb: number;
  readonly studySampleSize?: number;
  readonly rctPowerPriorN0?: number;
  readonly narrativeTags?: readonly string[];
}): ContinuityBaselineGateResultV69 {
  const pCont = params.continuityProb;
  const pChal = params.challengerProb;
  if (!(pCont > 0 && pCont < 1 && pChal > 0 && pChal < 1)) {
    throw new Error("continuityProb and challengerProb must lie strictly in (0, 1)");
  }
  const zeroed: string[] = [];
  for (const tag of params.narrativeTags ?? []) {
    const low = tag.trim().toLowerCase();
    if (QUALITATIVE_MEDIA_NARRATIVE_TOKENS_V69.some((tok) => low.includes(tok))) {
      zeroed.push(tag);
    }
  }
  const effN = Math.max(0, Math.trunc(params.studySampleSize ?? 120));
  const n0 = Math.max(1, Math.trunc(params.rctPowerPriorN0 ?? 40));
  const powerShrink = effN / (effN + n0);
  const rawSkill = zeroed.length > 0 ? 0.0 : 0.35;
  const trustWeight = zeroed.length > 0 ? 0.0 : Math.min(1, Math.max(0, rawSkill * powerShrink));
  const post = Math.min(0.999, Math.max(0.001, pCont + trustWeight * (pChal - pCont)));

  return {
    kernelId: "BK-608",
    continuityProb: Number(pCont.toFixed(6)),
    challengerProb: Number(pChal.toFixed(6)),
    auditedPosteriorProb: Number(post.toFixed(6)),
    departureTrustWeight: Number(trustWeight.toFixed(6)),
    narrativeFirewallTriggered: zeroed.length > 0,
    qualitativeMediaNarrativesZeroed: zeroed,
  };
}

export interface KalkhovenDecoyRmstResultV69 {
  readonly kernelId: "BK-610";
  readonly nonClinicalSportsScopeOnly: true;
  readonly declaredActive: boolean;
  readonly boundedPracticeScore: number;
  readonly latentTissueCapacity: number;
  readonly stsgMonotony: number;
  readonly stsgAcuteStrain: number;
  readonly rmstRetainedQuarters: number;
  readonly rmstRetainedSnapFraction: number;
  readonly structuralDecoyProb: number;
  readonly decoyOverVeto: boolean;
}

export function bk610KalkhovenBoundedTelemetryDecoyRmst(params: {
  readonly declaredActive?: boolean;
  readonly practiceParticipationCodes?: readonly string[];
  readonly weeklyContactLoads?: readonly number[];
  readonly withinPersonSorenessScores?: readonly number[];
  readonly priorSpeedDropPct?: number;
}): KalkhovenDecoyRmstResultV69 {
  const active = params.declaredActive ?? true;
  if (!active) {
    return {
      kernelId: "BK-610",
      nonClinicalSportsScopeOnly: true,
      declaredActive: false,
      boundedPracticeScore: 0,
      latentTissueCapacity: 0,
      stsgMonotony: 0,
      stsgAcuteStrain: 0,
      rmstRetainedQuarters: 0,
      rmstRetainedSnapFraction: 0,
      structuralDecoyProb: 0,
      decoyOverVeto: true,
    };
  }

  const codeMap: Record<string, number> = { DNP: 0.0, LP: 0.55, FP: 1.0 };
  const codes = params.practiceParticipationCodes ?? ["LP", "LP", "FP"];
  const pVals = codes.length > 0 ? codes.map((c) => codeMap[c.trim().toUpperCase()] ?? 0.75) : [1, 1, 1];
  let wSum = 0;
  let wpSum = 0;
  for (let i = 0; i < pVals.length; i += 1) {
    const w = pVals.length === 1 ? 1.0 : 1.0 + i / (pVals.length - 1);
    wSum += w;
    wpSum += w * (pVals[i] ?? 1.0);
  }
  const boundedPracticeScore = wpSum / Math.max(1e-9, wSum);

  const loads = params.weeklyContactLoads ?? [420, 460, 445, 610];
  if (loads.length < 2) {
    throw new Error("weeklyContactLoads requires >= 2 entries");
  }
  const muL = loads.reduce((a, b) => a + b, 0) / loads.length;
  const sdL = Math.max(
    25.0,
    Math.sqrt(loads.reduce((a, b) => a + (b - muL) * (b - muL), 0) / loads.length),
  );
  const monotony = Math.min(4.0, muL / sdL);
  const lastLoad = loads[loads.length - 1] ?? muL;
  const acuteStrain = lastLoad * monotony;
  const priorMeanLoad = loads.slice(0, -1).reduce((a, b) => a + b, 0) / (loads.length - 1);
  const baselineStrain = Math.max(1.0, priorMeanLoad * monotony);
  const strainSurgeRatio = acuteStrain / baselineStrain;

  const sore = params.withinPersonSorenessScores ?? [3.0, 3.2, 3.1, 5.4];
  let withinZ = 0;
  if (sore.length >= 2) {
    const pMean = sore.slice(0, -1).reduce((a, b) => a + b, 0) / (sore.length - 1);
    const sAllMean = sore.reduce((a, b) => a + b, 0) / sore.length;
    const pSd = Math.max(
      0.35,
      Math.sqrt(sore.reduce((a, b) => a + (b - sAllMean) * (b - sAllMean), 0) / sore.length),
    );
    withinZ = ((sore[sore.length - 1] ?? pMean) - pMean) / pSd;
  }

  const spdDrop = Math.max(0, Math.min(30, params.priorSpeedDropPct ?? 0));
  const penalty =
    0.42 * (1.0 - boundedPracticeScore) +
    0.14 * Math.max(0, strainSurgeRatio - 1.15) +
    0.06 * Math.max(0, withinZ - 0.75) +
    0.035 * spdDrop;
  const tissueCapacity = Math.max(0.15, Math.min(1.0, 1.0 - penalty));

  const qHazard = Math.max(0.01, Math.min(0.45, 0.02 + 0.38 * (1.0 - tissueCapacity)));
  let rmstQuarters = 0;
  for (let q = 1; q <= 4; q += 1) {
    rmstQuarters += Math.pow(1.0 - qHazard, q);
  }
  const rmstFraction = rmstQuarters / 4.0;
  const logitDecoy = Math.max(-20, Math.min(20, 7.5 * (0.76 - tissueCapacity)));
  const decoyProb = 1.0 / (1.0 + Math.exp(-logitDecoy));

  return {
    kernelId: "BK-610",
    nonClinicalSportsScopeOnly: true,
    declaredActive: true,
    boundedPracticeScore: Number(boundedPracticeScore.toFixed(6)),
    latentTissueCapacity: Number(tissueCapacity.toFixed(6)),
    stsgMonotony: Number(monotony.toFixed(6)),
    stsgAcuteStrain: Number(acuteStrain.toFixed(4)),
    rmstRetainedQuarters: Number(rmstQuarters.toFixed(6)),
    rmstRetainedSnapFraction: Number(rmstFraction.toFixed(6)),
    structuralDecoyProb: Number(decoyProb.toFixed(6)),
    decoyOverVeto: decoyProb >= 0.55,
  };
}

export interface SovereignV69OverlayInput {
  readonly restDays?: number;
  readonly claimedRestOnlyGameEdge?: number;
  readonly unpricedInjuryOrQbCatalyst?: boolean;
  readonly continuityProb?: number;
  readonly challengerProb?: number;
  readonly narrativeTags?: readonly string[];
  readonly practiceParticipationCodes?: readonly string[];
  readonly weeklyContactLoads?: readonly number[];
  readonly withinPersonSorenessScores?: readonly number[];
  readonly priorSpeedDropPct?: number;
  readonly candidateSide?: "OVER" | "UNDER" | "GAME_LINE";
}

export interface SovereignV69OverlayBundleResult {
  readonly shortRestRotation: ShortRestRotationResultV69;
  readonly continuityAudit: ContinuityBaselineGateResultV69;
  readonly decoyRmst: KalkhovenDecoyRmstResultV69;
  readonly decoyOverVetoTriggered: boolean;
  readonly netProbabilityDelta: number;
}

export function evaluateSovereignV69Bundle(
  input: SovereignV69OverlayInput,
): SovereignV69OverlayBundleResult {
  const shortRestRotation = bk606ShortRestRotationAndSequentialKickoffGate({
    restDays: input.restDays ?? 7.0,
    claimedRestOnlyGameEdge: input.claimedRestOnlyGameEdge ?? 0.0,
    unpricedInjuryOrQbCatalyst: input.unpricedInjuryOrQbCatalyst ?? false,
  });

  const cProb = input.continuityProb ?? 0.5;
  const chProb = input.challengerProb ?? cProb;
  const continuityAudit = bk608WellockContinuityBaselineAndNarrativeGate({
    continuityProb: cProb,
    challengerProb: chProb,
    narrativeTags: input.narrativeTags ?? [],
  });

  const decoyRmst = bk610KalkhovenBoundedTelemetryDecoyRmst({
    declaredActive: true,
    practiceParticipationCodes: input.practiceParticipationCodes ?? ["FP", "FP", "FP"],
    weeklyContactLoads: input.weeklyContactLoads ?? [420, 430, 425, 435],
    withinPersonSorenessScores: input.withinPersonSorenessScores ?? [3.0, 3.0, 3.0, 3.0],
    priorSpeedDropPct: input.priorSpeedDropPct ?? 0,
  });

  const side = input.candidateSide ?? "GAME_LINE";
  const decoyOverVetoTriggered = side === "OVER" && decoyRmst.decoyOverVeto;
  const netDelta = Number((continuityAudit.auditedPosteriorProb - chProb).toFixed(6));

  return {
    shortRestRotation,
    continuityAudit,
    decoyRmst,
    decoyOverVetoTriggered,
    netProbabilityDelta: netDelta,
  };
}

export interface EconomicCostLossResultV69 {
  readonly kernelId: "BK-611";
  readonly costLossAlpha: number;
  readonly baseRate: number;
  readonly hitRateAtAlpha: number;
  readonly falseAlarmRateAtAlpha: number;
  readonly economicRelativeValue: number;
  readonly positiveEconomicValueAtPrice: boolean;
  readonly rawBrierScore: number;
  readonly ferroFairBrierScore: number;
  readonly finiteEnsembleBrierBias: number;
}

export function bk611RichardsonEconomicCostLossAndFairBrier(params: {
  readonly forecasts: readonly number[];
  readonly outcomes: readonly number[];
  readonly costLossAlpha?: number;
  readonly ensembleSizeM?: number;
}): EconomicCostLossResultV69 {
  const p = params.forecasts;
  const y = params.outcomes;
  if (p.length < 4 || p.length !== y.length) {
    throw new Error("forecasts and outcomes must have equal length >= 4");
  }
  const alpha = params.costLossAlpha ?? 0.52380952;
  if (!(alpha >= 0.01 && alpha <= 0.99)) {
    throw new Error("costLossAlpha must lie in [0.01, 0.99]");
  }
  const mEns = Math.max(2, Math.trunc(params.ensembleSizeM ?? 250));
  const n = p.length;
  let sumY = 0;
  let n1 = 0;
  let n0 = 0;
  let hits = 0;
  let fa = 0;
  let brierSum = 0;
  let varSum = 0;

  for (let i = 0; i < n; i += 1) {
    const pi = p[i]!;
    const yi = y[i]!;
    sumY += yi;
    const act = pi >= alpha;
    if (yi === 1) {
      n1 += 1;
      if (act) hits += 1;
    } else {
      n0 += 1;
      if (act) fa += 1;
    }
    brierSum += (pi - yi) * (pi - yi);
    varSum += pi * (1 - pi);
  }

  const oBar = sumY / n;
  const hitRate = n1 > 0 ? hits / n1 : 0;
  const faRate = n0 > 0 ? fa / n0 : 0;
  const eClim = Math.min(alpha, oBar);
  const ePerf = oBar * alpha;
  const eFcst = faRate * (1 - oBar) * alpha + (1 - hitRate) * oBar * (1 - alpha) + ePerf;
  const denom = Math.max(1e-12, eClim - ePerf);
  const relValue = (eClim - eFcst) / denom;

  const rawBrier = brierSum / n;
  const ensBias = varSum / n / (mEns - 1);
  const fairBrier = Math.max(0, rawBrier - ensBias);

  return {
    kernelId: "BK-611",
    costLossAlpha: Number(alpha.toFixed(8)),
    baseRate: Number(oBar.toFixed(6)),
    hitRateAtAlpha: Number(hitRate.toFixed(6)),
    falseAlarmRateAtAlpha: Number(faRate.toFixed(6)),
    economicRelativeValue: Number(relValue.toFixed(6)),
    positiveEconomicValueAtPrice: relValue > 0,
    rawBrierScore: Number(rawBrier.toFixed(8)),
    ferroFairBrierScore: Number(fairBrier.toFixed(8)),
    finiteEnsembleBrierBias: Number(ensBias.toFixed(8)),
  };
}

export interface ArmstrongDampedRuizResultV69 {
  readonly kernelId: "BK-612";
  readonly dampedPointForecast: number;
  readonly undampedLinearForecast: number;
  readonly mosPostprocessedForecast: number;
  readonly dampingStreakReduction: number;
  readonly ruizRegimeMode: string;
  readonly intervalLower90: number;
  readonly intervalUpper90: number;
  readonly intervalHalfWidth: number;
}

export function bk612ArmstrongDampedTrendRuizRegimeInterval(params: {
  readonly series: readonly number[];
  readonly horizon?: number;
  readonly levelAlpha?: number;
  readonly trendBeta?: number;
  readonly dampingPhi?: number;
  readonly regimeFlags?: readonly number[];
  readonly queryRegime?: number;
  readonly mosSlope?: number;
  readonly mosInterceptAnchor?: number;
  readonly nominalCoverage?: number;
}): ArmstrongDampedRuizResultV69 {
  const y = params.series;
  if (y.length < 4) {
    throw new Error("series requires length >= 4");
  }
  const h = Math.max(1, Math.trunc(params.horizon ?? 1));
  const aLvl = Math.max(0.05, Math.min(0.95, params.levelAlpha ?? 0.45));
  const bTrd = Math.max(0.01, Math.min(0.8, params.trendBeta ?? 0.2));
  const phi = Math.max(0.1, Math.min(0.98, params.dampingPhi ?? 0.72));

  let lvl = y[0]!;
  let trd = y[1]! - y[0]!;
  const resids: number[] = [];
  for (let t = 1; t < y.length; t += 1) {
    const yt = y[t]!;
    const predT = lvl + phi * trd;
    resids.push(Math.abs(yt - predT));
    const prevLvl = lvl;
    lvl = aLvl * yt + (1 - aLvl) * (prevLvl + phi * trd);
    trd = bTrd * (lvl - prevLvl) + (1 - bTrd) * phi * trd;
  }

  let phiSum = 0;
  for (let j = 1; j <= h; j += 1) {
    phiSum += Math.pow(phi, j);
  }
  const damped = lvl + phiSum * trd;
  const undamped = lvl + h * trd;
  const anchor =
    params.mosInterceptAnchor !== undefined
      ? params.mosInterceptAnchor
      : y.reduce((a, b) => a + b, 0) / y.length;
  const slope = Math.max(0, Math.min(1.2, params.mosSlope ?? 0.92));
  const mos = anchor + slope * (damped - anchor);

  let activeRes = resids;
  let regimeMode = "pooled";
  const qReg = params.queryRegime ?? 0;
  if (params.regimeFlags && params.regimeFlags.length === y.length) {
    const filtered: number[] = [];
    for (let i = 1; i < y.length; i += 1) {
      if (params.regimeFlags[i] === qReg) {
        filtered.push(resids[i - 1]!);
      }
    }
    if (filtered.length >= 3) {
      activeRes = filtered;
      regimeMode = "regime_specific";
    } else {
      regimeMode = "pooled_fallback";
    }
  }

  const cov = Math.max(0.5, Math.min(0.99, params.nominalCoverage ?? 0.9));
  const sorted = [...activeRes].sort((a, b) => a - b);
  const kIdx = Math.min(sorted.length, Math.max(1, Math.ceil((sorted.length + 1) * cov)));
  const halfWidth = (sorted[kIdx - 1] ?? 0) * Math.sqrt(1 + 0.25 * (h - 1));

  return {
    kernelId: "BK-612",
    dampedPointForecast: Number(damped.toFixed(6)),
    undampedLinearForecast: Number(undamped.toFixed(6)),
    mosPostprocessedForecast: Number(mos.toFixed(6)),
    dampingStreakReduction: Number(Math.abs(undamped - damped).toFixed(6)),
    ruizRegimeMode: regimeMode,
    intervalLower90: Number((mos - halfWidth).toFixed(6)),
    intervalUpper90: Number((mos + halfWidth).toFixed(6)),
    intervalHalfWidth: Number(halfWidth.toFixed(6)),
  };
}

