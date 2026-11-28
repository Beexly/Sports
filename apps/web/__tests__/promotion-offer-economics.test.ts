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

  it("applies the higher casino hold when the offer is a casino offer", () => {
    const sports = estimateOfferEv("$1,000 bonus, 10x rollover");
    const casino = estimateOfferEv("$1,000 casino bonus, 10x rollover");
    expect(casino!.holdUsed).toBeGreaterThan(sports!.holdUsed);
    expect(casino!.evPer100).toBeLessThan(sports!.evPer100);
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
});
