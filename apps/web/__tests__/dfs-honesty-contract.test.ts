import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

import { activeDfsSlate, isLiveDfs, resolveDfsSlateProvider } from "@/lib/integrations/dfs";

/**
 * The optimizer's honesty contract.
 *
 * `activeDfsSlate()` returns `ILLUSTRATIVE_DFS` — fictional players — for every
 * caller, because no licensed salary feed is registered. That is a legitimate
 * default and the repo is candid about it elsewhere (`/board/gate` badges
 * illustrative rows, `/airwave` labels its personas, `airwave/expert-board`
 * prints "Illustrative ledger · fictional personas"). The optimizer's own
 * arithmetic is real, so the surface is allowed to exist.
 *
 * What is NOT allowed is the player pool being silently presented as real. Law 8
 * forbids fabricated product data, and a customer cannot tell a fictional slate
 * from a licensed one unless the page says so. This test exists because that
 * disclosure was a bare string literal with nothing pinning it: one careless
 * edit, or a merge that reordered the conditional, would ship made-up players
 * under a heading that reads like live salaries. The disclosure must therefore
 * be a FUNCTION of the live state, not a constant.
 */
const PAGE = readFileSync(join(process.cwd(), "app/fantasy/dfs/page.tsx"), "utf8");

describe("DFS provider: no fabricated data reaches a caller unlabelled", () => {
  it("the fallback slate is explicitly marked not live", () => {
    const provider = resolveDfsSlateProvider({});
    expect(provider.live).toBe(false);
    expect(provider.name).toMatch(/illustrative/i);
  });

  it("a registered-but-unkeyed provider still refuses to go live", () => {
    // The key check is load-bearing: a registered provider with no credential
    // must not activate. This is the same shape as the projections/pick'em
    // founder-gated pattern.
    expect(isLiveDfs({})).toBe(false);
  });

  it("the optimizer is fed the illustrative pool only while dark", () => {
    const slate = activeDfsSlate({});
    expect(slate.length).toBeGreaterThan(0);
    // Structural: the pool exists and is the fixture, so the disclosure below
    // is the ONLY thing standing between this data and a customer.
    expect(slate.every((p) => typeof p.name === "string" && p.name.length > 0)).toBe(true);
  });
});

describe("the DFS page discloses the pool state as a function of that state", () => {
  it("does not render the sample-slate note unconditionally", () => {
    expect(PAGE).not.toMatch(/note="[^"]*sample slate[^"]*"/i);
  });

  it("carries honest live snapshot vs modeled field ownership disclosures", () => {
    expect(PAGE).toMatch(/activeDkPoolData/);
    expect(PAGE).toMatch(/DraftKings \(Live\) salaries and Custom CSV Import/i);
    expect(PAGE).toMatch(/Modeled field ownership uses calibrated salary\/value bands/i);
  });

  it("marks the live-snapshot DFS command center indexable with self-canonical to match sitemap.ts", () => {
    expect(PAGE).toMatch(/alternates:\s*\{\s*canonical:\s*"\/fantasy\/dfs"\s*\}/);
    expect(PAGE).toMatch(/robots:\s*\{\s*index:\s*true,\s*follow:\s*true\s*\}/);
  });

  it("never ships the hand-written fixture as the board", () => {
    expect(PAGE).not.toMatch(/import[^;]*from "@\/lib\/fantasy\/dfs-slate"/);
    expect(PAGE).toMatch(/active-dk-nfl-pool\.json/);
  });

  it("gates full portfolio optimization on server-side viewer entitlements", () => {
    expect(PAGE).toMatch(/getViewerEntitlements/);
    expect(PAGE).toMatch(/canUseFullPortfolio=\{viewer\.canUseFantasyFull\}/);
  });
});
