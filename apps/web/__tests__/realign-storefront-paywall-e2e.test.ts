import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { LIVE_PACKAGE_CATALOG } from "../lib/packages/catalog";
import { singleSlateCheckoutAvailability } from "../lib/packages/two-door-offers";
import { isTerminalV2PricingEnabled } from "../lib/pricing/terminal-v2-tiers";

describe("REALIGN Customer Experience, Storefront & Paywall Separation", () => {
  it("keeps personal DFS/vault artifacts completely out of apps/web/public", () => {
    const pubDir = join(process.cwd(), "public");
    if (!existsSync(pubDir)) return;
    const entries = readdirSync(pubDir, { recursive: true }).map(String);
    const leaked = entries.filter((e) => /garrett_personal|nov22_sun_mon|vault|mind\.jsonl/i.test(e));
    expect(leaked).toEqual([]);
  });

  it("keeps stale finalized TNF pack closed and Terminal V2 pricing safely gated until live Stripe prices are wired", () => {
    const tnf = LIVE_PACKAGE_CATALOG.find((p) => p.slug === "tnf-all-in-pack");
    expect(tnf?.forSale).toBe(false);
    expect(tnf?.badge).not.toContain("LIVE TONIGHT");
    expect(isTerminalV2PricingEnabled({})).toBe(false);
    const avail = singleSlateCheckoutAvailability({});
    expect(Object.keys(avail).length).toBeGreaterThan(0);
  });
});
