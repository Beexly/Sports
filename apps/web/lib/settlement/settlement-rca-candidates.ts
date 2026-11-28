import {
  expandTeamMatchTokens,
  teamTokensMatch,
  type PendingPick,
  type TrustedFinal,
} from "@/lib/data-sources/free-settlement";

export type SettlementRcaCandidate = {
  readonly home: string;
  readonly away: string;
  readonly score: string;
  readonly startIso: string | null;
  readonly confirmation: TrustedFinal["confirmation"];
};

const UTC_DAY_MS = 24 * 60 * 60 * 1000;

function daysApartIso(a: string, b: string): number {
  const ta = Date.parse(a.slice(0, 10));
  const tb = Date.parse(b.slice(0, 10));
  if (Number.isNaN(ta) || Number.isNaN(tb)) return Number.POSITIVE_INFINITY;
  return Math.abs(ta - tb) / UTC_DAY_MS;
}

function sideTouches(pickSide: string, f: TrustedFinal): boolean {
  const tokens = expandTeamMatchTokens(pickSide);
  const finalTokens = [
    ...expandTeamMatchTokens(f.home.name),
    ...expandTeamMatchTokens(f.away.name),
    f.home.abbr.toLowerCase().replace(/[^a-z0-9]/g, ""),
    f.away.abbr.toLowerCase().replace(/[^a-z0-9]/g, ""),
  ].filter(Boolean);
  return tokens.some((t) => finalTokens.some((ft) => teamTokensMatch(t, ft)));
}

/** Finals within two days that touch EITHER team of the pick (diagnostic, not grading). */
export function candidateFinalsFor(
  pick: PendingPick,
  finals: readonly TrustedFinal[],
  limit = 4,
): SettlementRcaCandidate[] {
  return finals
    .filter((f) => daysApartIso(f.date, pick.gameDateIso) <= 2)
    .filter((f) => sideTouches(pick.homeTeam, f) || sideTouches(pick.awayTeam, f))
    .slice(0, limit)
    .map((f) => ({
      home: f.home.name,
      away: f.away.name,
      score: `${f.home.score}-${f.away.score}`,
      startIso: f.startIso ?? null,
      confirmation: f.confirmation,
    }));
}
