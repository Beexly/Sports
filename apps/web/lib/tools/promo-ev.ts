import {
  classifyOfferBonusKind,
  deriveOfferVerdict,
  estimateOfferEv,
  MEASURED_OFFER_ECONOMICS_CONSTANTS,
  type OfferEconomics,
} from "../promotions/economics";
import {
  isValidDecimalOdds,
  noVigFairProbabilities,
  vigPercentage,
} from "./betting-math";

/**
 * Pure sportsbook promo expected-value (EV) formulas.
 *
 * All four calculators return plain numbers (or null on invalid input)
 * plus a plain-math formula string rendered next to the result.
 * Zero I/O, zero network calls, zero affiliate links, zero outcome claims.
 */

export type PromoMode =
  | "bonus-bet-snr"
  | "profit-boost"
  | "second-chance"
  | "deposit-match";

export const PROMO_EV_FORMULAS = {
  bonusBetSnr:
    "EV_cash = (odds - 1) * q_fair * stake\nconversion% = 100 * (EV_cash / stake)\nhold% = 100 * (sum(1 / market_odds) - 1)",
  profitBoost:
    "boost_profit = min(stake_eff * (odds - 1) * boost_rate, cap)\nEV = q_fair * (base_profit + boost_profit) - (1 - q_fair) * stake_eff",
  secondChance:
    "refund_cash = min(stake * refund_rate, max_refund) * snr_rate\nEV = q_fair * stake * (odds - 1) + (1 - q_fair) * (refund_cash - stake)",
  depositMatch:
    "bonus = min(deposit * match_rate, max_bonus)\nhandle = rollover * basis\nEV_net = bonus - handle * hold_drag_rate",
} as const;

export const PROMO_EV_METHOD_NOTE =
  "These formulas evaluate promotional terms strictly from the numbers you supply. Two-way market conversion uses proportional de-vigging; deposit rollover uses linear hold drag on required handle. No outcome is promised.";

function roundTo(value: number, digits: number): number {
  const scale = 10 ** digits;
  return Math.round(value * scale) / scale;
}

// ---------------------------------------------------------------------------
// 1. Bonus Bet (Stake Not Returned / SNR)
// ---------------------------------------------------------------------------

export interface BonusBetSnrInput {
  readonly stake: number;
  readonly decimalOdds: number;
  /** Optional explicit fair win probability in (0, 1). Overrides two-way de-vig if supplied. */
  readonly fairProb?: number | null;
  /** Optional opposing side decimal odds (> 1) to compute proportional no-vig probability and market hold. */
  readonly opposingDecimalOdds?: number | null;
}

export interface BonusBetSnrResult {
  readonly stake: number;
  readonly decimalOdds: number;
  readonly fairProb: number;
  readonly fairHoldPct: number;
  readonly expectedCashValue: number;
  readonly conversionEfficiencyPct: number;
  readonly formula: string;
}

export function calculateBonusBetSnr(input: BonusBetSnrInput): BonusBetSnrResult | null {
  const { stake, decimalOdds, fairProb, opposingDecimalOdds } = input;
  if (!Number.isFinite(stake) || stake <= 0) return null;
  if (!isValidDecimalOdds(decimalOdds)) return null;

  const hasOpposing = opposingDecimalOdds !== undefined && opposingDecimalOdds !== null;
  if (hasOpposing && !isValidDecimalOdds(opposingDecimalOdds)) {
    return null;
  }

  let resolvedFairProb: number;
  let fairHoldPct: number;

  if (fairProb !== undefined && fairProb !== null) {
    if (!Number.isFinite(fairProb) || fairProb <= 0 || fairProb >= 1) return null;
    resolvedFairProb = fairProb;
    if (hasOpposing) {
      const vig = vigPercentage([decimalOdds, opposingDecimalOdds!]);
      if (vig === null) return null;
      fairHoldPct = vig;
    } else {
      fairHoldPct = ((1 / decimalOdds) / resolvedFairProb - 1) * 100;
    }
  } else if (hasOpposing) {
    const devig = noVigFairProbabilities([decimalOdds, opposingDecimalOdds!]);
    const vig = vigPercentage([decimalOdds, opposingDecimalOdds!]);
    if (devig === null || vig === null) return null;
    resolvedFairProb = devig[0]!;
    fairHoldPct = vig;
  } else {
    return null;
  }

  const expectedCashValue = (decimalOdds - 1) * resolvedFairProb * stake;
  const conversionEfficiencyPct = (expectedCashValue / stake) * 100;

  const formula =
    `EV_cash = (${decimalOdds.toFixed(4)} - 1) * ${resolvedFairProb.toFixed(4)} * $${stake.toFixed(2)} = $${expectedCashValue.toFixed(2)}\n` +
    `conversion% = 100 * ($${expectedCashValue.toFixed(2)} / $${stake.toFixed(2)}) = ${conversionEfficiencyPct.toFixed(2)}%\n` +
    `fair_hold% = ${fairHoldPct.toFixed(2)}%`;

  return {
    stake: roundTo(stake, 2),
    decimalOdds: roundTo(decimalOdds, 6),
    fairProb: roundTo(resolvedFairProb, 6),
    fairHoldPct: roundTo(fairHoldPct, 4),
    expectedCashValue: roundTo(expectedCashValue, 4),
    conversionEfficiencyPct: roundTo(conversionEfficiencyPct, 4),
    formula,
  };
}

// ---------------------------------------------------------------------------
// 2. Profit Boost (% boost on profit, optional max stake & winnings cap)
// ---------------------------------------------------------------------------

export interface ProfitBoostInput {
  readonly stake: number;
  readonly decimalOdds: number;
  readonly fairProb: number;
  readonly boostPct: number;
  readonly maxStake?: number | null;
  /** Optional cap on extra profit added by the boost (in dollars). */
  readonly maxWinningsCap?: number | null;
}

export interface ProfitBoostResult {
  readonly effectiveStake: number;
  readonly stakeCapped: boolean;
  readonly winningsCapped: boolean;
  readonly decimalOdds: number;
  readonly effectiveDecimalOdds: number;
  readonly baseWinProfit: number;
  readonly boostExtraProfit: number;
  readonly totalWinProfit: number;
  readonly expectedValue: number;
  readonly evPerDollar: number;
  readonly unboostedEv: number;
  readonly boostValueAdded: number;
  readonly formula: string;
}

export function calculateProfitBoost(input: ProfitBoostInput): ProfitBoostResult | null {
  const { stake, decimalOdds, fairProb, boostPct, maxStake, maxWinningsCap } = input;
  if (!Number.isFinite(stake) || stake <= 0) return null;
  if (!isValidDecimalOdds(decimalOdds)) return null;
  if (!Number.isFinite(fairProb) || fairProb < 0 || fairProb > 1) return null;
  if (!Number.isFinite(boostPct) || boostPct < 0) return null;
  if (maxStake !== undefined && maxStake !== null && (!Number.isFinite(maxStake) || maxStake <= 0)) {
    return null;
  }
  if (
    maxWinningsCap !== undefined &&
    maxWinningsCap !== null &&
    (!Number.isFinite(maxWinningsCap) || maxWinningsCap < 0)
  ) {
    return null;
  }

  const stakeCapped = maxStake !== undefined && maxStake !== null && stake > maxStake;
  const effectiveStake = maxStake !== undefined && maxStake !== null ? Math.min(stake, maxStake) : stake;

  const baseWinProfit = effectiveStake * (decimalOdds - 1);
  const uncappedExtra = baseWinProfit * (boostPct / 100);
  const winningsCapped =
    maxWinningsCap !== undefined && maxWinningsCap !== null && uncappedExtra > maxWinningsCap;
  const boostExtraProfit =
    maxWinningsCap !== undefined && maxWinningsCap !== null
      ? Math.min(uncappedExtra, maxWinningsCap)
      : uncappedExtra;

  const totalWinProfit = baseWinProfit + boostExtraProfit;
  const effectiveDecimalOdds = 1 + totalWinProfit / effectiveStake;
  const expectedValue = fairProb * totalWinProfit - (1 - fairProb) * effectiveStake;
  const evPerDollar = expectedValue / effectiveStake;
  const unboostedEv = effectiveStake * (fairProb * decimalOdds - 1);
  const boostValueAdded = expectedValue - unboostedEv;

  const formula =
    `base_profit = $${effectiveStake.toFixed(2)} * (${decimalOdds.toFixed(4)} - 1) = $${baseWinProfit.toFixed(2)}\n` +
    `boost_extra = $${boostExtraProfit.toFixed(2)}${winningsCapped ? " (capped)" : ""} -> eff_decimal = ${effectiveDecimalOdds.toFixed(4)}\n` +
    `EV = ${fairProb.toFixed(4)} * $${totalWinProfit.toFixed(2)} - ${(1 - fairProb).toFixed(4)} * $${effectiveStake.toFixed(2)} = $${expectedValue.toFixed(2)}`;

  return {
    effectiveStake: roundTo(effectiveStake, 2),
    stakeCapped,
    winningsCapped,
    decimalOdds: roundTo(decimalOdds, 6),
    effectiveDecimalOdds: roundTo(effectiveDecimalOdds, 6),
    baseWinProfit: roundTo(baseWinProfit, 4),
    boostExtraProfit: roundTo(boostExtraProfit, 4),
    totalWinProfit: roundTo(totalWinProfit, 4),
    expectedValue: roundTo(expectedValue, 4),
    evPerDollar: roundTo(evPerDollar, 6),
    unboostedEv: roundTo(unboostedEv, 4),
    boostValueAdded: roundTo(boostValueAdded, 4),
    formula,
  };
}

// ---------------------------------------------------------------------------
// 3. Second-Chance / No-Sweat Bet
// ---------------------------------------------------------------------------

export interface SecondChanceInput {
  readonly stake: number;
  readonly decimalOdds: number;
  readonly fairProb: number;
  /** Expected cash conversion percentage of the refund bonus bet (0-100). */
  readonly snrConversionPct: number;
  /** Percentage of stake refunded as a bonus bet if the wager loses (default 100). */
  readonly refundPct?: number | null;
  /** Optional cap on refund bonus-bet face value ($). */
  readonly maxRefund?: number | null;
}

export interface SecondChanceResult {
  readonly stake: number;
  readonly decimalOdds: number;
  readonly fairProb: number;
  readonly snrConversionPct: number;
  readonly refundFaceValue: number;
  readonly refundCashValue: number;
  readonly refundCapped: boolean;
  readonly expectedValue: number;
  readonly evPerDollar: number;
  readonly unpromoEv: number;
  readonly promoLift: number;
  readonly formula: string;
}

export function calculateSecondChanceBet(input: SecondChanceInput): SecondChanceResult | null {
  const { stake, decimalOdds, fairProb, snrConversionPct, maxRefund } = input;
  const refundPct = input.refundPct ?? 100;

  if (!Number.isFinite(stake) || stake <= 0) return null;
  if (!isValidDecimalOdds(decimalOdds)) return null;
  if (!Number.isFinite(fairProb) || fairProb < 0 || fairProb > 1) return null;
  if (!Number.isFinite(snrConversionPct) || snrConversionPct < 0 || snrConversionPct > 100) {
    return null;
  }
  if (!Number.isFinite(refundPct) || refundPct < 0 || refundPct > 100) return null;
  if (maxRefund !== undefined && maxRefund !== null && (!Number.isFinite(maxRefund) || maxRefund < 0)) {
    return null;
  }

  const rawRefundFace = stake * (refundPct / 100);
  const refundCapped = maxRefund !== undefined && maxRefund !== null && rawRefundFace > maxRefund;
  const refundFaceValue =
    maxRefund !== undefined && maxRefund !== null ? Math.min(rawRefundFace, maxRefund) : rawRefundFace;
  const refundCashValue = refundFaceValue * (snrConversionPct / 100);

  const winProfit = stake * (decimalOdds - 1);
  const lossNet = refundCashValue - stake;
  const expectedValue = fairProb * winProfit + (1 - fairProb) * lossNet;
  const evPerDollar = expectedValue / stake;
  const unpromoEv = stake * (fairProb * decimalOdds - 1);
  const promoLift = expectedValue - unpromoEv;

  const formula =
    `refund_cash = $${refundFaceValue.toFixed(2)} * ${(snrConversionPct / 100).toFixed(4)} = $${refundCashValue.toFixed(2)}\n` +
    `EV = ${fairProb.toFixed(4)} * $${winProfit.toFixed(2)} + ${(1 - fairProb).toFixed(4)} * ($${refundCashValue.toFixed(2)} - $${stake.toFixed(2)}) = $${expectedValue.toFixed(2)}`;

  return {
    stake: roundTo(stake, 2),
    decimalOdds: roundTo(decimalOdds, 6),
    fairProb: roundTo(fairProb, 6),
    snrConversionPct: roundTo(snrConversionPct, 4),
    refundFaceValue: roundTo(refundFaceValue, 4),
    refundCashValue: roundTo(refundCashValue, 4),
    refundCapped,
    expectedValue: roundTo(expectedValue, 4),
    evPerDollar: roundTo(evPerDollar, 6),
    unpromoEv: roundTo(unpromoEv, 4),
    promoLift: roundTo(promoLift, 4),
    formula,
  };
}

// ---------------------------------------------------------------------------
// 4. Deposit Match with Rollover Requirement
// ---------------------------------------------------------------------------

export type RolloverBasis = "deposit-plus-bonus" | "bonus-only";

export interface DepositMatchInput {
  readonly depositAmount: number;
  readonly matchPct: number;
  readonly rolloverMultiple: number;
  readonly avgHoldDragPct: number;
  readonly maxBonusCap?: number | null;
  readonly rolloverBasis?: RolloverBasis;
  /** Cash conversion percentage of bonus credit before rollover hold drag (default 100 for cash, 70 for site credit / free play). */
  readonly bonusConversionPct?: number;
  /** True when the bonus is issued as free-play / bonus-bet credit (`take-if-cash` verdict semantics). */
  readonly isFreePlayCredit?: boolean;
}

export interface DepositMatchResult {
  readonly depositAmount: number;
  readonly bonusAmount: number;
  readonly bonusConversionPct: number;
  readonly convertedBonusValue: number;
  readonly isFreePlayCredit: boolean;
  readonly bonusCapped: boolean;
  readonly rolloverBasis: RolloverBasis;
  readonly rolloverMultiple: number;
  readonly requiredHandle: number;
  readonly avgHoldDragPct: number;
  readonly expectedHoldDrag: number;
  readonly expectedNetValue: number;
  readonly effectiveRoiOnDepositPct: number;
  readonly breakevenHoldPct: number | null;
  readonly formula: string;
}

export function calculateDepositMatchRollover(
  input: DepositMatchInput,
): DepositMatchResult | null {
  const { depositAmount, matchPct, rolloverMultiple, avgHoldDragPct, maxBonusCap } = input;
  const rolloverBasis: RolloverBasis = input.rolloverBasis ?? "deposit-plus-bonus";
  const bonusConversionPct = input.bonusConversionPct ?? 100;
  const isFreePlayCredit = input.isFreePlayCredit ?? false;

  if (!Number.isFinite(depositAmount) || depositAmount <= 0) return null;
  if (!Number.isFinite(matchPct) || matchPct < 0) return null;
  if (!Number.isFinite(rolloverMultiple) || rolloverMultiple < 0) return null;
  if (!Number.isFinite(avgHoldDragPct) || avgHoldDragPct < 0 || avgHoldDragPct >= 100) {
    return null;
  }
  if (!Number.isFinite(bonusConversionPct) || bonusConversionPct <= 0 || bonusConversionPct > 100) {
    return null;
  }
  if (
    maxBonusCap !== undefined &&
    maxBonusCap !== null &&
    (!Number.isFinite(maxBonusCap) || maxBonusCap < 0)
  ) {
    return null;
  }

  const rawBonus = depositAmount * (matchPct / 100);
  const bonusCapped = maxBonusCap !== undefined && maxBonusCap !== null && rawBonus > maxBonusCap;
  const bonusAmount =
    maxBonusCap !== undefined && maxBonusCap !== null ? Math.min(rawBonus, maxBonusCap) : rawBonus;
  const convertedBonusValue = bonusAmount * (bonusConversionPct / 100);

  const rolloverBase = rolloverBasis === "bonus-only" ? bonusAmount : depositAmount + bonusAmount;
  const requiredHandle = rolloverMultiple * rolloverBase;
  const expectedHoldDrag = requiredHandle * (avgHoldDragPct / 100);
  const expectedNetValue = convertedBonusValue - expectedHoldDrag;
  const effectiveRoiOnDepositPct = (expectedNetValue / depositAmount) * 100;
  const breakevenHoldPct = requiredHandle > 0 ? (convertedBonusValue / requiredHandle) * 100 : null;

  const basisLabel =
    rolloverBasis === "bonus-only"
      ? `$${bonusAmount.toFixed(2)}`
      : `($${depositAmount.toFixed(2)} + $${bonusAmount.toFixed(2)})`;
  const bonusValueLabel =
    bonusConversionPct < 100
      ? `($${bonusAmount.toFixed(2)} * ${(bonusConversionPct / 100).toFixed(2)} = $${convertedBonusValue.toFixed(2)})`
      : `$${bonusAmount.toFixed(2)}`;
  const formula =
    `bonus = $${bonusAmount.toFixed(2)}${bonusCapped ? " (capped)" : ""}${bonusConversionPct < 100 ? ` @ ${bonusConversionPct.toFixed(0)}% credit conversion` : ""}\n` +
    `handle = ${rolloverMultiple}x * ${basisLabel} = $${requiredHandle.toFixed(2)}\n` +
    `EV_net = ${bonusValueLabel} - ($${requiredHandle.toFixed(2)} * ${(avgHoldDragPct / 100).toFixed(4)}) = $${expectedNetValue.toFixed(2)}`;

  return {
    depositAmount: roundTo(depositAmount, 2),
    bonusAmount: roundTo(bonusAmount, 4),
    bonusConversionPct: roundTo(bonusConversionPct, 4),
    convertedBonusValue: roundTo(convertedBonusValue, 4),
    isFreePlayCredit,
    bonusCapped,
    rolloverBasis,
    rolloverMultiple: roundTo(rolloverMultiple, 4),
    requiredHandle: roundTo(requiredHandle, 4),
    avgHoldDragPct: roundTo(avgHoldDragPct, 4),
    expectedHoldDrag: roundTo(expectedHoldDrag, 4),
    expectedNetValue: roundTo(expectedNetValue, 4),
    effectiveRoiOnDepositPct: roundTo(effectiveRoiOnDepositPct, 4),
    breakevenHoldPct: breakevenHoldPct === null ? null : roundTo(breakevenHoldPct, 4),
    formula,
  };
}

export interface PromoCalculatorPreset {
  readonly targetMode: "bonus-bet-snr" | "deposit-match";
  readonly bonusUsd: number;
  readonly depositAmount: number;
  readonly matchPct: number;
  readonly maxBonusCap: number;
  readonly rolloverMultiple: number;
  readonly avgHoldDragPct: number;
  readonly rolloverBasis: RolloverBasis;
  readonly bonusConversionPct: number;
  readonly isFreePlayCredit: boolean;
  readonly snrStake: number;
  readonly snrOddsAmerican: string;
  readonly snrManualFairProbPct: string;
  readonly conversionRate: number;
}

export interface BridgedOfferSummaryResult {
  readonly economics: OfferEconomics;
  readonly preset: PromoCalculatorPreset;
  readonly depositRolloverBreakdown: DepositMatchResult;
  readonly nonCashConversionHaircutUsd: number;
  readonly reconciledTotalEvUsd: number;
  readonly measuredConstants: typeof MEASURED_OFFER_ECONOMICS_CONSTANTS;
}

function parseQualifyingDepositUsd(summary: string): number | null {
  const prefixMatch =
    /\bdeposit(?:\s+of)?\s+(?:at\s+least\s+)?\$\s?([\d,]+(?:\.\d{2})?)(?![\d,.])(?!\s*(?:match|bonus|welcome|free|back|credit))/i.exec(
      summary,
    );
  if (prefixMatch?.[1]) {
    const val = Number(prefixMatch[1].replace(/,/g, ""));
    if (Number.isFinite(val) && val > 0) return val;
  }
  const suffixMatch =
    /\$\s?([\d,]+(?:\.\d{2})?)(?![\d,.])\s+(?:min(?:imum)?\.?\s+|qualifying\s+|initial\s+|first\s+)?deposit\b(?!\s*(?:match|bonus|welcome|free|back|credit))/i.exec(
      summary,
    );
  if (suffixMatch?.[1]) {
    const val = Number(suffixMatch[1].replace(/,/g, ""));
    if (Number.isFinite(val) && val > 0) return val;
  }
  return null;
}

/**
 * Bridges public promotion text (`estimateOfferEv` + `classifyOfferBonusKind`) directly into
 * structured `/tools/promo-ev` calculator inputs & rollover breakdown (`calculateDepositMatchRollover`),
 * preserving exact stated `bonusUsd`, qualifying deposit (when stated), conversion rate, and rollover multiple.
 */
export function bridgeOfferSummaryToPromoEv(
  summary: string,
): BridgedOfferSummaryResult | null {
  const economics = estimateOfferEv(summary);
  if (!economics) return null;

  const explicitNoRollover = economics.note.startsWith("explicit no-rollover");
  const kind = classifyOfferBonusKind(summary, explicitNoRollover);
  const qualifyingDeposit = parseQualifyingDepositUsd(summary);
  const depositAmount = qualifyingDeposit !== null ? qualifyingDeposit : economics.bonusUsd;
  const matchPct = roundTo((economics.bonusUsd / depositAmount) * 100, 4);
  const bonusConversionPct = roundTo(kind.conversion * 100, 2);

  const depositRolloverBreakdown = calculateDepositMatchRollover({
    depositAmount,
    matchPct,
    maxBonusCap: economics.bonusUsd,
    rolloverMultiple: economics.rollover,
    avgHoldDragPct: economics.holdUsed * 100,
    rolloverBasis: "bonus-only",
    bonusConversionPct,
    isFreePlayCredit: kind.isFreePlay,
  })!;

  const nonCashConversionHaircutUsd = roundTo(
    economics.bonusUsd * (1 - kind.conversion),
    4,
  );
  const reconciledTotalEvUsd = roundTo(depositRolloverBreakdown.expectedNetValue, 2);

  const preset: PromoCalculatorPreset = {
    targetMode:
      kind.isFreePlay && explicitNoRollover
        ? "bonus-bet-snr"
        : "deposit-match",
    bonusUsd: economics.bonusUsd,
    depositAmount,
    matchPct,
    maxBonusCap: economics.bonusUsd,
    rolloverMultiple: economics.rollover,
    avgHoldDragPct: roundTo(economics.holdUsed * 100, 2),
    rolloverBasis: "bonus-only",
    bonusConversionPct,
    isFreePlayCredit: kind.isFreePlay,
    snrStake: economics.bonusUsd,
    snrOddsAmerican: "+250",
    snrManualFairProbPct: String(roundTo((kind.conversion / 2.5) * 100, 4)),
    conversionRate: kind.conversion,
  };

  return {
    economics,
    preset,
    depositRolloverBreakdown,
    nonCashConversionHaircutUsd,
    reconciledTotalEvUsd,
    measuredConstants: MEASURED_OFFER_ECONOMICS_CONSTANTS,
  };
}

/**
 * Reverse bridge: maps a structured `DepositMatchResult` from `/tools/promo-ev` back into
 * the canonical `OfferEconomics` shape (`evPer100`, `verdict`, `note`) used on `/promotions`.
 */
export function depositMatchToOfferEconomics(
  result: DepositMatchResult,
): OfferEconomics {
  const bonusUsd = result.bonusAmount;
  const holdUsed = roundTo(result.avgHoldDragPct / 100, 4);
  const effectiveRollsOnBonus =
    bonusUsd > 0 ? roundTo(result.requiredHandle / bonusUsd, 4) : 0;
  const evPer100 =
    bonusUsd > 0 ? roundTo((result.expectedNetValue / bonusUsd) * 100, 2) : 0;
  const verdict = deriveOfferVerdict(evPer100, result.isFreePlayCredit);
  const note =
    effectiveRollsOnBonus === 0
      ? `explicit no-rollover; ${result.bonusConversionPct >= 100 ? "full conversion" : `${Math.round(result.bonusConversionPct)} % free-play conversion`}`
      : `${effectiveRollsOnBonus}x effective bonus rollover at ${result.avgHoldDragPct.toFixed(1)} % hold consumes ${(effectiveRollsOnBonus * holdUsed * 100).toFixed(0)} % of the bonus`;

  return {
    evPer100: evPer100 === 0 ? 0 : evPer100,
    bonusUsd: roundTo(bonusUsd, 2),
    rollover: effectiveRollsOnBonus,
    holdUsed,
    verdict,
    note,
  };
}


