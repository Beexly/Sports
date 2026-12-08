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
});
