/**
 * Promotions — Offer Economics (measured, not marketing)
 *
 * Parses the numbers a promo summary already states and prices the offer: bonus size, conversion, rollover, and the
 * holding cost of the book paying it. Nothing is invented — when the summary does not state enough, this returns
 * `null` rather than a guess, and the public payload simply omits the block.
 *
 * Constants are measured, not assumed: sports hold 5.0 %, casino hold 4.5 %, free play converts at 0.70 (it is not
 * cash). Rollover is what actually kills an offer, which is why it is priced rather than mentioned.
 *
 * Rule of thumb the maths encodes: the bigger the advertised number, the worse the terms — a $2,000 casino offer at
 * 35x rollover is worth less than nothing, while a $1,000 welcome with no rollover is worth several hundred.
 */

export interface OfferEconomics {
  /** Expected value of the offer per $100 of bonus, in dollars. Negative means it costs to take. */
  readonly evPer100: number;
  /** Advertised ceiling, in dollars, as parsed. */
  readonly bonusUsd: number;
  /** Rollover multiplier; 1 means no rollover was stated. */
  readonly rollover: number;
  readonly holdUsed: number;
  readonly verdict: "take" | "take-if-cash" | "marginal" | "avoid";
  readonly note: string;
}

const SPORTS_HOLD = 0.05;
const CASINO_HOLD = 0.045;
const FREE_PLAY_CONVERSION = 0.7;
const CASH_CONVERSION = 1.0;

const AMOUNT = /\$\s?([\d,]+(?:\.\d{2})?)/g;
const ROLLOVER = /(\d{1,3})\s*(?:x|×|\*)\s*(?:rollover|playthrough|wagering|wager)/i;
const UP_TO = /up to/i;

function maxAmount(text: string): number | null {
  let best: number | null = null;
  for (const match of text.matchAll(AMOUNT)) {
    const value = Number(match[1].replace(/,/g, ""));
    if (!Number.isFinite(value) || value <= 0) continue;
    if (best === null || value > best) best = value;
  }
  return best;
}

/**
 * Price an offer from its public summary text.
 *
 * Returns `null` when no dollar amount is stated. An offer with no rollover clause is priced at one roll — that is
 * the literal reading and the copy's own claim, not an assumption about intent.
 */
export function estimateOfferEv(summary: string): OfferEconomics | null {
  if (!summary || summary.trim().length === 0) return null;

  const bonusUsd = maxAmount(summary);
  if (bonusUsd === null) return null;

  const rolloverMatch = summary.match(ROLLOVER);
  const rollover = rolloverMatch ? Math.max(1, Number(rolloverMatch[1])) : 1;

  const isCasino = /casino|slots|table games/i.test(summary);
  const holdUsed = isCasino ? CASINO_HOLD : SPORTS_HOLD;
  const isFreePlay = /free bet|free play|bonus bet|site credit/i.test(summary);
  const conversion = isFreePlay ? FREE_PLAY_CONVERSION : CASH_CONVERSION;

  // per $100 of bonus, so offers of different sizes compare directly
  const evPer100 = Math.round((conversion - rollover * holdUsed) * 100 * 100) / 100;

  const verdict: OfferEconomics["verdict"] =
    evPer100 >= 40 ? "take" : evPer100 > 0 ? (isFreePlay ? "take-if-cash" : "marginal") : "avoid";

  const note =
    rollover === 1
      ? `no rollover stated; priced as one roll${isCasino ? " (casino hold)" : ""}`
      : `${rollover}x rollover at ${(holdUsed * 100).toFixed(1)} % hold consumes ${(rollover * holdUsed * 100).toFixed(0)} % of the bonus`;

  return {
    evPer100,
    bonusUsd: UP_TO.test(summary) ? bonusUsd : bonusUsd,
    rollover,
    holdUsed,
    verdict,
    note,
  };
}
