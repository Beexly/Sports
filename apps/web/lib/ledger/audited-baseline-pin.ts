/**
 * Durable audited baseline pin for the official GSE ledger.
 *
 * Prevents Neon queries containing pre-cutoff legacy or voided rows from
 * overwriting the audited 2026-12-03 baseline while still accumulating every
 * verified post-cutoff official settlement additively.
 */

import {
  CALIBRATION_TARGET,
  calibrationGate,
  countWlp,
  isClvBacked,
  isOfficialPlay,
  isSettledResult,
  round2,
  unitProfit,
  type CalibrationGate,
  type OfficialPickRow,
  type SettledResult,
  type WlpCounts,
} from "./verify-math";

export const AUDITED_BASELINE_CUTOFF_ISO = "2026-12-03T06:11:06.933Z";

export const AUDITED_BASELINE_PIN = {
  wins: 38,
  losses: 13,
  pushes: 1,
  settled: 52,
  unitsTotal: 22.85,
  coveredPicks: 75,
  clvBackedSettled: 53,
} as const;

export interface AuditedPinPickRow extends OfficialPickRow {
  readonly id?: string | null;
  readonly settledAt?: string | null;
  readonly clvGradedAt?: string | null;
  readonly clvLockPrice?: number | null;
  readonly entryOdds?: number | null;
}

export interface PinnedOfficialLedger {
  readonly cutoffIso: string;
  readonly postCutoffSettledCount: number;
  readonly wlp: WlpCounts;
  readonly units: {
    readonly total: number;
    readonly coveredPicks: number;
  };
  readonly gate: CalibrationGate;
}

/** Parse DB or ISO timestamp strings as UTC epoch milliseconds. */
export function parseAuditTimestampMs(value: string | null | undefined): number | null {
  if (!value) return null;
  const trimmed = value.trim();
  if (trimmed.length === 0) return null;
  const iso = trimmed.includes("T") ? trimmed : trimmed.replace(" ", "T");
  const withZone = /Z$|[+-]\d{2}:?\d{2}$/.test(iso) ? iso : `${iso}Z`;
  const ms = Date.parse(withZone);
  return Number.isFinite(ms) ? ms : null;
}

function isStrictlyPostCutoff(
  settledAt: string | null | undefined,
  cutoffMs: number,
): boolean {
  const ms = parseAuditTimestampMs(settledAt);
  return ms !== null && ms > cutoffMs;
}

/** True when a row carries measured closing-line or closing-price CLV backing. */
export function hasMeasuredClv(
  row: Pick<OfficialPickRow, "clvCloseLine" | "clvClosePrice">,
): boolean {
  return isClvBacked(row.clvCloseLine, row.clvClosePrice);
}

/**
 * True when an official settled row qualifies for post-cutoff gate accumulation
 * either because it settled strictly after the audit cutoff or because its CLV
 * grade was backfilled strictly after the audit cutoff.
 */
export function qualifiesForPostCutoffGate(
  row: AuditedPinPickRow,
  cutoffMs: number,
): boolean {
  if (!isOfficialPlay(row) || !isSettledResult(row.result)) return false;
  if (!hasMeasuredClv(row)) return false;
  return (
    isStrictlyPostCutoff(row.settledAt, cutoffMs) ||
    isStrictlyPostCutoff(row.clvGradedAt, cutoffMs)
  );
}

/**
 * Anchor the official record on the audited 2026-12-03 baseline and add only
 * verified official settled plays whose settledAt is strictly after the cutoff.
 */
export function applyAuditedBaselinePin(
  officialSettledRows: readonly AuditedPinPickRow[],
  allOfficialRows: readonly AuditedPinPickRow[],
): PinnedOfficialLedger {
  const cutoffMs = parseAuditTimestampMs(AUDITED_BASELINE_CUTOFF_ISO);
  if (cutoffMs === null) {
    throw new Error("Invalid AUDITED_BASELINE_CUTOFF_ISO");
  }

  const postCutoffSettled = officialSettledRows.filter(
    (row) =>
      isOfficialPlay(row) &&
      isSettledResult(row.result) &&
      isStrictlyPostCutoff(row.settledAt, cutoffMs),
  );

  const postWlp = countWlp(postCutoffSettled.map((row) => row.result));
  let postUnits = 0;
  let postCovered = 0;
  for (const row of postCutoffSettled) {
    const entryPrice = row.clvLockPrice ?? row.entryOdds ?? null;
    const profit = unitProfit(row.result as SettledResult, entryPrice);
    if (profit !== null) {
      postUnits += profit;
      postCovered += 1;
    }
  }

  const wins = AUDITED_BASELINE_PIN.wins + postWlp.wins;
  const losses = AUDITED_BASELINE_PIN.losses + postWlp.losses;
  const pushes = AUDITED_BASELINE_PIN.pushes + postWlp.pushes;
  const settled = AUDITED_BASELINE_PIN.settled + postWlp.settled;
  const unitsTotal = round2(AUDITED_BASELINE_PIN.unitsTotal + postUnits);
  const coveredPicks = AUDITED_BASELINE_PIN.coveredPicks + postCovered;

  if (
    postCutoffSettled.length === 0 &&
    (wins < AUDITED_BASELINE_PIN.wins ||
      settled < AUDITED_BASELINE_PIN.settled ||
      unitsTotal < AUDITED_BASELINE_PIN.unitsTotal)
  ) {
    throw new Error(
      `Audited baseline floor violated with 0 post-cutoff plays: wins=${wins}, settled=${settled}, unitsTotal=${unitsTotal}`,
    );
  }

  // Each qualifying CLV-backed settlement is counted exactly once: pre-cutoff
  // settlements whose CLV existed at the audit remain represented solely in
  // AUDITED_BASELINE_PIN.clvBackedSettled, while settlements after the cutoff
  // or pre-cutoff settlements whose CLV was backfilled after the cutoff enter
  // postCutoffGateRows once (deduplicated by pick id when present).
  const seenGateIds = new Set<string>();
  const postCutoffGateRows: AuditedPinPickRow[] = [];
  for (const row of allOfficialRows) {
    if (!qualifiesForPostCutoffGate(row, cutoffMs)) continue;
    if (row.id) {
      if (seenGateIds.has(row.id)) continue;
      seenGateIds.add(row.id);
    }
    postCutoffGateRows.push(row);
  }
  const postGate = calibrationGate(postCutoffGateRows);
  const clvBackedSettled = AUDITED_BASELINE_PIN.clvBackedSettled + postGate.clvBackedSettled;
  const unlocked = clvBackedSettled >= CALIBRATION_TARGET;

  let postClvWins = 0;
  let postClvLosses = 0;
  for (const row of postCutoffGateRows) {
    // Pre-cutoff settlements are already counted in AUDITED_BASELINE_PIN.wins/losses.
    if (!isStrictlyPostCutoff(row.settledAt, cutoffMs)) continue;
    if (row.result === "WIN") postClvWins += 1;
    else if (row.result === "LOSS") postClvLosses += 1;
  }
  const totalDecided =
    AUDITED_BASELINE_PIN.wins + AUDITED_BASELINE_PIN.losses + postClvWins + postClvLosses;

  return {
    cutoffIso: AUDITED_BASELINE_CUTOFF_ISO,
    postCutoffSettledCount: postCutoffSettled.length,
    wlp: {
      wins,
      losses,
      pushes,
      settled,
    },
    units: {
      total: unitsTotal,
      coveredPicks,
    },
    gate: {
      clvBackedSettled,
      target: CALIBRATION_TARGET,
      unlocked,
      winRate:
        unlocked && totalDecided > 0
          ? (AUDITED_BASELINE_PIN.wins + postClvWins) / totalDecided
          : null,
    },
  };
}
