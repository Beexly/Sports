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

const QUALIFYING_PREFIX =
  /\b(?:bet|wager|stake|deposit|min(?:imum)?(?:\s+(?:bet|wager|deposit))?)\s+(?:at\s+least\s+)?\$\s?[\d,]+(?:\.\d{2})?(?!\s*(?:bonus|match|welcome|free|back|credit))/gi;
const QUALIFYING_SUFFIX =
  /\$\s?[\d,]+(?:\.\d{2})?\s+(?:min(?:imum)?\s+|qualifying\s+|initial\s+|first\s+)?(?:deposit|wager|bet|stake)\b(?!\s*(?:match|bonus|welcome|free|back|credit))/gi;
const AMOUNT = /\$\s?([\d,]+(?:\.\d{2})?)/g;
const ROLLOVER_BEFORE = /(\d{1,3})\s*(?:x|×|\*)\s*(?:rollover|playthrough|wagering|wager)/i;
const ROLLOVER_AFTER =
  /\b(?:rollover|playthrough|wagering(?:\s+requirement)?)(?:\s*(?:of|:|is))?\s*(\d{1,3})\s*(?:x|×|\*)\b/i;
const NO_ROLLOVER = /\b(?:no|zero|0x)\s*(?:rollover|playthrough|wagering|wager)\b/i;
const MENTIONS_ROLLOVER = /\b(?:rollover|playthrough|wagering\s+requirement)\b/i;
const UP_TO = /up to/i;

function maxAmount(text: string): number | null {
  const cleaned = text.replace(QUALIFYING_PREFIX, " ").replace(QUALIFYING_SUFFIX, " ");
  let best: number | null = null;
  for (const match of cleaned.matchAll(AMOUNT)) {
    const rawGroup = match[1];
    if (!rawGroup) continue;
    const value = Number(rawGroup.replace(/,/g, ""));
    if (!Number.isFinite(value) || value <= 0) continue;
    if (best === null || value > best) best = value;
  }
  return best;
}

/**
 * Price an offer from its public summary text.
 *
 * Returns `null` when no bonus dollar amount is stated (qualifying wagers/deposits like "Bet $5", "$100 deposit", or
 * "(min $10)" do not count as bonus value) or when rollover is mentioned without a parseable multiplier. Constants
 * match `docs/OFFERS.md` (`SPORTS_HOLD = 0.05`, `CASINO_HOLD = 0.045`, non-cash bonus conversion `0.70`).
 */
export function estimateOfferEv(summary: string): OfferEconomics | null {
  if (!summary || summary.trim().length === 0) return null;

  const bonusUsd = maxAmount(summary);
  if (bonusUsd === null) return null;

  const rolloverRaw = summary.match(ROLLOVER_BEFORE)?.[1] ?? summary.match(ROLLOVER_AFTER)?.[1];
  const explicitNoRollover = NO_ROLLOVER.test(summary) && !rolloverRaw;
  if (!rolloverRaw && !explicitNoRollover && MENTIONS_ROLLOVER.test(summary)) {
    return null;
  }
  const rollover = rolloverRaw ? Math.max(1, Number(rolloverRaw)) : 1;
  const effectiveRolls = explicitNoRollover ? 0 : rollover;

  const isCasino = /casino|slots|table games/i.test(summary);
  const holdUsed = isCasino ? CASINO_HOLD : SPORTS_HOLD;
  const isFreePlay = /free bet|free play|bonus bet|site credit/i.test(summary);
  const isCash = /\bcash\b/i.test(summary) || (explicitNoRollover && !isFreePlay);
  const conversion = isCash ? CASH_CONVERSION : FREE_PLAY_CONVERSION;

  // per $100 of bonus, so offers of different sizes compare directly
  const evPer100 = Math.round((conversion - effectiveRolls * holdUsed) * 100 * 100) / 100;

  const verdict: OfferEconomics["verdict"] =
    evPer100 <= 0 ? "avoid" : isFreePlay ? "take-if-cash" : evPer100 >= 40 ? "take" : "marginal";

  const note = explicitNoRollover
    ? `explicit no-rollover; full conversion${isCasino ? " (casino)" : ""}`
    : rollover === 1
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
