// @vitest-environment node
/**
 * Kickoff-aware storefront copy — the public pack copy must never hardcode a
 * relative date ("Today 3:00 PM ET") and must never keep selling a pregame
 * deliverable once the primetime game has kicked off.
 */
import { describe, it, expect } from "vitest";
import { LIVE_PACKAGE_CATALOG } from "./catalog";
import {
  PRIMETIME_KICKOFF_TOKEN,
  applyStorefrontPackCopy,
  formatPrimetimeKickoffEt,
  resolvePrimetimePhase,
  resolveStorefrontPackCopy,
} from "./slate-aware-copy";

const PREGAME = new Date("2026-11-27T19:00:00Z"); // one hour before DEN @ PIT
const STARTED = new Date("2026-11-27T20:30:00Z"); // 30 minutes after kickoff

function allCopy(packs: readonly ReturnType<typeof resolveStorefrontPackCopy>[]): string {
  return packs
    .flatMap((pack) => [
      pack.title,
      pack.subtitle,
      pack.description,
      ...pack.highlights,
      pack.badge ?? "",
    ])
    .join(" | ");
}

describe("slate-aware storefront copy", () => {
  it("formats the primetime kickoff from the calendar, never from a hardcoded string", () => {
    expect(formatPrimetimeKickoffEt("2026-11-27T20:00:00Z")).toBe("Fri Nov 27, 3:00 PM ET");
    expect(formatPrimetimeKickoffEt("not-a-date")).toBeNull();
  });

  it("reads the phase off the slate calendar", () => {
    expect(resolvePrimetimePhase(PREGAME)).toBe("pregame");
    expect(resolvePrimetimePhase(STARTED)).toBe("started");
  });

  it("never ships an unresolved token or a literal Today to any surface", () => {
    for (const now of [PREGAME, STARTED]) {
      const copy = allCopy(applyStorefrontPackCopy(LIVE_PACKAGE_CATALOG, now));
      expect(copy).not.toContain(PRIMETIME_KICKOFF_TOKEN);
      expect(copy).not.toContain("Today");
    }
  });

  it("before kickoff, resolves the token to the real kickoff label", () => {
    const pack = LIVE_PACKAGE_CATALOG.find((p) => p.slug === "sunday-nfl-5pct-slate")!;
    const resolved = resolveStorefrontPackCopy(pack, PREGAME);
    expect(resolved.description).toContain("(Fri Nov 27, 3:00 PM ET)");
    expect(resolved.highlights.join(" ")).toContain("Fri Nov 27, 3:00 PM ET");
    expect(resolved.title).toBe(pack.title);
  });

  it("after kickoff, drops the pregame promise and says plainly that it kicked off", () => {
    const pack = LIVE_PACKAGE_CATALOG.find((p) => p.slug === "sunday-nfl-5pct-slate")!;
    const resolved = resolveStorefrontPackCopy(pack, STARTED);
    expect(resolved.title).toBe("Week 12 Sunday Slate Best Bets Pack (10 Games + MNF CAR @ TB)");
    expect(resolved.description).toContain("has kicked off");
    expect(resolved.description).not.toContain("3:00 PM ET");
    expect(resolved.badge).toBe("WEEK 12 SUNDAY MAIN SLATE - $39");

    const bundle = LIVE_PACKAGE_CATALOG.find((p) => p.slug === "week8-all-access")!;
    const resolvedBundle = resolveStorefrontPackCopy(bundle, STARTED);
    expect(resolvedBundle.description).not.toContain("3:00 PM ET");
    expect(resolvedBundle.title).toContain("Sunday All-Access Bundle");
    expect(resolvedBundle.highlights[0]).toContain("Sunday Nov 29 Main");

    const dfs = LIVE_PACKAGE_CATALOG.find((p) => p.slug === "redzone-dfs-pro-pack")!;
    const resolvedDfs = resolveStorefrontPackCopy(dfs, STARTED);
    expect(resolvedDfs.description).toContain("has kicked off");
    expect(resolvedDfs.highlights[0]).not.toContain("Black Friday");
    expect(resolvedDfs.title).not.toContain("Black Friday");
    expect(resolvedDfs.subtitle).not.toContain("Black Friday");
  });

  it("keeps price and identity fields untouched in both phases", () => {
    for (const now of [PREGAME, STARTED]) {
      for (const resolved of applyStorefrontPackCopy(LIVE_PACKAGE_CATALOG, now)) {
        const original = LIVE_PACKAGE_CATALOG.find((p) => p.slug === resolved.slug)!;
        expect(resolved.standardPriceCents).toBe(original.standardPriceCents);
        expect(resolved.creditBackPriceCents).toBe(original.creditBackPriceCents);
        expect(resolved.stripePriceId).toBe(original.stripePriceId);
        expect(resolved.stripeProductId).toBe(original.stripeProductId);
        expect(resolved.forSale).toBe(original.forSale);
      }
    }
  });

  it("returns fresh highlight arrays so a caller cannot mutate the catalog", () => {
    const resolved = applyStorefrontPackCopy(LIVE_PACKAGE_CATALOG, STARTED);
    const pack = resolved.find((p) => p.slug === "week8-all-access")!;
    pack.highlights.push("injected");
    expect(
      LIVE_PACKAGE_CATALOG.find((p) => p.slug === "week8-all-access")!.highlights,
    ).not.toContain("injected");
  });
});