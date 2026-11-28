/**
 * PREGAME LANE LAW: a public pass row describes a PREGAME decision, so the
 * live board carries only fixtures that have not kicked off yet.
 *
 * Named 2026-11-28 after reading the live board on a Saturday afternoon. Of 96
 * Zone-2 rows, 57 were games already under way or final — 34 of them college
 * football, every one of them carrying "Fixture unconfirmed on official ESPN
 * scoreboard schedule" hours after it had kicked off. ESPN listed all 34; the
 * confirmer had matched them and refused them as `event_already_started`, and
 * the ingestion publisher stored the generic unconfirmed reason for that branch
 * too. Nothing filtered the lane by kickoff, so the board kept advertising
 * finished contests as "held before publication" and buried the 39 genuinely
 * upcoming fixtures underneath them.
 *
 * Both loaders are covered, for the reason this repo keeps rediscovering: the
 * Pass List (`./passes.ts`) and Gated Today (`./state.ts`) describe the SAME
 * fixtures on one page, and a rule applied to one lane is a rule the other lane
 * violates in public. The Gated Today FALLBACK query already read
 * `commenceTime > now`; the decision lane beside it did not, so the two paths
 * inside one loader disagreed about whether a started game belongs on the board.
 *
 * A row that leaves this lane is not hidden history: the game is still on
 * /matchups, and its settled result still lands on /record.
 */

/** A fixture is in the pregame lane while its kickoff is still in the future. */
export function isPreKickoff(commenceTime: Date | null | undefined, now: Date): boolean {
  if (!(commenceTime instanceof Date)) return true;
  const kickoff = commenceTime.getTime();
  if (!Number.isFinite(kickoff)) return true;
  return kickoff > now.getTime();
}

/**
 * Drop rows whose fixture has kicked off, keeping query order. Generic over the
 * `game.commenceTime` shape both loaders already carry, so one predicate serves
 * the Pass List and Gated Today rather than two spellings that can drift.
 */
export function dropKickedOffFixtures<T extends { game: { commenceTime?: Date | null } }>(
  rows: readonly T[],
  now: Date,
): T[] {
  return rows.filter((row) => isPreKickoff(row.game.commenceTime, now));
}