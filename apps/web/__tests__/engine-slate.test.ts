import { describe, it, expect, afterEach } from "vitest";
import {
  PROJECTION_WINDOW,
  normalizePlayerNameKey,
  parseDraftKingsSalaryCsv,
} from "@/lib/fantasy/engine-slate";
import {
  activeDfsSlate,
  resolveDfsSlateProvider,
  isLiveDfs,
  registerDfsSlateProvider,
  ILLUSTRATIVE_DFS,
} from "@/lib/integrations/dfs";
import { DFS_SLATE } from "@/lib/fantasy/dfs-slate";

/**
 * The provider seam has THREE conditions, not one. Verified in
 * `lib/integrations/dfs.ts`:
 *   activeDfsSlate() is live only when (a) a provider is registered,
 *   (b) it declares `live: true`, AND (c) `isConfigured("dfs")` — which reads
 *   the DFS_PROVIDER env var. Registering the engine provider is therefore NOT
 *   sufficient on its own; that env flag is a founder-only flip under law 3 and
 *   this suite asserts the behaviour WITHOUT setting it.
 *
 * These tests pin the seam's safety property: an engine provider that finds no
 * measured data must return an empty slate, never the fictional one.
 */

const LIVE_ENV = { DFS_PROVIDER: "gse-engine" } as Record<string, string | undefined>;

afterEach(() => registerDfsSlateProvider(null));

describe("the sample-slate seam", () => {
  it("falls back to the illustrative slate when no provider is registered", () => {
    registerDfsSlateProvider(null);
    expect(resolveDfsSlateProvider({})).toBe(ILLUSTRATIVE_DFS);
    expect(activeDfsSlate({})).toHaveLength(DFS_SLATE.length);
  });

  it("refuses a provider that does not declare itself live", () => {
    registerDfsSlateProvider({ name: "fake", live: false, slate: () => DFS_SLATE });
    expect(resolveDfsSlateProvider(LIVE_ENV)).toBe(ILLUSTRATIVE_DFS);
  });

  it("still refuses a live provider while DFS_PROVIDER is unset (law 3 gate)", () => {
    registerDfsSlateProvider({ name: "gse", live: true, slate: () => [DFS_SLATE[0]!] });
    // Registered + live, but the env credential is absent -> still illustrative.
    expect(resolveDfsSlateProvider({})).toBe(ILLUSTRATIVE_DFS);
    expect(isLiveDfs({})).toBe(false);
  });

  it("serves the live provider once the credential is present", () => {
    registerDfsSlateProvider({ name: "gse", live: true, slate: () => [DFS_SLATE[0]!] });
    expect(resolveDfsSlateProvider(LIVE_ENV)).not.toBe(ILLUSTRATIVE_DFS);
    expect(activeDfsSlate(LIVE_ENV)).toHaveLength(1);
    expect(isLiveDfs(LIVE_ENV)).toBe(true);
  });

  it("an empty live slate stays EMPTY rather than falling back to fiction", () => {
    // The single most dangerous failure here: a live provider with no measured
    // data silently serving 36 fictional players.
    registerDfsSlateProvider({ name: "gse", live: true, slate: () => [] });
    expect(activeDfsSlate(LIVE_ENV)).toHaveLength(0);
  });
});

describe("engine slate projection contract", () => {
  it("declares a real recent-form window", () => {
    expect(Number.isInteger(PROJECTION_WINDOW)).toBe(true);
    expect(PROJECTION_WINDOW).toBeGreaterThan(0);
    expect(PROJECTION_WINDOW).toBeLessThanOrEqual(10);
  });

  it("strips UTF-8 BOM and keeps 1.0x FLEX base salary over 1.5x Showdown CPT rows regardless of row order", () => {
    const showdownCsvCptFirst = [
      "\uFEFFPosition,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame,Status",
      "WR,CeeDee Lamb (45065429),CeeDee Lamb,45065429,CPT,16200,PHI@DAL 11/26/2026 04:30PM ET,DAL,24.4,",
      "WR,CeeDee Lamb (45065376),CeeDee Lamb,45065376,FLEX,10800,PHI@DAL 11/26/2026 04:30PM ET,DAL,24.4,",
    ].join("\n");
    const parsedA = parseDraftKingsSalaryCsv(showdownCsvCptFirst);
    expect(parsedA.byName[normalizePlayerNameKey("CeeDee Lamb")]).toBe(10800);
    expect(parsedA.byId["45065429"]).toBe(16200);
    expect(parsedA.byId["45065376"]).toBe(10800);

    const showdownCsvFlexFirst = [
      "\uFEFFPosition,Name + ID,Name,ID,Roster Position,Salary,Game Info,TeamAbbrev,AvgPointsPerGame,Status",
      "WR,CeeDee Lamb (45065376),CeeDee Lamb,45065376,FLEX,10800,PHI@DAL 11/26/2026 04:30PM ET,DAL,24.4,",
      "WR,CeeDee Lamb (45065429),CeeDee Lamb,45065429,CPT,16200,PHI@DAL 11/26/2026 04:30PM ET,DAL,24.4,",
      "RB,Kenneth Walker III (45065539),Kenneth Walker III,45065539,CPT,16200,KC@BUF 11/26/2026 08:20PM ET,KC,26.4,OUT",
    ].join("\n");
    const parsedB = parseDraftKingsSalaryCsv(showdownCsvFlexFirst);
    expect(parsedB.byName[normalizePlayerNameKey("CeeDee Lamb")]).toBe(10800);
    expect(parsedB.byName[normalizePlayerNameKey("Kenneth Walker III")]).toBe(10800);
  });
});
