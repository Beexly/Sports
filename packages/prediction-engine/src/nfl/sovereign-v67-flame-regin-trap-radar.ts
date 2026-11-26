/**
 * Sovereign V67 Client-Safe TypeScript Mirror (BK-587..BK-592):
 *  - BK-587: UT Austin FLAME 2x2 Partitioned Incremental Cholesky Ridge & Hyperbolic LOWO Downdate
 *  - BK-588: fla-org/flame Gated Delta-Rule Householder Subspace Erasure + WSD Schedule
 *  - BK-589: YARA-AST + MITRE-ATT&CK 6-Technique Bookmaker Trap Radar (Human-Safe Customer Badges)
 *  - BK-590: Regin Goal-Verified TreeNav, Anti-Skip Recall Receipt Gate & Rounds-to-Done Ledger
 *  - BK-591: Pure FIPS-180-4 SHA-256 Stage 0..5 Provenance Drift Chain (Zero Node builtins)
 *  - BK-592: GSE Pro Churn-Hazard LTV & Non-Dilutive Grant Readiness Optimizer
 *
 * Strictly client/browser/Edge safe: zero `node:*` imports.
 */

export interface SovereignV67TrapRadarCandidate {
  side?: string;
  isMoneyline?: boolean;
  americanOdds?: number;
  isQuestionable?: boolean;
  limitedOrDnpPractice?: boolean;
  priorWeekSnapDrop?: number;
  lineShadedBelowL4Pct?: number;
  fullFridayPracticeCleared?: boolean;
  publicTicketPct?: number;
  lineMoveTowardSide?: number;
  confirmedLateStarReturn?: boolean;
  trailing10PlusStatShareL3?: number;
  neutralScriptEpaPctile?: number;
  isPassingOrKickingOver?: boolean;
  olStartersOut?: number;
  windMph?: number;
  isRoadLoudVenue?: boolean;
  isDomeOffense?: boolean;
  teammateStarBookPulled?: boolean;
  backupLineSteamPct?: number;
}

export interface SovereignV67MatchedTrap {
  techniqueId: string;
  severity: "HARD_VETO" | "SOFT_QUARANTINE";
  customerBadge: string;
  customerSummary: string;
  estimatedSavedLossUnits: number;
}

export interface SovereignV67Input {
  homePassProtShock?: boolean;
  awayPassProtShock?: boolean;
  homeRecentPassProtEpa?: number;
  awayRecentPassProtEpa?: number;
  trapCandidate?: SovereignV67TrapRadarCandidate;
}

const BANNED_PUBLIC_JARGON = [
  "JEV",
  "Sinkhorn",
  "Cholesky",
  "HMNN",
  "DropConnect",
  "tau_hat",
  "Romano CQR",
  "10,000 worlds",
  "Venn-Abers",
  "Householder",
  "YARA",
] as const;

const GSE_SUBSYSTEM_LESSON_TREE: Record<string, Record<string, readonly string[]>> = {
  stage0_roster: {
    inactives_and_decoys: [
      "MEM-JACOBS-BOOK-PULLED-OUT",
      "MEM-PARSONS-ACTIVE-RETURNER-GUARD",
      "MEM-GB-LAR-QUESTIONABLE-DECOY-OVER-VETO",
    ],
    depth_and_snaps: [
      "MEM-SNAP-COUNTS-W6-W10-AUDIT",
      "MEM-BLOCKING-13P-TE-UNDER-18Y-TRAP",
    ],
  },
  stage2_coaching: {
    scheme_and_cadence: [
      "MEM-SWAP-ANTISYMMETRY-HOME-MINUS-AWAY",
      "MEM-SILENT-COUNT-ROAD-CADENCE-COMPRESSION",
      "MEM-FLA-SUBSPACE-LT1-INJURY-ERASURE",
    ],
  },
  stage4_calibration: {
    walkforward_and_venn_abers: [
      "MEM-STRICT-TRAIN-LT-EVAL-WEEK",
      "MEM-4BLOCK-FWL-COLLINEARITY-CRUSH",
      "MEM-DOME-VS-OUTDOOR-SEPARATE-HEADS",
    ],
  },
  stage5_sniper_gate: {
    hard_conjunction_and_juice: [
      "MEM-MAX-1-PLAY-PER-GAME-3-TO-8-WEEKLY",
      "MEM-NO-ML-WORSE-THAN-175-NO-300-PROP-ANCHOR",
      "MEM-OVER-12PCT-EDGE-DIVERGENCE-QUARANTINE",
      "MEM-CAP-PUBLISHED-CONFIDENCE-78-OF-100",
    ],
  },
  storefront_whop: {
    checkout_and_pledge: [
      "MEM-TWO-DOOR-WHOP-29-PRO-9-14-SLATE",
      "MEM-AFFILIATE-FREE-PLEDGE",
      "MEM-DYNAMIC-SLATE-META-NO-HARDCODED-WEEK",
    ],
  },
};

// Pure client-safe FIPS 180-4 SHA-256 for exact parity with Python hashlib.sha256
const SHA256_K = [
  0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
  0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
  0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
  0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
  0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
  0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
  0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
  0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
];

function rotr32(x: number, n: number): number {
  return ((x >>> n) | (x << (32 - n))) >>> 0;
}

export function sha256AsciiHex(ascii: string): string {
  const bytes: number[] = [];
  for (let i = 0; i < ascii.length; i++) {
    const code = ascii.charCodeAt(i);
    if (code < 128) bytes.push(code);
  }
  const bitLen = bytes.length * 8;
  bytes.push(0x80);
  while ((bytes.length % 64) !== 56) bytes.push(0);
  const hi = Math.floor(bitLen / 0x100000000);
  const lo = bitLen >>> 0;
  bytes.push((hi >>> 24) & 0xff, (hi >>> 16) & 0xff, (hi >>> 8) & 0xff, hi & 0xff);
  bytes.push((lo >>> 24) & 0xff, (lo >>> 16) & 0xff, (lo >>> 8) & 0xff, lo & 0xff);

  let h0 = 0x6a09e667;
  let h1 = 0xbb67ae85;
  let h2 = 0x3c6ef372;
  let h3 = 0xa54ff53a;
  let h4 = 0x510e527f;
  let h5 = 0x9b05688c;
  let h6 = 0x1f83d9ab;
  let h7 = 0x5be0cd19;

  const w = new Uint32Array(64);
  for (let offset = 0; offset < bytes.length; offset += 64) {
    for (let i = 0; i < 16; i++) {
      const j = offset + i * 4;
      w[i] = ((bytes[j]! << 24) | (bytes[j + 1]! << 16) | (bytes[j + 2]! << 8) | bytes[j + 3]!) >>> 0;
    }
    for (let i = 16; i < 64; i++) {
      const s0 = (rotr32(w[i - 15]!, 7) ^ rotr32(w[i - 15]!, 18) ^ (w[i - 15]! >>> 3)) >>> 0;
      const s1 = (rotr32(w[i - 2]!, 17) ^ rotr32(w[i - 2]!, 19) ^ (w[i - 2]! >>> 10)) >>> 0;
      w[i] = (w[i - 16]! + s0 + w[i - 7]! + s1) >>> 0;
    }

    let a = h0, b = h1, c = h2, d = h3, e = h4, f = h5, g = h6, h = h7;
    for (let i = 0; i < 64; i++) {
      const S1 = (rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25)) >>> 0;
      const ch = ((e & f) ^ (~e & g)) >>> 0;
      const temp1 = (h + S1 + ch + SHA256_K[i]! + w[i]!) >>> 0;
      const S0 = (rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22)) >>> 0;
      const maj = ((a & b) ^ (a & c) ^ (b & c)) >>> 0;
      const temp2 = (S0 + maj) >>> 0;

      h = g;
      g = f;
      f = e;
      e = (d + temp1) >>> 0;
      d = c;
      c = b;
      b = a;
      a = (temp1 + temp2) >>> 0;
    }

    h0 = (h0 + a) >>> 0;
    h1 = (h1 + b) >>> 0;
    h2 = (h2 + c) >>> 0;
    h3 = (h3 + d) >>> 0;
    h4 = (h4 + e) >>> 0;
    h5 = (h5 + f) >>> 0;
    h6 = (h6 + g) >>> 0;
    h7 = (h7 + h) >>> 0;
  }

  return [h0, h1, h2, h3, h4, h5, h6, h7]
    .map((v) => v.toString(16).padStart(8, "0"))
    .join("");
}

function choleskyUpperFromSpd(A: number[][]): number[][] {
  const p = A.length;
  const R: number[][] = Array.from({ length: p }, () => new Array(p).fill(0));
  for (let i = 0; i < p; i++) {
    for (let j = i; j < p; j++) {
      let sum = A[i]![j]!;
      for (let k = 0; k < i; k++) {
        sum -= R[k]![i]! * R[k]![j]!;
      }
      if (i === j) {
        if (sum <= 1e-15) throw new Error(`Matrix not SPD at pivot ${i}`);
        R[i]![i] = Math.sqrt(sum);
      } else {
        R[i]![j] = sum / R[i]![i]!;
      }
    }
  }
  return R;
}

function cholupdateUpperInplace(R: number[][], x: readonly number[], sign: 1 | -1): void {
  const p = R.length;
  const v = x.slice();
  for (let k = 0; k < p; k++) {
    const rkk = R[k]![k]!;
    const vk = v[k]!;
    const rad = rkk * rkk + sign * vk * vk;
    if (rad <= 1e-15) throw new Error(`Cholesky downdate lost SPD conditioning at pivot ${k}`);
    const rNew = Math.sqrt(rad);
    const c = rNew / rkk;
    const s = vk / rkk;
    R[k]![k] = rNew;
    for (let j = k + 1; j < p; j++) {
      R[k]![j] = (R[k]![j]! + sign * s * v[j]!) / c;
      v[j] = c * v[j]! - s * R[k]![j]!;
    }
  }
}

function solveFromUpperCholesky(R: readonly (readonly number[])[], z: readonly number[]): number[] {
  const p = R.length;
  const yFwd = new Array<number>(p).fill(0);
  for (let i = 0; i < p; i++) {
    let s = z[i]!;
    for (let k = 0; k < i; k++) s -= R[k]![i]! * yFwd[k]!;
    yFwd[i] = s / R[i]![i]!;
  }
  const beta = new Array<number>(p).fill(0);
  for (let i = p - 1; i >= 0; i--) {
    let s = yFwd[i]!;
    for (let j = i + 1; j < p; j++) s -= R[i]![j]! * beta[j]!;
    beta[i] = s / R[i]![i]!;
  }
  return beta;
}

/** BK-587: UT Austin FLAME 2x2 Partitioned Incremental Cholesky Ridge & Hyperbolic LOWO Downdate */
export function bk587FlameIncrementalCholeskyRidgeUpdater(params: {
  xBase: readonly (readonly number[])[];
  yBase: readonly number[];
  xNewWeek: readonly (readonly number[])[];
  yNewWeek: readonly number[];
  ridgeDiag: readonly number[];
  xDowndateFold?: readonly (readonly number[])[];
  yDowndateFold?: readonly number[];
}) {
  const { xBase, yBase, xNewWeek, yNewWeek, ridgeDiag, xDowndateFold, yDowndateFold } = params;
  const p = ridgeDiag.length;
  const gramBase: number[][] = Array.from({ length: p }, (_, i) =>
    Array.from({ length: p }, (__, j) => (i === j ? Math.max(ridgeDiag[i]!, 1e-8) : 0)),
  );
  const zInc = new Array<number>(p).fill(0);

  for (let r = 0; r < xBase.length; r++) {
    const row = xBase[r]!;
    const yr = yBase[r]!;
    for (let i = 0; i < p; i++) {
      zInc[i]! += row[i]! * yr;
      for (let j = 0; j < p; j++) gramBase[i]![j]! += row[i]! * row[j]!;
    }
  }

  const rInc = choleskyUpperFromSpd(gramBase);
  for (let r = 0; r < xNewWeek.length; r++) {
    const row = xNewWeek[r]!;
    const yr = yNewWeek[r]!;
    cholupdateUpperInplace(rInc, row, 1);
    for (let i = 0; i < p; i++) zInc[i]! += row[i]! * yr;
  }
  const betaIncremental = solveFromUpperCholesky(rInc, zInc);

  let lowoDowndateBeta: number[] | null = null;
  if (xDowndateFold && yDowndateFold) {
    const rDown = rInc.map((row) => row.slice());
    const zDown = zInc.slice();
    for (let r = 0; r < xDowndateFold.length; r++) {
      const row = xDowndateFold[r]!;
      const yr = yDowndateFold[r]!;
      cholupdateUpperInplace(rDown, row, -1);
      for (let i = 0; i < p; i++) zDown[i]! -= row[i]! * yr;
    }
    lowoDowndateBeta = solveFromUpperCholesky(rDown, zDown);
  }

  return {
    kernelId: "BK-587",
    betaIncremental,
    lowoDowndateBeta,
  };
}

/** BK-588: Warmup-Stable-Decay (WSD) seasonal schedule */
export function bk588WsdSeasonalSchedule(
  week: number,
  totalWeeks = 18,
  warmupWeeks = 4,
  decayWeeks = 4,
  baseLr = 0.28,
  minLrRatio = 0.35,
): number {
  const w = Math.max(1, Math.min(totalWeeks, Math.trunc(week)));
  if (w <= warmupWeeks) return baseLr * (w / warmupWeeks);
  const decayStart = totalWeeks - decayWeeks + 1;
  if (w < decayStart) return baseLr;
  const progress = Math.min(1, (w - decayStart + 1) / Math.max(1, decayWeeks));
  const cosineDecay = 0.5 * (1 + Math.cos(Math.PI * progress));
  return baseLr * (minLrRatio + (1 - minLrRatio) * cosineDecay);
}

/** BK-588: fla-org/flame Gated Delta-Rule Householder Subspace Erasure Memory */
export function bk588FlaGatedDeltaRuleRegimeMemory(params: {
  keys: readonly (readonly number[])[];
  values: readonly (readonly number[])[];
  queries: readonly (readonly number[])[];
  shockFlags?: readonly boolean[];
  alphaRetain?: number;
  shockBeta?: number;
  normalBeta?: number;
}) {
  const { keys, values, queries, shockFlags, alphaRetain = 0.96, shockBeta = 0.88, normalBeta } = params;
  const T = keys.length;
  const dK = keys[0]?.length ?? 0;
  const dV = values[0]?.length ?? 0;
  const alpha = Math.min(1.0, Math.max(0.5, alphaRetain));

  let S: number[][] = Array.from({ length: dV }, () => new Array<number>(dK).fill(0));
  let ewmaVec = new Array<number>(dV).fill(0);

  const pregamePredictionsGatedDelta: number[][] = [];
  const pregamePredictionsScalarEwma: number[][] = [];
  const betasUsed: number[] = [];

  for (let t = 0; t < T; t++) {
    const q = queries[t]!;
    const qNorm = Math.max(Math.hypot(...q), 1e-12);
    const qHat = q.map((v) => v / qNorm);
    const predDelta = S.map((row) => row.reduce((acc, sVal, j) => acc + sVal * qHat[j]!, 0));
    pregamePredictionsGatedDelta.push(predDelta);
    pregamePredictionsScalarEwma.push(ewmaVec.slice());

    const k = keys[t]!;
    const kNorm = Math.max(Math.hypot(...k), 1e-12);
    const kHat = k.map((v) => v / kNorm);
    const baseB = normalBeta === undefined ? bk588WsdSeasonalSchedule(t + 1) : normalBeta;
    const isShock = shockFlags?.[t] ?? false;
    const betaT = Math.min(0.99, Math.max(0.02, isShock ? shockBeta : baseB));
    betasUsed.push(betaT);

    const v = values[t]!;
    const proj = S.map((row) => row.reduce((acc, sVal, j) => acc + sVal * kHat[j]!, 0));
    S = S.map((row, i) =>
      row.map((sVal, j) => alpha * (sVal - betaT * proj[i]! * kHat[j]!) + betaT * v[i]! * kHat[j]!),
    );
    ewmaVec = ewmaVec.map((ev, i) => (1 - baseB) * ev + baseB * v[i]!);
  }

  return {
    kernelId: "BK-588",
    pregamePredictionsGatedDelta,
    pregamePredictionsScalarEwma,
    finalMemoryState: S,
    betasUsed,
  };
}

/** BK-589: YARA-AST + MITRE-ATT&CK 6-Technique Bookmaker Trap Radar */
export function bk589YaraAstBookmakerTrapRadar(candidate: SovereignV67TrapRadarCandidate) {
  const side = (candidate.side ?? "OVER").toUpperCase();
  const isOver = side === "OVER" || side === "HOME_OVER" || side === "AWAY_OVER";
  const isMl = Boolean(candidate.isMoneyline ?? false);
  const americanOdds = Math.trunc(candidate.americanOdds ?? -110);

  const matched: SovereignV67MatchedTrap[] = [];

  const t1Inds =
    Number(Boolean(candidate.limitedOrDnpPractice)) +
    Number((candidate.priorWeekSnapDrop ?? 0) >= 0.15) +
    Number((candidate.lineShadedBelowL4Pct ?? 0) >= 0.08);
  if (isOver && Boolean(candidate.isQuestionable) && t1Inds >= 1 && !candidate.fullFridayPracticeCleared) {
    matched.push({
      techniqueId: "TRAP-T1001",
      severity: "HARD_VETO",
      customerBadge: "Snap-Cap Decoy Risk",
      customerSummary: "Listed Questionable with limited practice or reduced snap trend; high decoy workload risk.",
      estimatedSavedLossUnits: 1.0,
    });
  }

  if ((isMl && americanOdds < -175) || (!isMl && americanOdds <= -245)) {
    matched.push({
      techniqueId: "TRAP-T1002",
      severity: "HARD_VETO",
      customerBadge: "Heavy-Juice Tax Warning",
      customerSummary: "Laying steep favorite juice destroys long-run bankroll growth when single-play variance hits.",
      estimatedSavedLossUnits: Number((americanOdds < 0 ? Math.abs(americanOdds) / 100 : 1.0).toFixed(2)),
    });
  }

  if (
    (candidate.publicTicketPct ?? 0.5) >= 0.7 &&
    (candidate.lineMoveTowardSide ?? 0) <= -0.5 &&
    !candidate.confirmedLateStarReturn
  ) {
    matched.push({
      techniqueId: "TRAP-T1003",
      severity: "SOFT_QUARANTINE",
      customerBadge: "Sharp Resistance Alert",
      customerSummary: "Heavy public backing while the market number moves the opposite direction.",
      estimatedSavedLossUnits: 0.55,
    });
  }

  if (
    isOver &&
    (candidate.trailing10PlusStatShareL3 ?? 0) >= 0.45 &&
    (candidate.neutralScriptEpaPctile ?? 0.5) <= 0.35
  ) {
    matched.push({
      techniqueId: "TRAP-T1004",
      severity: "HARD_VETO",
      customerBadge: "Late-Script Inflated Stat",
      customerSummary: "Recent box-score totals were padded in trailing fourth-quarter prevent coverage.",
      estimatedSavedLossUnits: 0.85,
    });
  }

  if (
    Boolean(candidate.isPassingOrKickingOver) &&
    (candidate.olStartersOut ?? 0) >= 1 &&
    ((candidate.windMph ?? 0) >= 13 || (Boolean(candidate.isRoadLoudVenue) && Boolean(candidate.isDomeOffense)))
  ) {
    matched.push({
      techniqueId: "TRAP-T1005",
      severity: "HARD_VETO",
      customerBadge: "Trench & Weather Disruption",
      customerSummary: "Depleted offensive line facing outdoor crosswinds or road silent-count crowd noise.",
      estimatedSavedLossUnits: 0.8,
    });
  }

  if (isOver && Boolean(candidate.teammateStarBookPulled) && (candidate.backupLineSteamPct ?? 0) >= 0.16) {
    matched.push({
      techniqueId: "TRAP-T1006",
      severity: "HARD_VETO",
      customerBadge: "Line Already Steamed",
      customerSummary: "Backup projection already priced in by sportsbooks after starter news broke.",
      estimatedSavedLossUnits: 0.75,
    });
  }

  for (const m of matched) {
    const combined = `${m.customerBadge} ${m.customerSummary}`.toLowerCase();
    for (const banned of BANNED_PUBLIC_JARGON) {
      if (combined.includes(banned.toLowerCase())) {
        throw new Error(`Public jargon leak in customer badge: ${banned}`);
      }
    }
  }

  const hardVeto = matched.some((m) => m.severity === "HARD_VETO");
  const softQuarantine = matched.some((m) => m.severity === "SOFT_QUARANTINE");
  const action = hardVeto ? "PASS_TRAP_VETO" : softQuarantine ? "PASS_SHARP_RESISTANCE" : "CLEAR_NO_TRAP";

  return {
    kernelId: "BK-589",
    action,
    trapTriggered: matched.length > 0,
    hardVeto,
    matchedCount: matched.length,
    matchedTechniques: matched,
    customerBadges: matched.map((m) => m.customerBadge),
    estimatedSavedLossUnits: Number(matched.reduce((acc, m) => acc + m.estimatedSavedLossUnits, 0).toFixed(2)),
  };
}

/** BK-590: Regin Goal-Verified TreeNav, Anti-Skip Gate & Rounds-to-Done */
export function bk590ReginTreenavAntiskipAndRoundsToDone(params: {
  sessionId: string;
  subsystem: string;
  leaf: string;
  traceReadSpans: readonly string[];
  filesTouchedCount?: number;
  linesChanged?: number;
  changesBehavior?: boolean;
  subsystemsSpanned?: number;
  isPureVisualSingleComponent?: boolean;
  doneClaimWalkbacks?: number;
}) {
  const {
    sessionId,
    subsystem,
    leaf,
    traceReadSpans,
    filesTouchedCount = 2,
    linesChanged = 60,
    changesBehavior = true,
    subsystemsSpanned = 1,
    isPureVisualSingleComponent = false,
    doneClaimWalkbacks = 0,
  } = params;

  let triageTier: "VISUAL" | "SMALL" | "NORMAL" | "LARGE";
  let ceremonySavingPct: number;
  if (isPureVisualSingleComponent) {
    triageTier = "VISUAL";
    ceremonySavingPct = 55;
  } else if (filesTouchedCount <= 1 && linesChanged <= 20 && !changesBehavior) {
    triageTier = "SMALL";
    ceremonySavingPct = 40;
  } else if (subsystemsSpanned >= 2) {
    triageTier = "LARGE";
    ceremonySavingPct = 15;
  } else {
    triageTier = "NORMAL";
    ceremonySavingPct = 28;
  }

  const offeredLessons = [...(GSE_SUBSYSTEM_LESSON_TREE[subsystem]?.[leaf] ?? [])];
  const sid = sessionId.trim();
  const expectedSpan = `tree:${subsystem}/${leaf}`;
  const gateVerdict = !sid ? "INCONCLUSIVE" : traceReadSpans.includes(expectedSpan) ? "PASS" : "FAIL";
  const roundsToDone = 1 + Math.max(0, Math.trunc(doneClaimWalkbacks));

  return {
    kernelId: "BK-590",
    triageTier,
    estimatedCeremonyTimeSavingPct: ceremonySavingPct,
    walkPath: `${subsystem} -> ${leaf}`,
    offeredLessons,
    antiSkipGateVerdict: gateVerdict,
    roundsToDone,
    firstPassYield: Number((1 / roundsToDone).toFixed(6)),
  };
}

/** BK-591: Cryptographic Stage 0..5 Provenance SHA-256 Drift Chain */
export function bk591CryptographicStageProvenanceDriftChain(
  stagePayloadFingerprints: Readonly<Record<string, string>>,
  recordedChainRoot?: string,
) {
  const canonicalOrder = [
    "stage0_roster",
    "stage1_context",
    "stage2_priors",
    "stage3_sim",
    "stage4_calibration",
    "stage5_card",
  ] as const;

  let running = "GSE_V67_GENESIS";
  const stageChain: { stage: string; inputFingerprint: string; chainedSha256: string }[] = [];

  for (const st of canonicalOrder) {
    const fp = (stagePayloadFingerprints[st] ?? "MISSING").trim();
    running = sha256AsciiHex(`${running}|${st}:${fp}`);
    stageChain.push({ stage: st, inputFingerprint: fp, chainedSha256: running });
  }

  const hasMissing = canonicalOrder.some((st) => !(stagePayloadFingerprints[st] ?? "").trim());
  const driftDetected = recordedChainRoot !== undefined && recordedChainRoot !== running;
  const status = hasMissing
    ? "INCOMPLETE_STAGE_INPUT"
    : driftDetected
      ? "STALE_UPSTREAM_DRIFT"
      : "CLEAN_LOCKSTEP";

  return {
    kernelId: "BK-591",
    status,
    driftDetected,
    chainRootSha256: running,
    stageChain,
  };
}

/** BK-592: GSE Pro Retention LTV & Non-Dilutive Grant Scorer */
export function bk592ProRetentionLtvAndNondilutiveGrantScorer(params?: {
  baseMonthlyChurnRate?: number;
  monthlyTrapSavesShownToUser?: number;
  proMonthlyPriceUsd?: number;
  singleSlateAttachMonthlyUsd?: number;
  grossMargin?: number;
  activeSubscribers?: number;
}) {
  const baseH = Math.min(0.6, Math.max(0.02, params?.baseMonthlyChurnRate ?? 0.14));
  const saves = Math.max(0, params?.monthlyTrapSavesShownToUser ?? 4.0);
  const proPrice = params?.proMonthlyPriceUsd ?? 29.0;
  const attachUsd = params?.singleSlateAttachMonthlyUsd ?? 4.5;
  const gm = params?.grossMargin ?? 0.91;
  const subs = params?.activeSubscribers ?? 250;

  const hazardMult = Math.exp(-0.18 * Math.log1p(saves));
  const newChurn = Math.min(0.6, Math.max(0.015, baseH * hazardMult));
  const arpuGross = (proPrice + attachUsd) * gm;
  const ltvBase = arpuGross / baseH;
  const ltvWithTrap = arpuGross / newChurn;
  const ltvLiftPct = (100 * (ltvWithTrap - ltvBase)) / Math.max(ltvBase, 1e-9);

  return {
    kernelId: "BK-592",
    baseMonthlyChurn: Number(baseH.toFixed(6)),
    trapRadarAdjustedChurn: Number(newChurn.toFixed(6)),
    baseSubscriberLtvUsd: Number(ltvBase.toFixed(2)),
    trapRadarSubscriberLtvUsd: Number(ltvWithTrap.toFixed(2)),
    ltvLiftPct: Number(ltvLiftPct.toFixed(2)),
    cohortLtvExpansionUsd: Number((subs * (ltvWithTrap - ltvBase)).toFixed(2)),
  };
}

/** Stream 15S: Swap-antisymmetric Sovereign V67 matchup + Trap Radar bundle */
export function evaluateSovereignV67Bundle(input: SovereignV67Input) {
  const homeEpa = input.homeRecentPassProtEpa ?? 0;
  const awayEpa = input.awayRecentPassProtEpa ?? 0;
  const homeWeight = input.homePassProtShock ? 0.88 : 0.28;
  const awayWeight = input.awayPassProtShock ? 0.88 : 0.28;
  // Strictly swap-antisymmetric HOME - AWAY regime-weighted trench delta
  const homeMinusAwayRegimeDelta = 0.35 * (homeWeight * homeEpa - awayWeight * awayEpa);
  const trapAudit = input.trapCandidate ? bk589YaraAstBookmakerTrapRadar(input.trapCandidate) : null;

  return {
    streamId: "15S_SOVEREIGN_V67_FLAME_REGIN_TRAP_RADAR",
    homeMinusAwayRegimeDelta,
    trapAudit,
  };
}
