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
    expect(result!.rollover).toBe(1);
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

    const suffixDeposit = estimateOfferEv("$50 bonus with a $100 deposit");
    expect(suffixDeposit!.bonusUsd).toBe(50);

    const depositMatch = estimateOfferEv("$250 deposit match");
    expect(depositMatch!.bonusUsd).toBe(250);

    expect(estimateOfferEv("Deposit $100, get a bonus")).toBeNull();
  });

  it("parses reversed rollover syntax ('rollover 35x') and rejects unquantified rollover clauses", () => {
    const reversed = estimateOfferEv("$1,000 cash bonus, rollover 35x");
    expect(reversed).not.toBeNull();
    expect(reversed!.rollover).toBe(35);
    expect(reversed!.verdict).toBe("avoid");

    expect(estimateOfferEv("$500 bonus, rollover applies")).toBeNull();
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
});
