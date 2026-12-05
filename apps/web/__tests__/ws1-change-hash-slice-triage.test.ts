import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it, vi } from "vitest";
import {
  InMemoryChangeHashStore,
  evaluateChangeHashGate,
} from "@sports/ingestion-pipeline";
import { extractTargetedSlice } from "@/lib/ingestion/targeted-slice-extractor";
import { evaluateAlertTriage } from "@/lib/ingestion/news-triage-gate";

describe("WS1 - Change-Hash Gate, Targeted Slice Extractor, and Alert Triage", () => {
  it("evaluates 3 tiers across polls and short-circuits identical payloads", async () => {
    const store = new InMemoryChangeHashStore();

    const p1 = await evaluateChangeHashGate({
      source: "dk_nfl",
      entityId: "BUF_KC",
      rawPayload: {
        spread: -2.5,
        homePrice: -110,
        status: "Questionable",
        fetchedAt: "2026-12-05T01:00:00Z",
      },
      store,
    });
    expect(p1.tier).toBe("TIER_2_MATERIAL_CHANGE");

    const p2 = await evaluateChangeHashGate({
      source: "dk_nfl",
      entityId: "BUF_KC",
      rawPayload: {
        spread: -2.5,
        homePrice: -110,
        status: "Questionable",
        fetchedAt: "2026-12-05T01:00:00Z",
      },
      store,
    });
    expect(p2.tier).toBe("TIER_0_IDENTICAL");
    expect(p2.parsed).toBe(false);
    expect(p2.dbWriteRequired).toBe(false);

    const p3 = await evaluateChangeHashGate({
      source: "dk_nfl",
      entityId: "BUF_KC",
      rawPayload: {
        spread: -2.5,
        homePrice: -111,
        status: "Questionable",
        fetchedAt: "2026-12-05T01:05:00Z",
      },
      store,
    });
    expect(p3.tier).toBe("TIER_1_STRUCTURED_DIFF");
    expect(p3.deterministicUpdateOnly).toBe(true);
    expect(p3.escalateToModel).toBe(false);

    const p4 = await evaluateChangeHashGate({
      source: "dk_nfl",
      entityId: "BUF_KC",
      rawPayload: {
        spread: -3.5,
        homePrice: -111,
        status: "OUT",
        fetchedAt: "2026-12-05T01:10:00Z",
      },
      store,
    });
    expect(p4.tier).toBe("TIER_2_MATERIAL_CHANGE");
    expect(p4.escalateToModel).toBe(true);
  });

  it("extractTargetedSlice strips boilerplate HTML and keeps utilization < 50%", () => {
    const navItems = Array.from(
      { length: 200 },
      (_, i) => `<nav class="site-nav"><a href="/p/${i}">Betting Promo Nav ${i}</a></nav>`,
    ).join("\n");
    const bigFooter = `<footer>${"Disclaimer sportsbook rules terms ".repeat(600)}</footer>`;
    const html = `
      <!doctype html>
      <html>
        <head>
          <style>.hero { display: grid; }</style>
          <script>window.__BOOT__ = ${JSON.stringify({ noise: "x".repeat(4000) })};</script>
        </head>
        <body>
          ${navItems}
          <svg viewBox="0 0 100 100"><path d="M0 0 L100 100" /></svg>
          <aside>Sidebar odds widget</aside>
          <main>
            <h2>Week 14 NFL Injury Report</h2>
            <table>
              <tr><th>Team</th><th>Player</th><th>Pos</th><th>Status</th></tr>
              <tr><td>KC</td><td>Patrick Mahomes</td><td>QB</td><td>Questionable (Ankle)</td></tr>
              <tr><td>BAL</td><td>Lamar Jackson</td><td>QB</td><td>OUT (Knee)</td></tr>
            </table>
          </main>
          ${bigFooter}
        </body>
      </html>
    `;

    const slice = extractTargetedSlice({
      source: "espn_injuries",
      entityId: "nfl_w14",
      htmlOrMarkdown: html,
      entityTerms: ["Patrick Mahomes", "Lamar Jackson", "OUT", "Questionable"],
      modelContextWindowTokens: 16000,
    });

    expect(slice.withinBudget).toBe(true);
    expect(slice.utilizationRatio).toBeLessThan(0.5);
    expect(slice.byteReductionRatio).toBeGreaterThan(0.85);
    expect(slice.tokenReductionRatio).toBeGreaterThan(0.85);
    expect(slice.sliceText).toContain("Lamar Jackson");
    expect(slice.sliceText).toContain("OUT (Knee)");
    expect(slice.sliceText).not.toContain("Betting Promo Nav");
    expect(slice.sliceText).not.toContain("Disclaimer sportsbook rules");
  });

  it("evaluateAlertTriage enforces FIRE_UPDATE | LOG_ONLY | IGNORE and never imports raw vendor SDKs", async () => {
    const sourceCode = readFileSync(
      resolve(__dirname, "../lib/ingestion/news-triage-gate.ts"),
      "utf8",
    );
    expect(sourceCode).not.toContain("@anthropic-ai/sdk");
    expect(sourceCode).not.toContain("from \"openai\"");
    expect(sourceCode).not.toContain("callClaudeMessages");
    expect(sourceCode).not.toContain("claude-api/messages");
    expect(sourceCode).not.toContain("claude-api/providers");
    expect(sourceCode).toContain("@/lib/claude-api/internal-llm");

    const ignoreRes = await evaluateAlertTriage({
      changeGate: {
        tier: "TIER_0_IDENTICAL",
        escalateToModel: false,
        diffs: [],
        reason: "raw_sha256_identical",
      },
    });
    expect(ignoreRes.decision).toBe("IGNORE");
    expect(ignoreRes.tierUsed).toBe("deterministic");

    const logOnlyRes = await evaluateAlertTriage({
      changeGate: {
        tier: "TIER_2_MATERIAL_CHANGE",
        escalateToModel: true,
        diffs: [],
        reason: "material_diff_detected",
      },
      item: { headline: "Chiefs elevate RB from practice squad for Sunday" },
    });
    expect(logOnlyRes.decision).toBe("LOG_ONLY");
    expect(logOnlyRes.tierUsed).toBe("deterministic");

    const fireRes = await evaluateAlertTriage({
      changeGate: {
        tier: "TIER_2_MATERIAL_CHANGE",
        escalateToModel: true,
        diffs: [],
        reason: "material_diff_detected",
      },
      item: {
        headline: "QB1 Lamar Jackson ruled OUT for Sunday",
        status: "OUT",
        isStarter: true,
      },
    });
    expect(fireRes.decision).toBe("FIRE_UPDATE");
    expect(fireRes.tierUsed).toBe("deterministic");

    const classifierFn = vi.fn(async () => ({
      decision: "FIRE_UPDATE" as const,
      reason: "ambiguous_snap_share_shift_confirmed",
    }));
    const slice = extractTargetedSlice({
      source: "wire",
      entityId: "BAL",
      rawText: "Coach hints at expanded workload for backup tight end in red zone",
      modelContextWindowTokens: 16000,
    });
    const cheapRes = await evaluateAlertTriage({
      changeGate: {
        tier: "TIER_2_MATERIAL_CHANGE",
        escalateToModel: true,
        diffs: [],
        reason: "material_diff_detected",
      },
      slice,
      item: {
        headline: "Coach hints at expanded workload for backup tight end in red zone",
        team: "BAL",
      },
      classifierFn,
    });
    expect(classifierFn).toHaveBeenCalledTimes(1);
    expect(cheapRes.decision).toBe("FIRE_UPDATE");
    expect(cheapRes.tierUsed).toBe("cheap_classifier");
    expect(cheapRes.contextUtilizationRatio).toBeLessThan(0.5);
  });

  it("short-circuits refreshWireFromRoster on HTTP 304 and identical XML without re-upserting", async () => {
    const { refreshWireFromRoster } = await import("@/lib/news/wire-store");
    const store = new InMemoryChangeHashStore();
    const upsert = vi.fn(async () => ({}));
    const findUnique = vi.fn(async () => null);
    const dbArg = { signal: { findUnique, upsert } };
    const xml = `<rss><channel>
      <item><title>Ravens QB1 Lamar Jackson ruled out for Sunday</title><pubDate>Tue, 15 Sep 2026 17:30:00 GMT</pubDate></item>
    </channel></rss>`;
    const feed = {
      url: "https://beat.example/ravens/rss.xml",
      source: "Ravens Beat",
      tier: "Beat" as const,
      team: "BAL",
    };

    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(xml, {
          status: 200,
          headers: { etag: '"etag-1"', "last-modified": "Tue, 15 Sep 2026 17:31:00 GMT" },
        }),
      )
      .mockResolvedValueOnce(new Response(null, { status: 304 }));

    try {
      const poll1 = await refreshWireFromRoster({
        now: new Date("2026-09-15T18:00:00Z"),
        force: true,
        feeds: [feed],
        dbArg,
        changeHashStore: store,
      });
      expect(poll1.upserted).toBe(1);
      expect(poll1.newReports).toHaveLength(1);
      expect(poll1.newReports[0]!.triage?.decision).toBe("FIRE_UPDATE");

      const poll2 = await refreshWireFromRoster({
        now: new Date("2026-09-15T18:10:00Z"),
        force: true,
        feeds: [feed],
        dbArg,
        changeHashStore: store,
      });
      expect(poll2.reached).toBe(1);
      expect(poll2.skippedUnchangedFeeds).toBe(1);
      expect(poll2.upserted).toBe(0);
      expect(upsert).toHaveBeenCalledTimes(1);
      const secondReqHeaders = fetchSpy.mock.calls[1]?.[1]?.headers as Record<string, string>;
      expect(secondReqHeaders["if-none-match"]).toBe('"etag-1"');
      expect(secondReqHeaders["if-modified-since"]).toBe("Tue, 15 Sep 2026 17:31:00 GMT");
    } finally {
      fetchSpy.mockRestore();
    }
  });

  it("short-circuits nflverse injuries/snapCounts/depthCharts via changeHashStore before deleteMany", async () => {
    const { ingestInjuries } = await import("@/lib/ingestion/injuries");
    const { ingestSnapCounts } = await import("@/lib/ingestion/snap-counts");
    const { ingestDepthCharts } = await import("@/lib/ingestion/depth-charts");

    const store = new InMemoryChangeHashStore();
    const now = new Date("2026-06-14T12:00:00Z");

    const injRes1 = await ingestInjuries(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ full_name: "Alpha Player", season: "2026", week: "1", team: "KC", report_status: "Out" }],
      }),
    });
    expect(injRes1.status).toBe("ok");
    const injRes2 = await ingestInjuries(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ full_name: "Alpha Player", season: "2026", week: "1", team: "KC", report_status: "Out" }],
      }),
    });
    expect(injRes2.skippedUnchanged).toBe(true);
    expect(injRes2.rowsWritten).toBe(0);

    const snapRes1 = await ingestSnapCounts(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ player: "Alpha Player", season: "2026", week: "1", team: "KC", offense_snaps: "42" }],
      }),
    });
    expect(snapRes1.status).toBe("ok");
    const snapRes2 = await ingestSnapCounts(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ player: "Alpha Player", season: "2026", week: "1", team: "KC", offense_snaps: "42" }],
      }),
    });
    expect(snapRes2.skippedUnchanged).toBe(true);

    const dcRes1 = await ingestDepthCharts(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ player_name: "Alpha Player", season: "2026", week: "1", team: "KC", pos_abb: "WR", pos_rank: "1" }],
      }),
    });
    expect(dcRes1.status).toBe("ok");
    const dcRes2 = await ingestDepthCharts(2026, {
      now,
      changeHashStore: store,
      fetcher: async () => ({
        records: [{ player_name: "Alpha Player", season: "2026", week: "1", team: "KC", pos_abb: "WR", pos_rank: "1" }],
      }),
    });
    expect(dcRes2.skippedUnchanged).toBe(true);
  });
});
