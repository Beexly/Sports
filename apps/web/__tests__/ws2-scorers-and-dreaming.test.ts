import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  assertSealedBaselineUnchanged,
  runPostSlateDreamingConsolidation,
} from "@/lib/dreaming/post-slate-consolidation";
import { AFFILIATE_PARTNERS } from "@/config/affiliates";
import { verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import {
  resolveRepoRoot,
  scoreCalibrationAndRecordIntegrity,
} from "@/lib/scorers/calibration-record-scorer";
import { scoreDfsAndLineupSchemas } from "@/lib/scorers/dfs-lineup-schema-scorer";
import { scorePartnerCodeAndCtaRouting } from "@/lib/scorers/partner-routing-scorer";
import { scoreWriteupAndSocialCandidate } from "@/lib/scorers/writeup-judge-scorer";
import type {
  SnapCountsSnapshot,
  StartingLineupsSnapshot,
  TdReportSnapshot,
} from "@/lib/nfl-analytics/types";

const tempDirs: string[] = [];

function makeTempDir(): string {
  const dir = mkdtempSync(path.join(os.tmpdir(), "gse-ws2-test-"));
  tempDirs.push(dir);
  return dir;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir) rmSync(dir, { recursive: true, force: true });
  }
});

describe("WS2 Scorer 1: Calibration & Record Integrity", () => {
  it("passes on real repo verified-ledger, settled CSV, and Tuesday 04:00 CT sealed baseline", async () => {
    const result = await scoreCalibrationAndRecordIntegrity({ verifyDb: false });
    expect(result.ok).toBe(true);
    expect(result.violations).toEqual([]);
    expect(result.summary.sealedBaselineVerified).toBe(true);
    expect(result.summary.gateUnlocked).toBe(false);
    expect(result.summary.csvMetrics.present).toBe(true);
    expect(result.summary.csvMetrics.drift ?? 1).toBeLessThan(1e-6);
  });

  it("catches W-L-P arithmetic drift, 200-bet milestone lock violations, and raw 64-hex exposure", async () => {
    const broken = await scoreCalibrationAndRecordIntegrity({
      ledgerOverride: {
        ...verifiedLedger,
        official: {
          ...verifiedLedger.official,
          wlp: { wins: 38, losses: 13, pushes: 1, settled: 99 },
          gate: {
            clvBackedSettled: 53,
            target: 200,
            unlocked: true,
            winRate: 0.745,
          },
        },
      },
      publicStringsOverride: {
        publicRecordLine:
          "38-13-1 74.5% verified hash aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      },
    });
    expect(broken.ok).toBe(false);
    expect(broken.violations.some((v) => v.includes("official_wlp_mismatch"))).toBe(true);
    expect(broken.violations.some((v) => v.includes("milestone_lock_violated"))).toBe(true);
    expect(broken.violations.some((v) => v.includes("public_record_line_leaks_win_rate_percent"))).toBe(true);
    expect(broken.violations.some((v) => v.includes("raw_hex64_exposed_in_PUBLIC_RECORD_LINE"))).toBe(true);
  });

  it("catches tampered sealed baseline SHA-256", async () => {
    const root = resolveRepoRoot();
    const baselineSrc = readFileSync(
      path.join(root, "data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json"),
      "utf8",
    );
    const parsed = JSON.parse(baselineSrc) as Record<string, unknown>;
    parsed["mhj_shrunk_target_share_prior"] = 0.999;
    const tmpDir = makeTempDir();
    const tamperedPath = path.join(tmpDir, "tampered-baseline.json");
    writeFileSync(tamperedPath, JSON.stringify(parsed, null, 2), "utf8");

    const res = await scoreCalibrationAndRecordIntegrity({
      sealedBaselinePath: tamperedPath,
    });
    expect(res.ok).toBe(false);
    expect(res.summary.sealedBaselineVerified).toBe(false);
    expect(res.violations).toContain("sealed_baseline_sha256_mismatch");
  });
});

describe("WS2 Scorer 2: DFS & Lineup Schema", () => {
  it("passes on real repo DFS pool, Stage-0 QB1 truth, snap counts, starting lineups, and TD report", () => {
    const result = scoreDfsAndLineupSchemas({
      maxSnapshotAgeHours: 24 * 60,
    });
    expect(result.ok).toBe(true);
    expect(result.violations).toEqual([]);
    expect(result.summary.classicSlatesChecked).toBeGreaterThan(0);
    expect(result.summary.minClassic9SlotSalary).not.toBeNull();
    expect(result.summary.minClassic9SlotSalary!).toBeLessThanOrEqual(50_000);
    expect(result.summary.qb1TeamsChecked).toBe(32);
  });

  it("catches excluded player proj > 0, QB1 mismatch, bad snapPct, duplicate starter slot, and invalid TD odds", () => {
    const root = resolveRepoRoot();
    const pool = JSON.parse(
      readFileSync(path.join(root, "apps/web/lib/fantasy/active-dk-nfl-pool.json"), "utf8"),
    ) as {
      season: number;
      week: number;
      generatedUtc: string;
      slates: Array<{ draftGroupId: number; slateLabel: string; gameType: string; uniquePlayersCount?: number }>;
      confirmedQb1: Record<string, string>;
      players: Array<{ name: string; pos: string; team: string; salary: number; status?: string; proj?: number; slateIds?: number[] }>;
    };
    const snaps = JSON.parse(
      readFileSync(path.join(root, "apps/web/lib/nfl-analytics/snap-counts-snapshot.json"), "utf8"),
    ) as SnapCountsSnapshot;
    const lineups = JSON.parse(
      readFileSync(path.join(root, "apps/web/lib/nfl-analytics/starting-lineups-snapshot.json"), "utf8"),
    ) as StartingLineupsSnapshot;
    const td = JSON.parse(
      readFileSync(path.join(root, "apps/web/lib/nfl-analytics/td-report-snapshot.json"), "utf8"),
    ) as TdReportSnapshot;

    const badPool = {
      ...pool,
      confirmedQb1: { ...pool.confirmedQb1, BUF: "Wrong QB" },
      players: [
        ...pool.players,
        {
          name: "Injured Decoy",
          pos: "WR",
          team: "BUF",
          salary: 5000,
          status: "O",
          proj: 12.4,
          slateIds: [pool.slates[0]!.draftGroupId],
        },
      ],
    };

    const badSnaps: SnapCountsSnapshot = {
      ...snaps,
      rows: [
        {
          ...snaps.rows[0]!,
          windows: {
            ...snaps.rows[0]!.windows,
            Season: {
              ...snaps.rows[0]!.windows.Season!,
              snapPct: 125,
            },
          },
        },
      ],
    };

    const firstGame = lineups.games[0]!;
    const badLineups: StartingLineupsSnapshot = {
      ...lineups,
      games: [
        {
          ...firstGame,
          away: {
            ...firstGame.away,
            starters: [
              ...firstGame.away.starters,
              { ...firstGame.away.starters[0]! },
            ],
          },
        },
      ],
    };

    const badTd: TdReportSnapshot = {
      ...td,
      rows: [
        {
          ...td.rows[0]!,
          priceStatus: "QUOTED",
          anytimeBookOdds: -50,
          vegasAnytimeProb: 1.2,
          defTdRankL2: 99,
        },
      ],
    };

    const res = scoreDfsAndLineupSchemas({
      maxSnapshotAgeHours: 24 * 60,
      dfsPoolOverride: badPool,
      snapCountsOverride: badSnaps,
      startingLineupsOverride: badLineups,
      tdReportOverride: badTd,
    });

    expect(res.ok).toBe(false);
    expect(res.violations.some((v) => v.includes("dfs_excluded_player_nonzero_proj"))).toBe(true);
    expect(res.violations.some((v) => v.includes("confirmed_qb1_mismatch:BUF"))).toBe(true);
    expect(res.violations.some((v) => v.includes("snap_pct_out_of_range"))).toBe(true);
    expect(res.violations.some((v) => v.includes("duplicate_starter_slot"))).toBe(true);
    expect(res.violations.some((v) => v.includes("td_quoted_invalid_american_odds"))).toBe(true);
    expect(res.violations.some((v) => v.includes("td_invalid_def_rank"))).toBe(true);
  });
});

describe("WS2 Scorer 3: Partner-Code & CTA Routing", () => {
  it("audits all 17 operators, dark-launch fail-closed posture, geo-blocking, and GET /go/[slug] redirects", async () => {
    const result = await scorePartnerCodeAndCtaRouting({ includeSimulatedActiveEnv: true });
    expect(result.ok).toBe(true);
    expect(result.violations).toEqual([]);
    expect(result.summary.totalOperatorsAudited).toBe(17);
    expect(result.summary.darkLaunchDefaultFailClosed).toBe(true);
    expect(result.summary.simulatedActiveUrlsVerified).toBe(17);
    expect(result.summary.routeRedirectsVerified).toBeGreaterThanOrEqual(11);
    expect(result.missingLiveEnvVars.length).toBeGreaterThan(0);
  });

  it("catches invalid promoParam, missing FTC/RG disclosures, and placeholder partner baseUrl", async () => {
    const mutatedPartners = AFFILIATE_PARTNERS.map((p, idx) =>
      idx === 0
        ? {
            ...p,
            baseUrl: "https://example.com/bad",
            promoParam: "promo" as const,
            disclosureText: "No affiliate text here",
            responsibleGamingText: "Play responsibly",
          }
        : p,
    );
    const result = await scorePartnerCodeAndCtaRouting({
      partnersOverride: mutatedPartners,
      includeSimulatedActiveEnv: true,
    });
    expect(result.ok).toBe(false);
    expect(result.violations.some((v) => v.includes("missing_ftc_disclosure:prizepicks"))).toBe(true);
    expect(result.violations.some((v) => v.includes("missing_rg_hotline_disclosure:prizepicks"))).toBe(true);
    expect(result.violations.some((v) => v.includes("invalid_partner_base_url:prizepicks"))).toBe(true);
  });
});

describe("WS2 Scorer 4: Writeup & Social LLM-as-a-Judge Scorer", () => {
  it("passes grounded plain-English copy with XX/100 conviction and natural football rates", async () => {
    const res = await scoreWriteupAndSocialCandidate(
      {
        id: "w13-clean",
        matchup: "DET @ ATL",
        title: "Detroit Lions at Atlanta Falcons Matchup Notes",
        body: "Detroit projects with a 64/100 conviction score against a 33.4% man coverage rate, with spread -6.5 and total 53.5.",
        surface: "writeup",
      },
      {
        expectedNumbers: { spread: -6.5, total: 53.5 },
        activePlayers: ["Jared Goff", "Jahmyr Gibbs"],
        excludedPlayers: ["Josh Jacobs"],
      },
    );
    expect(res.ok).toBe(true);
    expect(res.verdict).toBe("PASS");
    expect(res.mode).toBe("deterministic");
    expect(res.violations).toEqual([]);
  });

  it("blocks double-dash, em-dash, raw 64-hex hash, % confidence, jargon, AI fluff, excluded player praise, and ungrounded numbers", async () => {
    const hash64 = "a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90";
    const res = await scoreWriteupAndSocialCandidate(
      {
        id: "w13-dirty",
        matchup: "GB @ NO",
        body: `Let us delve into this game-changer -- buckle up\u2014our JEV Sinkhorn model has 72% confidence at spread -14.5 with Josh Jacobs healthy and full workload. Proof ${hash64}.`,
        surface: "social",
      },
      {
        expectedNumbers: { spread: -5.5 },
        excludedPlayers: ["Josh Jacobs"],
      },
    );
    expect(res.ok).toBe(false);
    expect(res.verdict).toBe("BLOCK");
    expect(res.violations).toContain("forbidden_double_dash");
    expect(res.violations).toContain("forbidden_em_or_en_dash");
    expect(res.violations).toContain("forbidden_raw_64_hex_hash");
    expect(res.violations).toContain("forbidden_internal_jargon:JEV");
    expect(res.violations).toContain("forbidden_internal_jargon:Sinkhorn");
    expect(res.violations).toContain("forbidden_ai_fluff:delve");
    expect(res.violations).toContain("forbidden_ai_fluff:buckle up");
    expect(res.violations).toContain("forbidden_ai_fluff:game-changer");
    expect(res.violations).toContain("excluded_player_praised_healthy:Josh Jacobs");
    expect(res.violations.some((v) => v.includes("forbidden_percent_confidence"))).toBe(true);
    expect(res.violations.some((v) => v.includes("ungrounded_number_mismatch:spread"))).toBe(true);
  });

  it("blocks when Layer 2 LLM judge returns BLOCK or hallucinations", async () => {
    const res = await scoreWriteupAndSocialCandidate(
      {
        id: "w13-judge-block",
        body: "Clean plain-English preview for Buffalo Bills at New England Patriots at spread -8.5.",
        surface: "content_studio",
      },
      { expectedNumbers: { spread: -8.5 } },
      {
        judgeFn: async () => ({
          verdict: "BLOCK",
          factualGrounding: 45,
          injuryFreshness: 80,
          editorialTone: 90,
          hallucinations: ["Invented dome weather for outdoor Gillette Stadium"],
        }),
      },
    );
    expect(res.ok).toBe(false);
    expect(res.verdict).toBe("BLOCK");
    expect(res.mode).toBe("deterministic+llm_judge");
    expect(res.violations).toContain("llm_judge_verdict_block");
    expect(res.violations).toContain("llm_judge_hallucinations_detected");
    expect(res.hallucinations).toEqual(["Invented dome weather for outdoor Gillette Stadium"]);
  });
});

describe("WS2 Post-Slate Dreaming Consolidation", () => {
  it("consolidates Week 12 settlement artifacts with pick-autopsy and preserves sealed baseline SHA-256", async () => {
    const res = await runPostSlateDreamingConsolidation({
      sport: "NFL",
      season: 2026,
      week: 12,
      window: "week12_slate",
      skipSleepGuard: true,
      dryRun: true,
    });
    expect(res.ok).toBe(true);
    expect(res.skipped).toBe(false);
    expect(res.sealedBaselineUnchanged).toBe(true);
    expect(res.settledCount).toBeGreaterThan(0);
    expect(res.compactDigestText.length).toBeLessThanOrEqual(1500);
    expect(res.compactDigestText.includes("--")).toBe(false);
    expect(/[\u2013\u2014]/.test(res.compactDigestText)).toBe(false);
    expect(/\b[0-9a-f]{64}\b/i.test(res.compactDigestText)).toBe(false);
    expect(Object.keys(res.autopsyClassCounts).length).toBeGreaterThan(0);
  });

  it("skips during Neon sleep window (02:30-06:30 CT) when skipSleepGuard is false", async () => {
    // 2026-12-05T09:00:00Z = 03:00 America/Chicago (inside 02:30-06:30 CT sleep window)
    const sleepDate = new Date("2026-12-05T09:00:00Z");
    const res = await runPostSlateDreamingConsolidation({
      sport: "NFL",
      season: 2026,
      week: 12,
      window: "week12_slate",
      skipSleepGuard: false,
      now: sleepDate,
    });
    expect(res.ok).toBe(true);
    expect(res.skipped).toBe(true);
    expect(res.skipReason).toBe("neon_sleep_window_0230_0630_ct");
    expect(res.persistedToDb).toBe(false);
  });

  it("throws when sealed baseline is tampered before/after check", () => {
    const root = resolveRepoRoot();
    const raw = JSON.parse(
      readFileSync(
        path.join(root, "data/engine/week9_tuesday_0400ct_sealed_baseline_2026.json"),
        "utf8",
      ),
    ) as Record<string, unknown>;
    raw["mhj_shrunk_target_share_prior"] = 0.01;
    const tmpDir = makeTempDir();
    const badFile = path.join(tmpDir, "bad-sealed.json");
    writeFileSync(badFile, JSON.stringify(raw), "utf8");
    expect(() => assertSealedBaselineUnchanged(badFile)).toThrow(/Sealed baseline integrity failed/);
  });
});
