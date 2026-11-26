import fs from "node:fs";
import path from "node:path";
import { describe, expect, it, vi } from "vitest";

vi.mock("@sports/db", () => ({
  db: {},
  isStubMode: () => true,
}));

const WEB_ROOT = path.resolve(__dirname, "..");

function readWebFile(relPath: string): string {
  return fs.readFileSync(path.join(WEB_ROOT, relPath), "utf-8");
}

/**
 * The segregated bundle valuation must auto-rotate with the active slate.
 *
 * THALER_SEGREGATED_BUNDLE_VALUATION in lib/engine/engine-live-bridge.ts is a
 * frozen Week 11 snapshot pinned by week11-bridge-and-storefront.test.ts. The
 * storefront used to render its hardcoded "Week 11" itemized labels straight
 * into the DOM on /fantasy/dfs and /packages/[slug], so a played-out week's
 * pack names (incl. an IND @ HOU game that had already kicked off) showed on a
 * Week 12 surface. liveThalerItemizedGains() carries the same ladder and prices
 * while sourcing the week from the caller's active-slate meta, so no hardcoded
 * week literal can reach a public surface.
 */
describe("storefront bundle valuation rotates with the active slate", () => {
  it("liveThalerItemizedGains carries the frozen ladder prices and the caller's slate label", async () => {
    const { liveThalerItemizedGains, THALER_SEGREGATED_BUNDLE_VALUATION } = await import(
      "@/lib/engine/engine-live-bridge"
    );

    const live = liveThalerItemizedGains("Week 12 Thanksgiving");

    // Same ladder: four standalone items at 39 / 29 / 40 / 9.
    expect(live.map((i) => i.standaloneUsd)).toEqual(
      THALER_SEGREGATED_BUNDLE_VALUATION.itemizedGains.map((i) => i.standaloneUsd),
    );
    expect(live).toHaveLength(4);

    // Every label carries the caller's slate and NONE carries the stale week.
    for (const item of live) {
      expect(item.label).toContain("Week 12 Thanksgiving");
      expect(item.label).not.toMatch(/Week\s*11/i);
    }
  });

  it("rotates to any slate label, never to a hardcoded week", async () => {
    const { liveThalerItemizedGains } = await import("@/lib/engine/engine-live-bridge");

    for (const week of ["Week 13", "Week 17", "NFL Playoffs"]) {
      const live = liveThalerItemizedGains(week);
      for (const item of live) {
        expect(item.label).toContain(week);
        expect(item.label).not.toMatch(/Week\s*11\b/);
      }
    }
  });

  it("keeps the frozen Week 11 constant intact as the historical anchor", async () => {
    const { THALER_SEGREGATED_BUNDLE_VALUATION } = await import("@/lib/engine/engine-live-bridge");
    expect(THALER_SEGREGATED_BUNDLE_VALUATION.itemizedGains[0]!.label).toContain("Week 11");
  });

  it("no public surface renders the frozen itemized labels or a hardcoded week into copy", () => {
    const card = readWebFile("components/packages/paywall-reveal-card.tsx");
    expect(card).not.toContain("THALER_SEGREGATED_BUNDLE_VALUATION.itemizedGains");
    expect(card).toContain("liveThalerItemizedGains(");

    const og = readWebFile("app/packages/opengraph-image.tsx");
    expect(og).not.toMatch(/Week\s*11/i);
  });

  it("live labels stay pure ASCII with no percent or banned hype tokens", async () => {
    const { liveThalerItemizedGains } = await import("@/lib/engine/engine-live-bridge");
    for (const item of liveThalerItemizedGains("Week 12 Thanksgiving")) {
      for (let i = 0; i < item.label.length; i += 1) {
        expect(item.label.charCodeAt(i)).toBeLessThan(128);
      }
      expect(item.label).not.toContain("%");
      expect(item.label).not.toMatch(/\b(lock|locked|guaranteed|risk[- ]free)\b/i);
    }
  });
});
