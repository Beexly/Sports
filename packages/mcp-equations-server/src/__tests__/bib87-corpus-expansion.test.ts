import { describe, expect, it } from "vitest";
import {
  BIB87_EXPANSION_ENTRIES,
  queryBib87Expansion,
  queryBib122Bibliography,
} from "../bib87-corpus-expansion.js";
import { tools } from "../index.js";
import { codeModeExecuteBatch } from "../code-mode-gateway.js";

const CLINICAL_RINGFENCED_BASE_IDS = [
  "2611.31875",
  "2610.24692",
  "2610.35721",
  "2612.09244",
] as const;

describe("BIB87 Corpus Expansion & Unified BIB122 Catalog", () => {
  it("contains all 87 expansion entries and 122 unified entries with zero base-ID duplicates", () => {
    expect(BIB87_EXPANSION_ENTRIES).toHaveLength(87);
    const all122 = queryBib122Bibliography();
    expect(all122).toHaveLength(122);

    const baseIds = all122
      .map((e) => e.arxivId)
      .filter((id): id is string => id !== null)
      .map((id) => id.split("v")[0]!);
    expect(new Set(baseIds).size).toBe(baseIds.length);
  });

  it("maintains pure 7-bit ASCII across all 87 entries and NFKD author names", () => {
    for (const entry of BIB87_EXPANSION_ENTRIES) {
      const serialized = JSON.stringify(entry);
      for (let i = 0; i < serialized.length; i++) {
        expect(serialized.charCodeAt(i)).toBeLessThanOrEqual(127);
      }
      expect(entry.authors.length).toBeGreaterThan(0);
    }
  });

  it("enforces GSI_CLINICAL_SEPARATED ring-fence with weight 0 on all 4 clinical JEV papers", () => {
    for (const baseId of CLINICAL_RINGFENCED_BASE_IDS) {
      const hits = queryBib87Expansion({ arxivId: baseId });
      expect(hits).toHaveLength(1);
      const item = hits[0]!;
      expect(item.ringFenced).toBe("GSI_CLINICAL_SEPARATED");
      expect(item.status).toBe("GSI_CLINICAL_SEPARATED");
      expect(item.productionWeight).toBe(0);
      expect(item.wiredModules).toEqual([]);
    }

    expect(queryBib87Expansion({ excludeRingFenced: true })).toHaveLength(83);
    expect(queryBib122Bibliography({ excludeRingFenced: true })).toHaveLength(118);
  });

  it("registers query_bib122_bibliography MCP tool resolving all 4 pillars cleanly", () => {
    const tool = tools.find((t) => t.name === "query_bib122_bibliography");
    expect(tool).toBeDefined();

    const dmoch = tool!.handler({ arxivId: "2609.06739" }) as Array<{
      arxivId: string;
      status: string;
      wiredModules: string[];
    }>;
    expect(dmoch).toHaveLength(1);
    expect(dmoch[0]?.status).toBe("WIRED_TS_REPAIRED");
    expect(dmoch[0]?.wiredModules).toContain(
      "packages/data-ingestion/src/2609-06739v1-market-feed.ts",
    );

    const pillarA = tool!.handler({ pillar: "Pillar-A-JEV" }) as unknown[];
    const pillarB = tool!.handler({ pillar: "Pillar-B-NBA" }) as unknown[];
    const pillarC = tool!.handler({ pillar: "Pillar-C-Markets-Sports" }) as unknown[];
    const pillarD = tool!.handler({ pillar: "Pillar-D-MLOps-AI" }) as unknown[];
    expect(pillarA).toHaveLength(22);
    expect(pillarB).toHaveLength(11);
    expect(pillarC).toHaveLength(39);
    expect(pillarD).toHaveLength(15);
  });

  it("permits query_bib122_bibliography in PRISM research_readonly role", async () => {
    const res = await codeModeExecuteBatch(
      tools,
      [{ tool: "query_bib122_bibliography", arguments: { limit: 2 } }],
      { role: "research_readonly" },
    );
    expect(res.ok).toBe(true);
    expect(res.results).toHaveLength(1);
    expect(res.results[0]?.ok).toBe(true);
    expect(Array.isArray(res.results[0]?.output)).toBe(true);
    expect((res.results[0]?.output as unknown[]).length).toBe(2);
  });
});
