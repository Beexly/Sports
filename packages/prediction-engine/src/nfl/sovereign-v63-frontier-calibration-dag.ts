/**
 * Sovereign V63 Frontier Calibration, Fail-Closed Decision DAG, Crupi-Tentori
 * News Shrinkage, EVPI Evidence Planner, Saerens EM Label-Shift, Non-Transitive
 * Skew-Symmetric Matchup Preference, Joint Kalman + QB Familiarity, and
 * Superior Scoring Rule / GMO Pool (BK-563..BK-570).
 *
 * Pure client-safe TypeScript (zero Node builtins: no fs, path, or crypto).
 */

export interface DagNodeInput {
  readonly id: string;
  readonly status: "READY" | "ABSTAIN" | "INSUFFICIENT_EVIDENCE" | "CRITICAL_BLOCK";
  readonly prob?: number;
  readonly probs?: readonly number[];
}

export interface DagEdgeInput {
  readonly from: string;
  readonly to: string;
}

export interface DagExecutionResult {
  readonly topologicalOrder: readonly string[];
  readonly haltedOrAbstainedNodes: readonly string[];
  readonly anyHalted: boolean;
  readonly escalatedSystem2Nodes: readonly string[];
  readonly cascadeEscalationRate: number;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

function logitScalar(p: number): number {
  const c = clamp(p, 1e-6, 1 - 1e-6);
  return Math.log(c / (1 - c));
}

function sigmoidScalar(z: number): number {
  const c = clamp(z, -20, 20);
  return 1 / (1 + Math.exp(-c));
}

function binaryEntropyBits(p: number): number {
  const c = clamp(p, 1e-12, 1 - 1e-12);
  return -(c * Math.log2(c) + (1 - c) * Math.log2(1 - c));
}

export function evaluateFailClosedDecisionDag(
  nodes: readonly DagNodeInput[],
  edges: readonly DagEdgeInput[],
  escalationThreshold = 0.72,
): DagExecutionResult {
  const nodeMap = new Map<string, DagNodeInput & { effectiveStatus: string }>();
  const inDegree = new Map<string, number>();
  const children = new Map<string, string[]>();
  const parents = new Map<string, string[]>();

  for (const n of nodes) {
    if (!n.id || nodeMap.has(n.id)) {
      throw new Error(`Invalid or duplicate DAG node id: ${n.id}`);
    }
    nodeMap.set(n.id, { ...n, effectiveStatus: n.status });
    inDegree.set(n.id, 0);
    children.set(n.id, []);
    parents.set(n.id, []);
  }

  for (const e of edges) {
    if (!nodeMap.has(e.from) || !nodeMap.has(e.to)) {
      throw new Error(`Unknown node in DAG edge: ${e.from} -> ${e.to}`);
    }
    children.get(e.from)!.push(e.to);
    parents.get(e.to)!.push(e.from);
    inDegree.set(e.to, (inDegree.get(e.to) ?? 0) + 1);
  }

  const queue: string[] = [];
  for (const [id, deg] of inDegree.entries()) {
    if (deg === 0) queue.push(id);
  }
  queue.sort();

  const abstainSet = new Set(["ABSTAIN", "INSUFFICIENT_EVIDENCE", "CRITICAL_BLOCK", "HALTED_UPSTREAM_ABSTAIN"]);
  const topoOrder: string[] = [];
  const haltedNodes: string[] = [];
  const escalatedNodes: string[] = [];

  while (queue.length > 0) {
    const id = queue.shift()!;
    topoOrder.push(id);
    const node = nodeMap.get(id)!;
    const anyParentHalted = (parents.get(id) ?? []).some((pid) =>
      abstainSet.has(nodeMap.get(pid)!.effectiveStatus),
    );
    const effStatus = anyParentHalted ? "HALTED_UPSTREAM_ABSTAIN" : node.status;
    node.effectiveStatus = effStatus;

    let concentration = 0;
    if (node.probs && node.probs.length > 0) {
      const s = node.probs.reduce((a, b) => a + b, 0);
      if (!Number.isFinite(s) || s <= 0) {
        throw new Error(`Invalid probability vector on node ${id}`);
      }
      const k = Math.max(2, node.probs.length);
      let ent = 0;
      for (const rawP of node.probs) {
        const p = Math.max(1e-12, rawP / s);
        ent -= p * Math.log(p);
      }
      concentration = clamp(1 - ent / Math.log(k), 0, 1);
    } else {
      concentration = clamp(1 - binaryEntropyBits(node.prob ?? 0.5), 0, 1);
    }

    if (abstainSet.has(effStatus)) {
      haltedNodes.push(id);
    } else if (concentration < escalationThreshold) {
      escalatedNodes.push(id);
    }

    for (const cid of children.get(id) ?? []) {
      const nextDeg = (inDegree.get(cid) ?? 1) - 1;
      inDegree.set(cid, nextDeg);
      if (nextDeg === 0) queue.push(cid);
    }
  }

  if (topoOrder.length !== nodeMap.size) {
    throw new Error("Cycle detected in Sovereign V63 decision DAG");
  }

  return {
    topologicalOrder: topoOrder,
    haltedOrAbstainedNodes: haltedNodes,
    anyHalted: haltedNodes.length > 0,
    escalatedSystem2Nodes: escalatedNodes,
    cascadeEscalationRate: Number((escalatedNodes.length / Math.max(1, nodeMap.size)).toFixed(4)),
  };
}

export interface CrupiTentoriShrinkageResult {
  readonly crupiTentoriZ: number;
  readonly shrunkLogOddsShift: number;
  readonly shrunkPosteriorProb: number;
}

export function computeCrupiTentoriAndNewsShrinkage(
  priorProb: number,
  shockProb: number,
  cStar = 0.55,
): CrupiTentoriShrinkageResult {
  const p = clamp(priorProb, 1e-5, 1 - 1e-5);
  const q = clamp(shockProb, 1e-5, 1 - 1e-5);
  const c = clamp(cStar, 0, 1);
  const z = q >= p ? (q - p) / Math.max(1e-9, 1 - p) : (q - p) / Math.max(1e-9, p);
  const lp = logitScalar(p);
  const lq = logitScalar(q);
  const shrunkLogit = lp + c * (lq - lp);
  return {
    crupiTentoriZ: Number(z.toFixed(6)),
    shrunkLogOddsShift: Number((shrunkLogit - lp).toFixed(6)),
    shrunkPosteriorProb: Number(sigmoidScalar(shrunkLogit).toFixed(6)),
  };
}

export interface EvpiCandidateCheck {
  readonly id: string;
  readonly label: string;
  readonly cost: number;
  readonly probPositive: number;
  readonly probIfPositive: number;
  readonly probIfNegative: number;
}

export interface EvpiPlanResult {
  readonly baseEntropyBits: number;
  readonly topCheckId: string | null;
  readonly rankedChecks: readonly {
    readonly id: string;
    readonly label: string;
    readonly expectedEntropyReductionBits: number;
    readonly evpiPerCost: number;
    readonly flipsDecisionBoundary: boolean;
  }[];
}

export function planEvpiEvidence(
  baseProb: number,
  checks: readonly EvpiCandidateCheck[],
  decisionThreshold = 0.55,
): EvpiPlanResult {
  const p0 = clamp(baseProb, 1e-5, 1 - 1e-5);
  const hBase = binaryEntropyBits(p0);
  const aboveBefore = p0 >= decisionThreshold;

  const ranked = checks
    .map((chk) => {
      const wPos = clamp(chk.probPositive, 0, 1);
      const pPos = clamp(chk.probIfPositive, 1e-5, 1 - 1e-5);
      const pNeg = clamp(chk.probIfNegative, 1e-5, 1 - 1e-5);
      const expPost = wPos * binaryEntropyBits(pPos) + (1 - wPos) * binaryEntropyBits(pNeg);
      const red = Math.max(0, hBase - expPost);
      const cost = Math.max(1e-4, chk.cost);
      return {
        id: chk.id,
        label: chk.label,
        expectedEntropyReductionBits: Number(red.toFixed(6)),
        evpiPerCost: Number((red / cost).toFixed(6)),
        flipsDecisionBoundary:
          (pPos >= decisionThreshold) !== aboveBefore || (pNeg >= decisionThreshold) !== aboveBefore,
      };
    })
    .sort((a, b) => b.evpiPerCost - a.evpiPerCost || b.expectedEntropyReductionBits - a.expectedEntropyReductionBits);

  return {
    baseEntropyBits: Number(hBase.toFixed(6)),
    topCheckId: ranked[0]?.id ?? null,
    rankedChecks: ranked,
  };
}

export function computeSaerensEmLabelShift(
  sourcePriorPi: number,
  targetProbs: readonly number[],
  maxIter = 40,
): { readonly estimatedTargetPriorPi: number; readonly adaptedTargetProbs: readonly number[] } {
  const piSrc = clamp(sourcePriorPi, 1e-3, 1 - 1e-3);
  let piHat = piSrc;
  const cleanProbs = targetProbs.map((p) => {
    if (!Number.isFinite(p)) throw new Error("Non-finite probability in computeSaerensEmLabelShift");
    return clamp(p, 1e-5, 1 - 1e-5);
  });
  for (let it = 0; it < maxIter; it++) {
    const r1 = piHat / piSrc;
    const r0 = (1 - piHat) / (1 - piSrc);
    let sumPost = 0;
    for (const p of cleanProbs) {
      const num = p * r1;
      sumPost += num / Math.max(1e-12, num + (1 - p) * r0);
    }
    const nextPi = clamp(sumPost / Math.max(1, cleanProbs.length), 1e-3, 1 - 1e-3);
    if (Math.abs(nextPi - piHat) < 1e-7) {
      piHat = nextPi;
      break;
    }
    piHat = nextPi;
  }
  const shift = Math.log(piHat / (1 - piHat)) - Math.log(piSrc / (1 - piSrc));
  return {
    estimatedTargetPriorPi: Number(piHat.toFixed(6)),
    adaptedTargetProbs: cleanProbs.map((p) => Number(sigmoidScalar(logitScalar(p) + shift).toFixed(6))),
  };
}

export function computeNonTransitiveMatchupPreference(
  uAway: readonly number[],
  uHome: readonly number[],
): { readonly skewLogitHomeOverAway: number; readonly probHomeBeatsAway: number; readonly tacticalFamilyDelta: number } {
  if (uAway.length !== uHome.length || uAway.length < 2 || uAway.length % 2 !== 0) {
    throw new Error("Tactical vectors must be non-empty even-dimensional arrays of equal length");
  }
  const half = uAway.length / 2;
  let score = 0;
  for (let i = 0; i < half; i++) {
    score += (uHome[i] ?? 0) * (uAway[i + half] ?? 0) - (uHome[i + half] ?? 0) * (uAway[i] ?? 0);
  }
  const prob = sigmoidScalar(clamp(score, -15, 15));
  return {
    skewLogitHomeOverAway: Number(score.toFixed(6)),
    probHomeBeatsAway: Number(prob.toFixed(6)),
    tacticalFamilyDelta: Number(clamp(0.025 * Math.tanh(score), -0.025, 0.025).toFixed(6)),
  };
}

export function computeQbContinuityFamiliarity(
  qbStartsWithTeam: number,
  teamGamesPlayed: number,
): { readonly qbFamiliarity: number; readonly earlySeasonSampleDiscount: number } {
  return {
    qbFamiliarity: Number(clamp(qbStartsWithTeam / 16, 0, 1).toFixed(4)),
    earlySeasonSampleDiscount: Number(clamp(Math.sqrt(Math.max(0, teamGamesPlayed) / 8), 0.15, 1).toFixed(4)),
  };
}

export function computeSuperiorScoringAndGmoPool(
  modelProbs: readonly number[],
  settledWins: number,
  settledTotal: number,
  breakevenP = 0.5238,
): { readonly gmoPooledProb: number; readonly wilsonLowerBound: number; readonly smallSampleTrustPassed: boolean } {
  if (modelProbs.length === 0) throw new Error("Empty modelProbs in computeSuperiorScoringAndGmoPool");
  let sumLogit = 0;
  for (const p of modelProbs) {
    if (!Number.isFinite(p)) throw new Error("Non-finite model probability");
    sumLogit += logitScalar(p);
  }
  const gmoProb = sigmoidScalar(sumLogit / modelProbs.length);
  const n = Math.max(0, Math.floor(settledTotal));
  const k = Math.max(0, Math.min(n, Math.floor(settledWins)));
  let wilsonLb = 0;
  if (n > 0) {
    const phat = k / n;
    const z = 1.645;
    const z2 = z * z;
    wilsonLb = clamp(
      (phat + z2 / (2 * n) - z * Math.sqrt((phat * (1 - phat) + z2 / (4 * n)) / n)) / (1 + z2 / n),
      0,
      1,
    );
  }
  return {
    gmoPooledProb: Number(gmoProb.toFixed(6)),
    wilsonLowerBound: Number(wilsonLb.toFixed(6)),
    smallSampleTrustPassed: n >= 12 && wilsonLb >= breakevenP - 0.05,
  };
}

export interface SovereignV63FrontierInput {
  readonly nodes: readonly DagNodeInput[];
  readonly edges: readonly DagEdgeInput[];
  readonly priorProb: number;
  readonly newsShockProb: number;
  readonly uAwayTactical: readonly number[];
  readonly uHomeTactical: readonly number[];
  readonly qbStartsWithTeam: number;
  readonly teamGamesPlayed: number;
  readonly candidateChecks?: readonly EvpiCandidateCheck[];
  readonly settledWins?: number;
  readonly settledTotal?: number;
}

export interface SovereignV63FrontierResult {
  readonly dag: DagExecutionResult;
  readonly newsShrinkage: CrupiTentoriShrinkageResult;
  readonly matchupPreference: ReturnType<typeof computeNonTransitiveMatchupPreference>;
  readonly qbContinuity: ReturnType<typeof computeQbContinuityFamiliarity>;
  readonly evpiPlan?: EvpiPlanResult;
  readonly gmoTrust?: ReturnType<typeof computeSuperiorScoringAndGmoPool>;
  readonly dagHalted: boolean;
  readonly familyDeltaContributions: {
    readonly qbSkillScript: number;
    readonly coveragePersonnel: number;
    readonly marketMicrostructure: number;
  };
}

export function evaluateSovereignV63FrontierCalibrationAndDag(
  input: SovereignV63FrontierInput,
): SovereignV63FrontierResult {
  const dag = evaluateFailClosedDecisionDag(input.nodes, input.edges);
  const newsShrinkage = computeCrupiTentoriAndNewsShrinkage(input.priorProb, input.newsShockProb, 0.55);
  const matchupPreference = computeNonTransitiveMatchupPreference(
    input.uAwayTactical,
    input.uHomeTactical,
  );
  const qbContinuity = computeQbContinuityFamiliarity(
    input.qbStartsWithTeam,
    input.teamGamesPlayed,
  );
  const evpiPlan = input.candidateChecks
    ? planEvpiEvidence(newsShrinkage.shrunkPosteriorProb, input.candidateChecks)
    : undefined;
  const gmoTrust =
    input.settledTotal !== undefined
      ? computeSuperiorScoringAndGmoPool(
          [newsShrinkage.shrunkPosteriorProb, matchupPreference.probHomeBeatsAway],
          input.settledWins ?? 0,
          input.settledTotal,
        )
      : undefined;

  const newsProbDelta = clamp(newsShrinkage.shrunkPosteriorProb - clamp(input.priorProb, 1e-5, 1 - 1e-5), -0.04, 0.04);
  const qbFamAdj = clamp((qbContinuity.qbFamiliarity - 0.75) * 0.02, -0.02, 0.01);

  return {
    dag,
    newsShrinkage,
    matchupPreference,
    qbContinuity,
    ...(evpiPlan ? { evpiPlan } : {}),
    ...(gmoTrust ? { gmoTrust } : {}),
    dagHalted: dag.anyHalted,
    familyDeltaContributions: {
      qbSkillScript: Number((newsProbDelta * 0.5 + qbFamAdj).toFixed(6)),
      coveragePersonnel: Number((matchupPreference.tacticalFamilyDelta * 0.6).toFixed(6)),
      marketMicrostructure: Number((newsProbDelta * 0.35).toFixed(6)),
    },
  };
}
