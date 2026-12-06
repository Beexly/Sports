import { filterUpcomingNflRows, isUpcomingNflMatchup } from "@/lib/nfl-analytics/live-game-filter";
import type { PropMarketType, PropsHitRatesSnapshot } from "@/lib/nfl-analytics/types";

export const FREE_PROPS_PREVIEW_LIMIT = 3;
export const FREE_OPTIMIZER_MAX_LINEUPS = 3;

export function normalizePropPlayerKey(raw: string): string {
  return raw
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\b(jr|sr|ii|iii|iv)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * Selects up to `maxPlayers` items from a ranked list such that every selected
 * item belongs to a distinct player name. Guarantees <= `maxPlayers` items
 * AND <= `maxPlayers` distinct names.
 */
export function selectUniquePlayerProps<T>(
  rows: readonly T[],
  getPlayerName: (row: T) => string,
  maxPlayers: number = FREE_PROPS_PREVIEW_LIMIT,
): T[] {
  const cap = Math.max(0, Math.floor(maxPlayers));
  if (cap === 0 || rows.length === 0) return [];

  const seen = new Set<string>();
  const out: T[] = [];

  for (const row of rows) {
    const key = normalizePropPlayerKey(getPlayerName(row));
    if (!key || seen.has(key)) continue;
    seen.add(key);
    out.push(row);
    if (out.length >= cap) break;
  }

  return out;
}

export interface PropsHitRateSnapshotView {
  readonly snapshot: PropsHitRatesSnapshot;
  readonly isPaidMember: boolean;
  readonly totalPropCount: number;
  readonly hiddenPropCount: number;
}

/**
 * Server-side preparation for `PropsHitRateBoard`. Strips finished games and,
 * for non-members, trims the serialized payload down to at most 3 props
 * spanning 3 distinct player names so paid rows never enter the public HTML or
 * client bundle.
 */
export function buildPropsHitRateSnapshotForViewer(
  rawSnapshot: PropsHitRatesSnapshot,
  isPaidMember: boolean,
  nowMs: number = Date.now(),
): PropsHitRateSnapshotView {
  const sortedLiveRows = [...filterUpcomingNflRows(rawSnapshot.rows, nowMs)].sort(
    (a, b) => b.evPct - a.evPct || b.l5Rate - a.l5Rate,
  );
  const liveTeams = rawSnapshot.teams.filter((t) => isUpcomingNflMatchup(undefined, t, nowMs));

  if (isPaidMember) {
    return {
      snapshot: {
        ...rawSnapshot,
        rows: sortedLiveRows,
        teams: liveTeams,
      },
      isPaidMember: true,
      totalPropCount: sortedLiveRows.length,
      hiddenPropCount: 0,
    };
  }

  const freeRows = selectUniquePlayerProps(
    sortedLiveRows,
    (r) => r.name,
    FREE_PROPS_PREVIEW_LIMIT,
  );
  const freeTeamSet = new Set(freeRows.map((r) => r.team));
  const freePropTypeSet = new Set<PropMarketType>(freeRows.map((r) => r.propType));
  const freeBookSet = new Set(freeRows.map((r) => r.book));

  const freeTeams = liveTeams.filter((t) => freeTeamSet.has(t));
  const freePropTypes = rawSnapshot.propTypes.filter((pt) => freePropTypeSet.has(pt));
  const freeBooks = rawSnapshot.books.filter((bk) => freeBookSet.has(bk));

  return {
    snapshot: {
      ...rawSnapshot,
      rows: freeRows,
      teams: freeTeams,
      propTypes: freePropTypes,
      books: freeBooks,
    },
    isPaidMember: false,
    totalPropCount: sortedLiveRows.length,
    hiddenPropCount: Math.max(0, sortedLiveRows.length - freeRows.length),
  };
}
