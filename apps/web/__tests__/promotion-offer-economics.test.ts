/**
 * Offer economics — the parse must be conservative and the verdict must move in the right direction.
 */

import { describe, expect, it } from "vitest";
import { estimateOfferEv } from "@/lib/promotions/economics";

describe("estimateOfferEv", () => {
  it("returns null when the summary states no dollar amount", () => {
    expect(estimateOfferEv("Bet $5, get a bonus")).toBeNull();
    expect(estimateOfferEv("")).toBeNull();
  });

  it("prices a no-rollover cash welcome as the best offer shape", () => {
    const result = estimateOfferEv("$1,000 welcome bonus, no rollover");
    expect(result).not.toBeNull();
    expect(result!.rollover).toBe(0);
    expect(result!.evPer100).toBe(100);
    expect(result!.verdict).toBe("take");
  });

  it("charges every rollover against the hold", () => {
    const light = estimateOfferEv("$500 bonus, 3x rollover");
    const heavy = estimateOfferEv("$500 bonus, 14x rollover");
    expect(light!.evPer100).toBeGreaterThan(heavy!.evPer100);
    expect(heavy!.evPer100).toBeLessThanOrEqual(0);
    expect(heavy!.verdict).toBe("avoid");
  });

  it("applies the measured casino hold (0.045 vs 0.05 sports per docs/OFFERS.md) and flags heavy casino rollover", () => {
    const sports = estimateOfferEv("$1,000 bonus, 10x rollover");
    const casinoSameRoll = estimateOfferEv("$1,000 casino bonus, 10x rollover");
    const casino35x = estimateOfferEv("$2,000 casino bonus, 35x rollover");
    expect(sports!.holdUsed).toBe(0.05);
    expect(casinoSameRoll!.holdUsed).toBe(0.045);
    expect(casino35x!.evPer100).toBe(-87.5);
    expect(casino35x!.evPer100).toBeLessThan(sports!.evPer100);
    expect(casino35x!.verdict).toBe("avoid");
  });

  it("converts free play at a discount instead of counting it as cash", () => {
    const cash = estimateOfferEv("$100 cash bonus");
    const freeBet = estimateOfferEv("$100 free bet");
    expect(cash!.rollover).toBe(1);
    expect(freeBet!.rollover).toBe(1);
    expect(freeBet!.evPer100).toBeLessThan(cash!.evPer100);
    expect(freeBet!.verdict).toBe("take-if-cash");
  });

  it("reads the largest stated amount, so a capped offer prices at its ceiling", () => {
    const result = estimateOfferEv("100% match up to $1,000 (min $10)");
    expect(result!.bonusUsd).toBe(1000);
  });

  it("ignores a larger qualifying deposit when pricing a smaller reward", () => {
    const result = estimateOfferEv("Deposit $500 to get a $100 bonus");
    expect(result).not.toBeNull();
    expect(result!.bonusUsd).toBe(100);

    const depositGet = estimateOfferEv("Deposit $1,000, get a $500 bonus");
    expect(depositGet!.bonusUsd).toBe(500);

    const depositOf = estimateOfferEv("Deposit of $1,000, get a $500 bonus");
    expect(depositOf?.bonusUsd).toBe(500);

    const suffixDeposit = estimateOfferEv("$50 bonus with a $100 deposit");
    expect(suffixDeposit!.bonusUsd).toBe(50);

    const depositMatch = estimateOfferEv("$250 deposit match");
    expect(depositMatch!.bonusUsd).toBe(250);

    expect(estimateOfferEv("Deposit $100, get a bonus")).toBeNull();
    expect(estimateOfferEv("Min. $10, get a bonus")).toBeNull();
  });

  it("parses reversed, decimal, and multi-digit rollovers ('rollover 35x', '14.0x', '1000x', '1.5x'), '0x rollover', and unquantified clauses", () => {
    const reversed = estimateOfferEv("$1,000 cash bonus, rollover 35x");
    expect(reversed).not.toBeNull();
    expect(reversed!.rollover).toBe(35);
    expect(reversed!.verdict).toBe("avoid");

    const decimalTrap = estimateOfferEv("$500 bonus, 14.0x rollover");
    expect(decimalTrap).not.toBeNull();
    expect(decimalTrap!.rollover).toBe(14);
    expect(decimalTrap!.evPer100).toBe(0);
    expect(decimalTrap!.verdict).toBe("avoid");

    const fourDigitTrap = estimateOfferEv("$500 bonus, 1000x rollover");
    expect(fourDigitTrap).not.toBeNull();
    expect(fourDigitTrap!.rollover).toBe(1000);
    expect(fourDigitTrap!.evPer100).toBeLessThan(0);
    expect(fourDigitTrap!.verdict).toBe("avoid");

    const fractionalBefore = estimateOfferEv("$500 bonus, 1.5x rollover");
    expect(fractionalBefore).not.toBeNull();
    expect(fractionalBefore!.rollover).toBe(1.5);
    expect(fractionalBefore!.evPer100).toBe(62.5);

    const fractionalAfter = estimateOfferEv("$500 bonus, rollover: 1.5x");
    expect(fractionalAfter).not.toBeNull();
    expect(fractionalAfter!.rollover).toBe(1.5);
    expect(fractionalAfter!.evPer100).toBe(62.5);

    const zeroRoll = estimateOfferEv("$500 bonus, 0x rollover");
    expect(zeroRoll).not.toBeNull();
    expect(zeroRoll!.rollover).toBe(0);
    expect(zeroRoll!.evPer100).toBe(100);
    expect(zeroRoll!.verdict).toBe("take");

    const freeBetNoRoll = estimateOfferEv("$100 free bet, no rollover");
    expect(freeBetNoRoll).not.toBeNull();
    expect(freeBetNoRoll!.rollover).toBe(0);
    expect(freeBetNoRoll!.evPer100).toBe(70);
    expect(freeBetNoRoll!.verdict).toBe("take-if-cash");
    expect(freeBetNoRoll!.note).toContain("70 % free-play conversion");
    expect(freeBetNoRoll!.note).not.toContain("full conversion");

    const pluralQuantified = estimateOfferEv("$500 bonus, wagering requirements: 20x");
    expect(pluralQuantified).not.toBeNull();
    expect(pluralQuantified!.rollover).toBe(20);

    const wagerAfter = estimateOfferEv("$500 bonus, wager 35x");
    expect(wagerAfter).not.toBeNull();
    expect(wagerAfter!.rollover).toBe(35);
    expect(wagerAfter!.verdict).toBe("avoid");

    const multiClauseRoll = estimateOfferEv("$500 bonus: deposit 0x rollover, bonus 20x rollover");
    expect(multiClauseRoll).not.toBeNull();
    expect(multiClauseRoll!.rollover).toBe(20);
    expect(multiClauseRoll!.verdict).toBe("avoid");

    const adjQualifiedBonusRoll = estimateOfferEv("$500 bonus: deposit 0x rollover, 20x bonus rollover");
    expect(adjQualifiedBonusRoll).not.toBeNull();
    expect(adjQualifiedBonusRoll!.rollover).toBe(20);
    expect(adjQualifiedBonusRoll!.verdict).toBe("avoid");

    const casinoQualifiedRoll = estimateOfferEv("$2,000 bonus, 35x casino rollover");
    expect(casinoQualifiedRoll).not.toBeNull();
    expect(casinoQualifiedRoll!.rollover).toBe(35);
    expect(casinoQualifiedRoll!.holdUsed).toBe(0.045);
    expect(casinoQualifiedRoll!.evPer100).toBe(-87.5);
    expect(casinoQualifiedRoll!.verdict).toBe("avoid");

    const freeBetCashWinnings = estimateOfferEv("$100 free bet, winnings paid in cash, no rollover");
    expect(freeBetCashWinnings).not.toBeNull();
    expect(freeBetCashWinnings!.rollover).toBe(0);
    expect(freeBetCashWinnings!.evPer100).toBe(70);
    expect(freeBetCashWinnings!.verdict).toBe("take-if-cash");
    expect(freeBetCashWinnings!.note).toContain("70 % free-play conversion");

    const casinoFracHalfUp = estimateOfferEv("$100 casino bonus, 0.5x rollover");
    expect(casinoFracHalfUp).not.toBeNull();
    expect(casinoFracHalfUp!.evPer100).toBe(67.75);

    const depositRange = estimateOfferEv("Deposit between $10 and $1,000 to get a $100 bonus");
    expect(depositRange).not.toBeNull();
    expect(depositRange!.bonusUsd).toBe(100);

    expect(estimateOfferEv("$500 bonus, rollover applies")).toBeNull();
    expect(estimateOfferEv("$500 bonus, wagering requirements apply")).toBeNull();
    expect(
      estimateOfferEv("$500 bonus: no deposit rollover, wagering requirements apply to bonus"),
    ).toBeNull();
    expect(
      estimateOfferEv("$500 bonus: deposit 0x rollover, wagering requirements apply to bonus"),
    ).toBeNull();
  });
});

describe("toPublicPromotion offerEconomics shape (TASK-108 Step 2)", () => {
  const basePromo = {
    id: "promo_1",
    slug: "welcome-bonus",
    sportsbookKey: "draftkings",
    operatorName: "DraftKings Sportsbook",
    headline: "Welcome Bonus",
    offerSummary: "$1,000 welcome bonus, no rollover",
    offerCategory: "welcome",
    affiliateUrl: null,
    termsUrl: "https://www.galaxysportsedge.com/terms",
    promoCode: "WELCOME",
    eligibleStates: ["NJ", "PA"],
    restrictedStates: [],
    minimumAge: 21,
    disclosureText: "21+ only. Affiliate terms apply.",
    responsibleGamingText: "Gambling problem? Call 1-800-GAMBLER.",
    status: "ACTIVE",
    complianceStatus: "APPROVED",
    startsAt: null,
    expiresAt: null,
    createdAt: new Date("2026-11-01T00:00:00Z"),
    updatedAt: new Date("2026-11-01T00:00:00Z"),
  };

  it("omits offerEconomics when offerSummary states no bonus dollar amount and includes it when stated", async () => {
    const { vi } = await import("vitest");
    vi.resetModules();
    vi.doMock("@/lib/cockpit/operator-registry", () => ({
      OperatorRegistryError: class OperatorRegistryError extends Error {},
      assertPromoPublishAllowed: () => undefined,
      summarizeRegistry: () => ({ publishablePartners: 1 }),
    }));
    const { toPublicPromotion } = await import("@/lib/promotions/public-payload");

    const omitted = toPublicPromotion(
      { ...basePromo, offerSummary: "Bet $5, get a bonus" } as never,
      { now: new Date("2026-11-27T00:00:00Z") },
    );
    expect(omitted).not.toBeNull();
    expect("offerEconomics" in (omitted as object)).toBe(false);

    const included = toPublicPromotion(basePromo as never, {
      now: new Date("2026-11-27T00:00:00Z"),
    });
    expect(included?.offerEconomics?.evPer100).toBe(100);
    vi.doUnmock("@/lib/cockpit/operator-registry");
  });

  it("never emits offerEconomics on a compliance-dropped promotion", async () => {
    const { toPublicPromotion } = await import("@/lib/promotions/public-payload");
    const dropped = toPublicPromotion(
      { ...basePromo, disclosureText: "" } as never,
      { now: new Date("2026-11-27T00:00:00Z") },
    );
    expect(dropped).toBeNull();
  });

  it("bridges estimateOfferEv <-> calculateDepositMatchRollover two-way while preserving exact bonusUsd and rolloverMultiple", async () => {
    const { bridgeOfferSummaryToPromoEv, depositMatchToOfferEconomics } = await import(
      "@/lib/tools/promo-ev"
    );

    const exact500 = bridgeOfferSummaryToPromoEv("$500 bonus, 10x rollover");
    expect(exact500).not.toBeNull();
    expect(exact500!.depositRolloverBreakdown.bonusAmount).toBe(500);
    expect(exact500!.depositRolloverBreakdown.rolloverMultiple).toBe(10);
    expect(exact500!.depositRolloverBreakdown.requiredHandle).toBe(5000);
    expect(exact500!.preset.bonusUsd).toBe(500);
    expect(exact500!.preset.rolloverMultiple).toBe(10);
    expect((exact500!.reconciledTotalEvUsd / 500) * 100).toBeCloseTo(
      exact500!.economics.evPer100,
      2,
    );

    for (const summary of [
      "$1,000 welcome bonus, no rollover",
      "$1,500 bonus, 14x rollover",
      "$2,000 casino bonus, 35x rollover",
      "$100 free bet, no rollover",
      "$100 bonus bet",
      "Deposit $500 to get a $100 bonus",
    ]) {
      const bridged = bridgeOfferSummaryToPromoEv(summary);
      expect(bridged).not.toBeNull();
      expect(bridged!.depositRolloverBreakdown.bonusAmount).toBe(
        bridged!.economics.bonusUsd,
      );
      expect(bridged!.depositRolloverBreakdown.rolloverMultiple).toBe(
        bridged!.economics.rollover,
      );
      const netPer100 =
        (bridged!.reconciledTotalEvUsd / bridged!.economics.bonusUsd) * 100;
      expect(netPer100).toBeCloseTo(bridged!.economics.evPer100, 2);

      // Reverse bridge must produce exact evPer100 AND verdict parity across ALL bonus types!
      const reverse = depositMatchToOfferEconomics(bridged!.depositRolloverBreakdown);
      expect(reverse.evPer100).toBeCloseTo(bridged!.economics.evPer100, 2);
      expect(reverse.verdict).toBe(bridged!.economics.verdict);
    }

    // Qualifying deposit ("Deposit $500 to get a $100 bonus") preserves $500 deposit & 20% matchPct
    const qual500 = bridgeOfferSummaryToPromoEv("Deposit $500 to get a $100 bonus")!;
    expect(qual500.preset.depositAmount).toBe(500);
    expect(qual500.preset.matchPct).toBe(20);
    expect(qual500.preset.bonusUsd).toBe(100);
    expect(qual500.reconciledTotalEvUsd).toBe(65);
  });
});


