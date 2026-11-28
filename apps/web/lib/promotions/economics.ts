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
  /** Rollover multiplier; 0 means explicit no-rollover, 1 means no rollover was stated. */
  readonly rollover: number;
  readonly holdUsed: number;
  readonly verdict: "take" | "take-if-cash" | "marginal" | "avoid";
  readonly note: string;
}

const SPORTS_HOLD = 0.05;
const CASINO_HOLD = 0.045;
const FREE_PLAY_CONVERSION = 0.7;
const CASH_CONVERSION = 1.0;

export const MEASURED_OFFER_ECONOMICS_CONSTANTS = {
  sportsHold: SPORTS_HOLD,
  casinoHold: CASINO_HOLD,
  freePlayConversion: FREE_PLAY_CONVERSION,
  cashConversion: CASH_CONVERSION,
} as const;

const QUALIFYING_PREFIX =
  /\b(?:bet|wager|stake|place|deposit|min(?:imum)?\.?(?:\s+(?:bet|wager|deposit))?)(?:\s*(?:of|:|between|from))?\s+(?:at\s+least\s+|up\s+to\s+)?\$\s?[\d,]+(?:\.\d{2})?(?![\d,.])(?:\s*(?:and|to|-|\u2013|or)\s*\$\s?[\d,]+(?:\.\d{2})?(?![\d,.]))?(?!\s*(?:bonus|match|welcome|free|back|credit))/gi;
const QUALIFYING_SUFFIX =
  /\$\s?[\d,]+(?:\.\d{2})?(?![\d,.])\s+(?:min(?:imum)?\.?\s+|qualifying\s+|initial\s+|first\s+)?(?:deposit|wager|bet|stake)\b(?!\s*(?:match|bonus|welcome|free|back|credit))/gi;
const AMOUNT = /\$\s?([\d,]+(?:\.\d{2})?)/g;
const ROLLOVER_QUALIFIER =
  "(?:(?:bonus|deposit|casino|sports(?:book)?|total|combined|play|through|wagering)\\s+){0,2}";
const ROLLOVER_NOUN = "(?:rollovers?|playthroughs?|wagering(?:\\s+requirements?)?|wagers?)";
const ROLLOVER_BEFORE = new RegExp(
  `(?<![\\d.])(\\d{1,5}(?:\\.\\d+)?)\\s*(?:x|\\u00d7|\\*)\\s*${ROLLOVER_QUALIFIER}${ROLLOVER_NOUN}\\b`,
  "gi",
);
const ROLLOVER_AFTER =
  /\b(?:rollovers?|playthroughs?|wagering(?:\s+requirements?)?|wagers?)(?:\s*(?:of|:|is))?\s*(?<![\d.])(\d{1,5}(?:\.\d+)?)\s*(?:x|\u00d7|\*)(?!\w)/gi;
const NO_ROLLOVER = new RegExp(
  `\\b(?:no|zero|(?<![\\d.])0(?:\\.0+)?\\s*(?:x|\\u00d7|\\*))\\s*${ROLLOVER_QUALIFIER}${ROLLOVER_NOUN}\\b`,
  "i",
);
const MENTIONS_ROLLOVER =
  /\b(?:rollovers?|playthroughs?|wagering(?:\s+requirements?)?|wagers?\s+(?:requirements?|applies|required|before\s+withdrawal))\b/i;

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

function maxRollover(text: string): number | null {
  let best: number | null = null;
  for (const rx of [ROLLOVER_BEFORE, ROLLOVER_AFTER]) {
    for (const match of text.matchAll(rx)) {
      const rawGroup = match[1];
      if (rawGroup === undefined) continue;
      const value = Number(rawGroup);
      if (!Number.isFinite(value) || value < 0) continue;
      if (best === null || value > best) best = value;
    }
  }
  return best;
}

export interface OfferBonusClassification {
  readonly isCasino: boolean;
  readonly isFreePlay: boolean;
  readonly isCash: boolean;
  readonly holdUsed: number;
  readonly conversion: number;
}

/**
 * Single source of truth for classifying casino vs sports hold and cash vs free-play conversion.
 */
export function classifyOfferBonusKind(
  summary: string,
  explicitNoRollover = false,
): OfferBonusClassification {
  const isCasino = /casino|slots|table games/i.test(summary);
  const holdUsed = isCasino ? CASINO_HOLD : SPORTS_HOLD;
  const isFreePlay = /free bet|free play|bonus bet|site credit/i.test(summary);
  const isCash = !isFreePlay && (/\bcash\b/i.test(summary) || explicitNoRollover);
  const conversion = isCash ? CASH_CONVERSION : FREE_PLAY_CONVERSION;
  return {
    isCasino,
    isFreePlay,
    isCash,
    holdUsed,
    conversion,
  };
}

export function deriveOfferVerdict(
  evPer100: number,
  isFreePlay: boolean,
): OfferEconomics["verdict"] {
  return evPer100 <= 0
    ? "avoid"
    : isFreePlay
      ? "take-if-cash"
      : evPer100 >= 40
        ? "take"
        : "marginal";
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

  const unquantifiedRemainder = summary
    .replace(ROLLOVER_BEFORE, " ")
    .replace(ROLLOVER_AFTER, " ")
    .replace(new RegExp(NO_ROLLOVER.source, "gi"), " ");
  if (MENTIONS_ROLLOVER.test(unquantifiedRemainder)) {
    return null;
  }

  const parsedRollover = maxRollover(summary);
  const explicitNoRollover =
    parsedRollover === 0 || (NO_ROLLOVER.test(summary) && parsedRollover === null);
  const rollover = explicitNoRollover ? 0 : parsedRollover !== null ? parsedRollover : 1;
  const effectiveRolls = rollover;

  const { isCasino, isFreePlay, isCash, holdUsed, conversion } = classifyOfferBonusKind(
    summary,
    explicitNoRollover,
  );

  // per $100 of bonus, so offers of different sizes compare directly
  const rawEv = Math.round((conversion - effectiveRolls * holdUsed) * 100 * 100) / 100;
  const evPer100 = rawEv === 0 ? 0 : rawEv;

  const verdict = deriveOfferVerdict(evPer100, isFreePlay);

  const note = explicitNoRollover
    ? `explicit no-rollover; ${isCash ? "full conversion" : `${Math.round(conversion * 100)} % free-play conversion`}${isCasino ? " (casino)" : ""}`
    : parsedRollover === null
      ? `no rollover stated; priced as one roll${isCasino ? " (casino hold)" : ""}`
      : `${rollover}x rollover at ${(holdUsed * 100).toFixed(1)} % hold consumes ${(rollover * holdUsed * 100).toFixed(0)} % of the bonus`;

  return {
    evPer100,
    bonusUsd,
    rollover,
    holdUsed,
    verdict,
    note,
  };
}
