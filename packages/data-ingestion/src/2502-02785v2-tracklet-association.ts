/**
 * OpenSTARLab: Open Approach for Spatio-Temporal Agent Data Analysis in Soccer
 *
 * arXiv:2502.02785v2 - lane:tracking - verdict:ADAPT - owner:Hermes - doctrine:INFRA
 *
 * Mechanism: Global tracklet association over per-frame detections: ReID embedding distances fused with a jersey-number auxiliary head, pruned by a field-coordinate spatial gate (meters on the field plane) instead of a fixed-camera prior; greedy bipartite matching links tracklets across gaps with linear gap-fill interpolation. Plus UIED/SAR play-frame schema join audit (<1% row loss gate) and potential-based dense per-frame delta-EPA reward shaping.
 *
 * Improvement (record):
 * Adopt the UIED/SAR schema pattern for GSE's data layer (nflverse + NGS into a single queryable play/frame schema), and replace sparse terminal EPV rewards with dense per-frame reward shaping (per-frame delta-EPA) for any GSE off-ball multi-agent valuation work, addressing paper 0372's off-ball credit-assignment gap.
 *
 * ACCEPTANCE GATE:
 * ADOPT the UIED/SAR schema pattern for GSE's data layer if a 2-week prototype converts nflverse + NGS into a single queryable play/frame schema with <1% row loss on joins; REJECT porting any OpenSTARLab model to NFL data.
 *
 * ADDITIVE utility. Not wired into any live ingestion path (wiring changes production data flow and is a NEEDS HUMAN CALL).
 * Ingest role: tracking post-processor (association + spatial gating + gap fill + UIED/SAR join audit). Live data: NO -- pure offline transforms over stored snapshots / synthetic fixtures.
 * Pure module: no I/O, no network, no credentials. Fail-closed: malformed input returns null.
 */

export const ARXIV_ID = "2502.02785v2" as const;
export const LANE = "tracking" as const;
export const VERDICT = "ADAPT" as const;

/** Numeric acceptance gate, verbatim from the record (evaluated offline on backtest data). */
export const ACCEPTANCE_GATE = `ADOPT the UIED/SAR schema pattern for GSE's data layer if a 2-week prototype converts nflverse + NGS into a single queryable play/frame schema with <1% row loss on joins; REJECT porting any OpenSTARLab model to NFL data.`;

/**
 * Disabled by default: the acceptance gate above requires live/backtest data not
 * available inside this module. Flip only after the gate is evaluated offline and
 * a human approves wiring into a live ingestion path.
 */
export const ENABLED = false;
/** Type guard for finite numbers (rejects NaN/Infinity/non-numbers). */
function isFiniteNumber(x: unknown): x is number {
  return typeof x === "number" && Number.isFinite(x);
}

/** 2D field-coordinate point with timestamp. */
export interface TrackPoint {
  x: number;
  y: number;
  t: number;
}

/** Assignment of one track row to one detection column. */
export interface Assignment {
  row: number;
  col: number;
  cost: number;
}

/**
 * Cosine distance between identity embedding vectors (0 = identical direction).
 * Fail-closed: null on mismatched lengths, non-finite entries, or zero norms.
 */
export function cosineDistance(a: number[], b: number[]): number | null {
  if (!Array.isArray(a) || !Array.isArray(b) || a.length === 0 || a.length !== b.length) return null;
  let dot = 0;
  let na = 0;
  let nb = 0;
  for (let i = 0; i < a.length; i++) {
    const av = a[i] as number;
    const bv = b[i] as number;
    if (!isFiniteNumber(av) || !isFiniteNumber(bv)) return null;
    dot += av * bv;
    na += av * av;
    nb += bv * bv;
  }
  if (na === 0 || nb === 0) return null;
  return 1 - dot / (Math.sqrt(na) * Math.sqrt(nb));
}

/**
 * Field-coordinate spatial gate: true when two detections are within maxDistM
 * meters on the field plane. Replaces the paper's fixed-camera assumption.
 */
export function fieldCoordinateGate(
  p1: { x: number; y: number },
  p2: { x: number; y: number },
  maxDistM: number,
): boolean | null {
  if (!isFiniteNumber(p1.x) || !isFiniteNumber(p1.y)) return null;
  if (!isFiniteNumber(p2.x) || !isFiniteNumber(p2.y)) return null;
  if (!isFiniteNumber(maxDistM) || maxDistM < 0) return null;
  return Math.hypot(p1.x - p2.x, p1.y - p2.y) <= maxDistM;
}

/**
 * Jersey-number-aware ReID connector score: the auxiliary number-classification
 * head's OCR confidence, flipped when the decoded digits disagree.
 */
export function jerseyNumberMatchScore(ocrConfidence: number, digitsAgree: boolean): number | null {
  if (!isFiniteNumber(ocrConfidence) || ocrConfidence < 0 || ocrConfidence > 1) return null;
  return digitsAgree ? ocrConfidence : 1 - ocrConfidence;
}

/**
 * Greedy bipartite assignment over a tracklet-to-detection cost matrix,
 * minimizing total cost one row at a time. Null on ragged/non-finite matrices.
 */
export function greedyBipartiteAssignment(cost: number[][]): Assignment[] | null {
  if (!Array.isArray(cost) || cost.length === 0) return null;
  const first = cost[0];
  if (!first || first.length === 0) return null;
  const nCols = first.length;
  for (const row of cost) {
    if (!Array.isArray(row) || row.length !== nCols || !row.every(isFiniteNumber)) return null;
  }
  const used = new Set<number>();
  const out: Assignment[] = [];
  for (let r = 0; r < cost.length; r++) {
    const row = cost[r] as number[];
    let best = -1;
    let bestC = Infinity;
    for (let c = 0; c < nCols; c++) {
      const v = row[c] as number;
      if (!used.has(c) && v < bestC) {
        bestC = v;
        best = c;
      }
    }
    if (best < 0) return null;
    used.add(best);
    out.push({ row: r, col: best, cost: bestC });
  }
  return out;
}

/** Linear interpolation of a tracklet across a detection gap (before.t < t < after.t). */
export function interpolateTrackletGap(before: TrackPoint, after: TrackPoint, t: number): TrackPoint | null {
  if (!isFiniteNumber(before.x) || !isFiniteNumber(before.y) || !isFiniteNumber(before.t)) return null;
  if (!isFiniteNumber(after.x) || !isFiniteNumber(after.y) || !isFiniteNumber(after.t)) return null;
  if (!isFiniteNumber(t) || !(before.t < t && t < after.t)) return null;
  const f = (t - before.t) / (after.t - before.t);
  return { x: before.x + f * (after.x - before.x), y: before.y + f * (after.y - before.y), t };
}

export interface UiedPlayEvent {
  playId: string;
  eventTs: number;
  eventType: string;
}

export interface UiedTrackingFrame {
  playId: string;
  frameTs: number;
  x: number;
  y: number;
}

export interface UiedSarJoinedRow {
  playId: string;
  eventTs: number;
  frameTs: number;
  timeDeltaSec: number;
  eventType: string;
  x: number;
  y: number;
}

export interface UiedSarJoinSummary {
  totalEvents: number;
  matchedEvents: number;
  unmatchedEvents: number;
  rowLossRate: number;
  passesJoinLossGate: boolean;
  joinedRows: UiedSarJoinedRow[];
}

/**
 * UIED/SAR unified play-to-frame schema join validator (arXiv:2502.02785v2 acceptance gate: rowLossRate < 0.01).
 */
export function joinUiedSarPlayFrames(
  events: readonly UiedPlayEvent[],
  frames: readonly UiedTrackingFrame[],
  maxAlignTolSec = 0.1,
): UiedSarJoinSummary | null {
  if (
    !Array.isArray(events) ||
    !Array.isArray(frames) ||
    events.length === 0 ||
    !isFiniteNumber(maxAlignTolSec) ||
    maxAlignTolSec < 0
  ) {
    return null;
  }

  const byPlay = new Map<string, UiedTrackingFrame[]>();
  for (const fr of frames) {
    if (!fr || typeof fr.playId !== "string" || !isFiniteNumber(fr.frameTs) || !isFiniteNumber(fr.x) || !isFiniteNumber(fr.y)) {
      return null;
    }
    const arr = byPlay.get(fr.playId) ?? [];
    arr.push(fr);
    byPlay.set(fr.playId, arr);
  }

  const joinedRows: UiedSarJoinedRow[] = [];
  let unmatchedEvents = 0;

  for (const ev of events) {
    if (!ev || typeof ev.playId !== "string" || typeof ev.eventType !== "string" || !isFiniteNumber(ev.eventTs)) {
      return null;
    }
    const candidates = byPlay.get(ev.playId) ?? [];
    let bestFrame: UiedTrackingFrame | null = null;
    let bestDelta = Infinity;
    for (const fr of candidates) {
      const d = Math.abs(fr.frameTs - ev.eventTs);
      if (d <= maxAlignTolSec && d < bestDelta) {
        bestDelta = d;
        bestFrame = fr;
      }
    }
    if (bestFrame === null) {
      unmatchedEvents++;
    } else {
      joinedRows.push({
        playId: ev.playId,
        eventTs: ev.eventTs,
        frameTs: bestFrame.frameTs,
        timeDeltaSec: bestDelta,
        eventType: ev.eventType,
        x: bestFrame.x,
        y: bestFrame.y,
      });
    }
  }

  const rowLossRate = unmatchedEvents / events.length;
  return {
    totalEvents: events.length,
    matchedEvents: joinedRows.length,
    unmatchedEvents,
    rowLossRate,
    passesJoinLossGate: rowLossRate < 0.01,
    joinedRows,
  };
}

export interface DenseFrameRewardResult {
  perFrameRewards: number[];
  sumRewards: number;
  terminalDeltaEpa: number;
  conservationResidual: number;
}

/**
 * Potential-based dense per-frame delta-EPA reward shaping (arXiv:2502.02785v2 SAR reward shaping):
 *   r_t = gamma * Phi_{t+1} - Phi_t for intermediate steps, with terminal anchor so sum(r_t) = terminalDeltaEpa when gamma = 1.
 */
export function shapeDensePerFrameEpaRewards(
  frameEpaPotentials: readonly number[],
  terminalDeltaEpa: number,
  discountGamma = 1.0,
): DenseFrameRewardResult | null {
  if (
    !Array.isArray(frameEpaPotentials) ||
    frameEpaPotentials.length < 2 ||
    !frameEpaPotentials.every(isFiniteNumber) ||
    !isFiniteNumber(terminalDeltaEpa) ||
    !isFiniteNumber(discountGamma) ||
    discountGamma <= 0 ||
    discountGamma > 1
  ) {
    return null;
  }

  const rewards: number[] = [];
  const lastIdx = frameEpaPotentials.length - 1;
  for (let i = 0; i < lastIdx - 1; i++) {
    const phiT = frameEpaPotentials[i] as number;
    const phiNext = frameEpaPotentials[i + 1] as number;
    rewards.push(discountGamma * phiNext - phiT);
  }
  const phiPenult = frameEpaPotentials[lastIdx - 1] as number;
  const terminalTarget = (frameEpaPotentials[0] as number) + terminalDeltaEpa;
  rewards.push(discountGamma * terminalTarget - phiPenult);

  const sumRewards = rewards.reduce((a, b) => a + b, 0);
  return {
    perFrameRewards: rewards,
    sumRewards,
    terminalDeltaEpa,
    conservationResidual: Math.abs(sumRewards - terminalDeltaEpa),
  };
}
