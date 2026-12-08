import { describe, expect, it } from "vitest";
import { BIB35_ENTRIES, queryBib35Bibliography } from "../bib35-verified-bibliography.js";

describe("BIB35 Verified Bibliography & Compendium Catalog", () => {
  it("contains all 35 canonical entries (34 arXiv papers + galaxy-sports-edge-2026)", () => {
    expect(BIB35_ENTRIES).toHaveLength(35);
    const withArxiv = BIB35_ENTRIES.filter((e) => e.arxivId !== null);
    expect(withArxiv).toHaveLength(34);
    expect(BIB35_ENTRIES.some((e) => e.bibtexKey === "galaxy-sports-edge-2026")).toBe(true);
  });

  it("resolves newly wired & corrected papers by arxivId and search", () => {
    expect(queryBib35Bibliography({ arxivId: "2401.14483" })).toHaveLength(1);
    expect(queryBib35Bibliography({ arxivId: "2602.09982" })[0]?.lane).toBe("bayesian_kelly_evaluation");
    expect(queryBib35Bibliography({ arxivId: "2503.21790" })[0]?.title).toContain("March Madness");
    expect(queryBib35Bibliography({ arxivId: "2610.28480" })[0]?.title).toContain("SuperMimic");
    expect(queryBib35Bibliography({ search: "Master Data Compendium" })[0]?.bibtexKey).toBe("galaxy-sports-edge-2026");
  });

  it("maintains pure 7-bit ASCII and wiredModules for all 35 entries including Stream 16C & TS modules", () => {
    for (const entry of BIB35_ENTRIES) {
      expect(entry.wiredModules.length).toBeGreaterThan(0);
      const serialized = JSON.stringify(entry);
      for (let i = 0; i < serialized.length; i++) {
        expect(serialized.charCodeAt(i)).toBeLessThanOrEqual(127);
      }
    }
    expect(queryBib35Bibliography({ arxivId: "1602.08754" })[0]?.wiredModules).toContain(
      "packages/data-ingestion/src/1602-08754v2-tracking.ts",
    );
    expect(queryBib35Bibliography({ arxivId: "2409.09884" })[0]?.wiredModules).toContain(
      "intelligence/nba/rosenof_fantasy_basketball_valuation.py",
    );
    expect(queryBib35Bibliography({ arxivId: "2501.05873" })[0]?.wiredModules).toContain(
      "packages/data-ingestion/src/2501-05873v1-market-feed.ts",
    );
    expect(queryBib35Bibliography({ arxivId: "2604.01491" })[0]?.wiredModules).toContain(
      "packages/data-ingestion/src/2604-01491v1-tracklet-association.ts",
    );
    expect(queryBib35Bibliography({ arxivId: "2603.17866" })[0]?.wiredModules).toContain(
      "scripts/ops/gse_coach_mind_simulator.py",
    );
    expect(queryBib35Bibliography({ search: "Master Data Compendium" })[0]?.wiredModules).toContain(
      "intelligence/coaching/spatial_ghosts_and_step_turn_evaluator.py",
    );
  });

  it("resolves Unicode accented citekeys and both 2603.17866 BibTeX aliases via NFKD folding", () => {
    expect(queryBib35Bibliography({ bibtexKey: "l\u00f6hr2025credalpredictionbasedrelative" })[0]?.arxivId).toBe(
      "2505.22332v2",
    );
    expect(queryBib35Bibliography({ bibtexKey: "lohr2025credalpredictionbasedrelativelikelihood" })[0]?.arxivId).toBe(
      "2505.22332v2",
    );
    expect(queryBib35Bibliography({ bibtexKey: "nguyen-nfl-step-turn-2026" })[0]?.arxivId).toBe("2603.17866v3");
    expect(queryBib35Bibliography({ bibtexKey: "nguyen2026bayesianmultilevelstepandturnmodels" })[0]?.arxivId).toBe(
      "2603.17866v3",
    );
    expect(queryBib35Bibliography({ search: "Bayesian multilevel step-and-turn" })[0]?.arxivId).toBe(
      "2603.17866v3",
    );
  });
});

