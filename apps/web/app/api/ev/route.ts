import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";

export const dynamic = "force-dynamic";

export interface EvOpportunityRow {
  readonly id: string;
  readonly edge_type: string;
  readonly sport: string;
  readonly book: string;
  readonly compare_book?: string;
  readonly player_name: string;
  readonly team: string;
  readonly stat_display: string;
  readonly stat_key: string;
  readonly direction: string;
  readonly soft_line: number;
  readonly sharp_line: number;
  readonly line_gap?: number;
  readonly fair_prob: number;
  readonly conviction_score: number;
  readonly ev_5flex_pct: number;
  readonly ev_6flex_pct: number;
  readonly kelly_units: number;
  readonly snapshot_age_minutes: number | null;
}

export interface CorrelatedSlipRow {
  readonly sport: string;
  readonly team: string;
  readonly book: string;
  readonly correlation_rho: number;
  readonly combined_ev_score: number;
  readonly legs: readonly string[];
}

export interface EvBoardPayload {
  readonly generated_at: string;
  readonly counts: {
    readonly total_edges: number;
    readonly sharp_vs_soft?: number;
    readonly cross_book_gaps?: number;
    readonly correlated_slips: number;
    readonly by_sport: Readonly<Record<string, number>>;
  };
  readonly edges: readonly EvOpportunityRow[];
  readonly correlated_slips: readonly CorrelatedSlipRow[];
}

const MEMORY_CACHE_TTL_MS = 5 * 60 * 1000;
let cachedBoard: { expiresAt: number; payload: EvBoardPayload } | null = null;

function readDiskEvBoard(): EvBoardPayload | null {
  const candidates = [
    path.resolve(process.cwd(), "data", "ev", "live_ev_board.json"),
    path.resolve(process.cwd(), "..", "..", "data", "ev", "live_ev_board.json"),
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const parsed = JSON.parse(fs.readFileSync(p, "utf-8")) as EvBoardPayload;
      if (parsed && Array.isArray(parsed.edges)) {
        return parsed;
      }
    } catch {
      // Ignore unreadable cache file
    }
  }
  return null;
}

function normalizeName(raw: string): string {
  return raw
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, " ")
    .replace(/\b(jr|sr|ii|iii|iv)\b/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

const STAT_ALIASES: Readonly<Record<string, string>> = {
  passing_yds: "pass_yds",
  passing_yards: "pass_yds",
  pass_yards: "pass_yds",
  pass_yds: "pass_yds",
  rushing_yds: "rush_yds",
  rush_yards: "rush_yds",
  rush_yds: "rush_yds",
  receiving_yds: "rec_yds",
  rec_yards: "rec_yds",
  rec_yds: "rec_yds",
  receptions: "receptions",
  points: "pts",
  pts: "pts",
  rebounds: "reb",
  assists: "ast",
  shots_on_goal: "sog",
};

function normStat(raw: string): string {
  const k = raw.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
  return STAT_ALIASES[k] ?? k;
}

async function fetchLiveCrossBookBoard(): Promise<EvBoardPayload> {
  const sports: Array<{ sport: string; ppId: number; udId: string }> = [
    { sport: "NFL", ppId: 9, udId: "NFL" },
    { sport: "NBA", ppId: 7, udId: "NBA" },
    { sport: "NHL", ppId: 8, udId: "NHL" },
  ];
  const edges: EvOpportunityRow[] = [];
  const bySport: Record<string, number> = { NFL: 0, NBA: 0, NHL: 0, CFB: 0 };

  await Promise.all(
    sports.map(async ({ sport, ppId, udId }) => {
      try {
        const [ppRes, udRes] = await Promise.all([
          fetch(`https://partner-api.prizepicks.com/projections?league_id=${ppId}`, {
            headers: { "User-Agent": "Mozilla/5.0" },
            signal: AbortSignal.timeout(7000),
          }),
          fetch(`https://api.underdogfantasy.com/v2/over_under_lines?product=fantasy&sport_id=${udId}`, {
            headers: { "User-Agent": "Mozilla/5.0" },
            signal: AbortSignal.timeout(7000),
          }),
        ]);
        if (!ppRes.ok || !udRes.ok) return;
        const [ppJson, udJson] = (await Promise.all([ppRes.json(), udRes.json()])) as [
          {
            data?: Array<{
              attributes?: { odds_type?: string; stat_type?: string; line_score?: unknown; updated_at?: string };
              relationships?: { new_player?: { data?: { id?: string } } };
            }>;
            included?: Array<{ type?: string; id?: string; attributes?: { display_name?: string; name?: string; team?: string } }>;
          },
          {
            over_under_lines?: Array<{
              status?: string;
              stat_value?: unknown;
              updated_at?: string;
              over_under?: { appearance_stat?: { appearance_id?: string; stat?: string; display_stat?: string } };
              options?: Array<{ choice?: string; decimal_price?: unknown }>;
            }>;
            appearances?: Array<{ id?: string; player_id?: string }>;
            players?: Array<{ id?: string; first_name?: string; last_name?: string; team_name?: string; team?: string }>;
          },
        ];

        const ppPlayers = new Map<string, { name: string; team: string }>();
        for (const inc of ppJson.included ?? []) {
          if (inc.type === "new_player" && inc.id) {
            const name = inc.attributes?.display_name || inc.attributes?.name || "";
            if (name) ppPlayers.set(inc.id, { name, team: inc.attributes?.team || "" });
          }
        }
        const ppMap = new Map<string, { name: string; team: string; stat: string; statKey: string; line: number }>();
        for (const row of ppJson.data ?? []) {
          const attrs = row.attributes;
          if (!attrs || (attrs.odds_type && attrs.odds_type !== "standard")) continue;
          const pid = row.relationships?.new_player?.data?.id;
          const p = pid ? ppPlayers.get(pid) : undefined;
          const line = Number(attrs.line_score);
          if (!p || !attrs.stat_type || !Number.isFinite(line)) continue;
          const statKey = normStat(attrs.stat_type);
          ppMap.set(`${normalizeName(p.name)}|${statKey}`, {
            name: p.name,
            team: p.team,
            stat: attrs.stat_type,
            statKey,
            line,
          });
        }

        const appToPl = new Map<string, string>();
        for (const a of udJson.appearances ?? []) {
          if (a.id && a.player_id) appToPl.set(a.id, a.player_id);
        }
        const udPlayers = new Map<string, { name: string; team: string }>();
        for (const pl of udJson.players ?? []) {
          if (pl.id) {
            udPlayers.set(pl.id, {
              name: `${pl.first_name ?? ""} ${pl.last_name ?? ""}`.trim(),
              team: pl.team_name || pl.team || "",
            });
          }
        }

        for (const item of udJson.over_under_lines ?? []) {
          if (item.status !== "active") continue;
          const line = Number(item.stat_value);
          const stat = item.over_under?.appearance_stat;
          const pid = stat?.appearance_id ? appToPl.get(stat.appearance_id) : undefined;
          const p = pid ? udPlayers.get(pid) : undefined;
          const rawStat = stat?.stat || stat?.display_stat || "";
          if (!p || !rawStat || !Number.isFinite(line)) continue;
          const statKey = normStat(rawStat);
          const pp = ppMap.get(`${normalizeName(p.name)}|${statKey}`);
          if (!pp) continue;

          const gap = Math.abs(pp.line - line);
          const rel = gap / Math.max(1, Math.min(pp.line, line));
          if (gap < 0.5 || (gap < 1.0 && rel < 0.04)) continue;

          const pickPp = pp.line < line;
          const softLine = pickPp ? pp.line : line;
          const sharpLine = pickPp ? line : pp.line;
          const fairProb = Math.min(0.64, 0.525 + Math.min(0.09, rel * 0.45));
          const ev5 = ((fairProb - 0.5434) / 0.5434) * 100;
          const ev6 = ((fairProb - 0.5421) / 0.5421) * 100;
          edges.push({
            id: `live_${sport}_${normalizeName(p.name)}_${statKey}`,
            edge_type: "CROSS_BOOK_LINE_GAP",
            sport,
            book: pickPp ? "PrizePicks" : "Underdog",
            compare_book: pickPp ? "Underdog" : "PrizePicks",
            player_name: pp.name,
            team: pp.team || p.team,
            stat_display: pp.stat,
            stat_key: statKey,
            direction: "OVER",
            soft_line: softLine,
            sharp_line: sharpLine,
            line_gap: Math.round(gap * 100) / 100,
            fair_prob: Math.round(fairProb * 10000) / 10000,
            conviction_score: Math.min(92, Math.max(55, Math.round(fairProb * 100))),
            ev_5flex_pct: Math.round(ev5 * 100) / 100,
            ev_6flex_pct: Math.round(ev6 * 100) / 100,
            kelly_units: Math.round(Math.min(1.5, Math.max(0.25, ev5 * 0.08)) * 100) / 100,
            snapshot_age_minutes: 0,
          });
          bySport[sport] = (bySport[sport] ?? 0) + 1;
        }
      } catch {
        // Skip single-league fetch failure gracefully
      }
    }),
  );

  edges.sort((a, b) => b.ev_5flex_pct - a.ev_5flex_pct);
  return {
    generated_at: new Date().toISOString(),
    counts: {
      total_edges: edges.length,
      cross_book_gaps: edges.length,
      correlated_slips: 0,
      by_sport: bySport,
    },
    edges,
    correlated_slips: [],
  };
}

export async function loadEvBoard(): Promise<EvBoardPayload> {
  const now = Date.now();
  if (cachedBoard && cachedBoard.expiresAt > now) {
    return cachedBoard.payload;
  }
  const disk = readDiskEvBoard();
  if (disk && disk.edges.length > 0) {
    const ageMs = now - Date.parse(disk.generated_at);
    if (Number.isFinite(ageMs) && ageMs < 30 * 60 * 1000) {
      cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload: disk };
      return disk;
    }
  }
  const live = await fetchLiveCrossBookBoard();
  const payload = live.edges.length > 0 ? live : (disk ?? live);
  cachedBoard = { expiresAt: now + MEMORY_CACHE_TTL_MS, payload };
  return payload;
}

export async function GET(): Promise<NextResponse> {
  const [board, viewer] = await Promise.all([loadEvBoard(), getViewerEntitlements()]);
  const isPro = Boolean(viewer.canSeePremiumPicks || viewer.canUseFantasyFull);
  const edges = isPro ? board.edges : board.edges.slice(0, 3);
  const correlatedSlips = isPro ? board.correlated_slips : [];

  return NextResponse.json(
    {
      unlocked: isPro,
      generatedAt: board.generated_at,
      counts: board.counts,
      edges,
      correlatedSlips,
      hiddenCount: Math.max(0, board.edges.length - edges.length),
    },
    {
      status: 200,
      headers: {
        "Cache-Control": "no-store, max-age=0",
      },
    },
  );
}
