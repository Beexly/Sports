import startingLineupsRaw from "@/lib/nfl-analytics/starting-lineups-snapshot.json";

interface StartingLineupGameEntry {
  readonly matchup?: string;
  readonly awayTeam?: string;
  readonly homeTeam?: string;
  readonly status?: string;
  readonly kickoffUtc?: string;
}

interface StartingLineupsShape {
  readonly games?: readonly StartingLineupGameEntry[];
}

const SNAPSHOT = startingLineupsRaw as StartingLineupsShape;
const FINISHED_OR_LIVE_STATUS_RE = /FINAL|IN_PROGRESS|LIVE|POST/i;

function normMatchup(raw?: string | null): string {
  return (raw ?? "").trim().toUpperCase().replace(/\s+/g, " ");
}

function normTeam(raw?: string | null): string {
  return (raw ?? "").trim().toUpperCase();
}

function findMatchedGame(
  matchup?: string | null,
  team?: string | null,
): StartingLineupGameEntry | undefined {
  const games = SNAPSHOT.games ?? [];
  const targetMatchup = normMatchup(matchup);
  if (targetMatchup) {
    const byMatchup = games.find((g) => normMatchup(g.matchup) === targetMatchup);
    if (byMatchup) return byMatchup;
  }
  const targetTeam = normTeam(team);
  if (targetTeam) {
    return games.find(
      (g) => normTeam(g.awayTeam) === targetTeam || normTeam(g.homeTeam) === targetTeam,
    );
  }
  return undefined;
}

function hasAnyFutureScheduledGame(nowMs: number): boolean {
  const games = SNAPSHOT.games ?? [];
  return games.some((g) => {
    if (FINISHED_OR_LIVE_STATUS_RE.test(g.status ?? "")) return false;
    const ms = g.kickoffUtc ? Date.parse(g.kickoffUtc) : Number.NaN;
    return Number.isFinite(ms) && ms > nowMs;
  });
}

/**
 * Returns true only when a game has not finished and (while the slate week is active)
 * has not kicked off yet. Unlisted custom fixtures fail-open so isolated test data renders.
 */
export function isUpcomingNflMatchup(
  matchup?: string | null,
  team?: string | null,
  nowMs: number = Date.now(),
): boolean {
  const game = findMatchedGame(matchup, team);
  if (!game) return true;

  if (FINISHED_OR_LIVE_STATUS_RE.test(game.status ?? "")) {
    return false;
  }

  if (hasAnyFutureScheduledGame(nowMs) && game.kickoffUtc) {
    const kickoffMs = Date.parse(game.kickoffUtc);
    if (Number.isFinite(kickoffMs) && kickoffMs <= nowMs) {
      return false;
    }
  }

  return true;
}

export function filterUpcomingNflRows<
  T extends { readonly matchup?: string | null; readonly team?: string | null },
>(rows: readonly T[], nowMs: number = Date.now()): T[] {
  return rows.filter((row) => isUpcomingNflMatchup(row.matchup, row.team, nowMs));
}
