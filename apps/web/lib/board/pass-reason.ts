/**
 * Why a game appears on the board with no published pick — ONE definition, two
 * call sites.
 *
 * `/board` renders these rows in two separate lanes: the Pass List
 * (`loadBoardPasses`, ./passes.ts) and Gated Today (`loadBoardState`,
 * ./state.ts). Both lanes can describe the SAME game on the same request.
 *
 * They previously derived the reason independently, and had already drifted:
 * the Pass List checked market depth AND evidence health, while Gated Today
 * checked only market depth. A game with healthy books but poor evidence health
 * therefore read "Evidence health below publish threshold." in one lane and a
 * different reason in the other, simultaneously, on one page. Two stories about
 * one game is the sort of thing a reader is entitled to notice.
 *
 * Sharing the function makes that drift impossible rather than merely fixed.
 *
 * WHAT THESE ROWS ARE, and why the wording is load-bearing. They come from a
 * `picks: { none: ... }` query — a game is here because no published pick
 * EXISTS for it, not because anything evaluated it and declined. The UI frames
 * them as passes ("Pass List", "Gated Today", "Scored, published, and passed"),
 * and a pass reads as a decision, so this string is the only thing standing
 * between "our pipeline never reached this game" and a public claim that we
 * considered it and said no.
 *
 * The first two branches name a real deficiency readable off the game row, so
 * they are honest statements about why nothing could be priced. The third
 * cannot be: with adequate depth and adequate evidence, an absent pick means
 * nothing reached the model — the generator may not have run, may have errored,
 * or may not cover this sport.
 *
 * It previously read "No pick cleared the publish threshold", asserting the
 * opposite: that a judgement was made and the pick fell short. That is the
 * collapse /board/gate teaches against and /integrity claims we prevent — a
 * considered refusal and a silent disappearance are different facts, and only
 * one of them says anything about the game.
 *
 * These three strings were originally /board/gate's own vocabulary ("Not
 * evaluated", "Market depth below publish threshold", "Evidence health below
 * publish threshold"), chosen so one distinction was named in one set of words
 * across both surfaces. The humanizer pass replaced them with plain English and
 * AGENTS.md now BANS the originals as customer copy. The distinction they
 * existed to carry is unchanged and still load-bearing: each string names a
 * real, observable deficiency, or says plainly that nothing scored the game.
 * None of them claims a judgement. Reword freely; never let a rewording imply
 * the game was considered and declined.
 *
 * NOT for rows backed by a real `gateDecision`. Those carry `decision.reason`,
 * which IS a genuine judgement — but it is OPERATOR text, written by the
 * ingestion publisher, and it embeds the held selection and internal flag
 * names. It must never be rendered verbatim on a public surface; see
 * `publicGateReason` below, which keeps the judgement and removes the leak.
 */

/** Market depth below which no honest two-sided price can be formed. */
export const MIN_BOOKMAKER_COVERAGE = 3;

/** Evidence-health floor, matching the publish pipeline's own threshold. */
export const MIN_DATA_QUALITY_SCORE = 70;

/**
 * What a PUBLIC board row may say about a held market — ONE definition, every
 * public lane.
 *
 * `decision.reason` is written by the ingestion publisher, not by this app:
 * `packages/ingestion-pipeline/src/process-sport.ts` stores
 * `Pick held unpublished (SPREAD <team> <line>): PUBLIC_PICKS_ENABLED gate
 * closed; ... fiveStageReceipt.schemaVersion must be ...` and truncates it at
 * 240 characters. That string was rendered verbatim on /picks, /board and
 * /api/board/state, which published three things nobody meant to publish:
 *
 *   1. the sealed member selection and line, inside the parentheses;
 *   2. internal gate variable names (`PUBLIC_PICKS_ENABLED`, `schemaVersion`);
 *   3. a sentence cut mid-token (`... schemaVersion m`), because the writer's
 *      240-char bound is length-, not word-aware.
 *
 * AGENTS.md bans internal flags and leaked paid picks on public surfaces, and
 * the two-doctrines board promises Zone 2 carries the reason "in plain
 * language". This function is that promise: it keeps the fact ("held before
 * publication") and the most specific honest cause, and drops everything that is
 * operator vocabulary or paid content.
 *
 * NOT a silent rewrite of genuine plain-English refusals. A reason with none
 * of the internal markers (e.g. "Line within market efficiency band; model
 * conviction below publishing threshold") passes through verbatim, because
 * that IS a real judgement rendered in customer words.
 */
const INTERNAL_REASON_MARKERS =
  /pick held unpublished|publication blocked|PUBLIC_PICKS_ENABLED|fiveStageReceipt|schemaVersion|emission gate|sealed pregame verdict|walk-forward/i;

export function publicGateReason(raw: string | null | undefined): string {
  const text = (raw ?? "").trim();
  if (!text) return "We haven't scored this game yet.";
  if (!INTERNAL_REASON_MARKERS.test(text)) return text;

  // First matching cause wins, and the order must mirror the WRITER's blocking
  // order (`publication-gate.ts` `blockedBy`), which runs global -> specific:
  // the env switch, then the emission gate, then this game's verdict, then this
  // market's receipt.
  //
  // It previously ran specific -> generic, so the most specific cause won. On
  // production 2026-11-29 that attributed a GLOBAL pause to 13 individual games:
  // every held row carried "PUBLIC_PICKS_ENABLED gate closed; ... no sealed
  // pregame verdict ...", the reader was told "we don't have a final pregame call
  // on this game yet", and the rows still shipped an edgeIndex of 52-80 — the
  // model HAD scored them. A per-game data gap and a site-wide release pause are
  // different facts; naming the wrong one invents a deficiency the game does not
  // have. When release is paused, that is what every held row must say, because
  // it is the cause that is true for every held row.
  //
  // None of these branches may reconstruct the selection or the raw gate text.
  if (/PUBLIC_PICKS_ENABLED/i.test(text)) {
    return "Held before publication: public release is paused right now.";
  }
  if (/emission gate/i.test(text)) {
    return "Held before publication: this market hasn't cleared our final release check.";
  }
  if (/no sealed pregame verdict/i.test(text)) {
    return "Held before publication: we don't have a final pregame call on this game yet.";
  }
  if (/fiveStageReceipt|schemaVersion/i.test(text)) {
    return "Held before publication: the pregame receipt for this market isn't finalized.";
  }
  return "Held before publication: it did not clear every publish gate.";
}

export function unevaluatedPassReason(
  bookmakerCoverageMax: number,
  dataQualityScore: number,
): string {
  if (bookmakerCoverageMax < MIN_BOOKMAKER_COVERAGE) {
    return "Not enough sportsbooks are pricing this game yet.";
  }
  if (dataQualityScore < MIN_DATA_QUALITY_SCORE) {
    return "We don't have enough reliable data on this one.";
  }
  return "We haven't scored this game yet.";
}
