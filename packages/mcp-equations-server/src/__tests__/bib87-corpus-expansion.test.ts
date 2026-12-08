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

  it("enforces reconciled status counts and exact wired modules for forecast contracts and sandbox batches", () => {
    const statusCounts: Record<string, number> = {};
    for (const entry of BIB87_EXPANSION_ENTRIES) {
      statusCounts[entry.status] = (statusCounts[entry.status] ?? 0) + 1;
    }
    expect(statusCounts).toEqual({
      EXISTING_PYTHON_OR_TS_WIRED: 39,
      WIRED_LIVE: 19,
      WIRED_TS_REPAIRED: 7,
      "UNTESTED - QUEUED FOR EVALUATION": 18,
      GSI_CLINICAL_SEPARATED: 4,
    });

    const contractExpectations: Array<[string, string[]]> = [
      [
        "2601.21981",
        [
          "intelligence/ops/forecast_artifact_contracts.py",
          "packages/types/src/forecast-artifact-contracts.ts",
          "scripts/ops/verify_and_wire_all_layers_before_sim.py",
        ],
      ],
      [
        "2609.08184",
        [
          "intelligence/ops/forecast_artifact_contracts.py",
          "packages/ingestion-pipeline/src/source-snapshot.ts",
          "packages/types/src/forecast-artifact-contracts.ts",
        ],
      ],
      [
        "2610.23506",
        [
          "intelligence/ops/forecast_artifact_contracts.py",
          "packages/types/src/forecast-artifact-contracts.ts",
        ],
      ],
    ];
    for (const [arxivId, expectedMods] of contractExpectations) {
      const hits = queryBib122Bibliography({ arxivId });
      expect(hits).toHaveLength(1);
      expect(hits[0]!.status).toBe("EXISTING_PYTHON_OR_TS_WIRED");
      expect(hits[0]!.productionWeight).toBe(0);
      for (const mod of expectedMods) {
        expect(hits[0]!.wiredModules).toContain(mod);
      }
    }

    const f934fe7e3Expectations: Array<[string, string]> = [
      ["2611.33700", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2604.01954", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2611.37206", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2609.21162", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2609.35316", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2608.17824", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2608.29615", "intelligence/ops/autonomous_mlops_reliability_guards.py"],
      ["2611.40744", "intelligence/nba/nba_role_copula_and_tactics.py"],
      ["2612.03168", "intelligence/nba/nba_role_copula_and_tactics.py"],
      ["2611.33820", "intelligence/nba/nba_role_copula_and_tactics.py"],
      ["2406.08749", "intelligence/nba/nba_role_copula_and_tactics.py"],
      ["2610.02267", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
      ["2609.37647", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
      ["2611.11480", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
      ["2609.30186", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
      ["2611.37474", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
      ["2610.17309", "intelligence/calibration/jev_policy_and_consistency_kernels.py"],
    ];
    expect(f934fe7e3Expectations).toHaveLength(17);
    for (const [arxivId, mod] of f934fe7e3Expectations) {
      const hits = queryBib122Bibliography({ arxivId });
      expect(hits).toHaveLength(1);
      expect(hits[0]!.status).toBe("EXISTING_PYTHON_OR_TS_WIRED");
      expect(hits[0]!.productionWeight).toBe(0);
      expect(hits[0]!.wiredModules).toContain(mod);
    }

    const tracesHits = queryBib122Bibliography({ arxivId: "2610.39981" });
    expect(tracesHits).toHaveLength(1);
    expect(tracesHits[0]!.status).toBe("WIRED_LIVE");
    expect(tracesHits[0]!.wiredModules).toContain("intelligence/ops/forecast_artifact_contracts.py");
    expect(tracesHits[0]!.wiredModules).toContain("packages/types/src/forecast-artifact-contracts.ts");
    expect(tracesHits[0]!.wiredModules).toContain("intelligence/ops/autonomous_mlops_reliability_guards.py");

    const eoJevHits = queryBib122Bibliography({ arxivId: "2611.03371" });
    expect(eoJevHits).toHaveLength(1);
    expect(eoJevHits[0]!.status).toBe("UNTESTED - QUEUED FOR EVALUATION");
    expect(eoJevHits[0]!.wiredModules).toEqual([]);
  });

  it("reconciles canonical BibTeX citekeys, full non-truncated summaries, and 65/87 wired expansion status", () => {
    const all122 = queryBib122Bibliography();
    for (const entry of all122) {
      expect(entry.equationSummary.endsWith("...")).toBe(false);
      expect(entry.bibtexKey).not.toMatch(/_[0-9]{4}_[0-9]{5}$/);
    }

    // Raw accented Unicode BibTeX citekeys and dual 2603.17866 citekeys resolve deterministically
    expect(queryBib122Bibliography({ bibtexKey: "cin\u00e02026trustworthydatamlopsintelligent" })[0]?.arxivId).toBe(
      "2610.01282v1",
    );
    expect(queryBib122Bibliography({ bibtexKey: "deu\u00dfer2026evaluatingbenchmarkingmodeljev" })[0]?.arxivId).toBe(
      "2609.37647v2",
    );
    expect(
      queryBib122Bibliography({ bibtexKey: "pippinggam\u00f3n2026extremepathbenchmarkssequentialprobability" })[0]
        ?.arxivId,
    ).toBe("2601.18774v4");
    expect(queryBib122Bibliography({ bibtexKey: "nguyen2026bayesianmultilevelstepandturnmodels" })[0]?.arxivId).toBe(
      "2603.17866v3",
    );

    const wiredBib87 = BIB87_EXPANSION_ENTRIES.filter((e) => e.wiredModules.length > 0);
    const queuedBib87 = BIB87_EXPANSION_ENTRIES.filter((e) => e.status === "UNTESTED - QUEUED FOR EVALUATION");
    expect(wiredBib87).toHaveLength(65);
    expect(queuedBib87).toHaveLength(18);
  });
});
