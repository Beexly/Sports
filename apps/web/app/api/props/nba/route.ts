import fs from "node:fs";
import path from "node:path";
import { NextResponse } from "next/server";
import {
  extractForceParam,
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";

export const dynamic = "force-dynamic";

export const NBA_CONVICTION_CAP = 78;
export const NBA_TIER_STATUS = "TIER_B" as const;
export const NBA_READINESS_TIER = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING" as const;
export const NBA_SHADOW_BADGE = "Shadow Calibration Research" as const;

export type NbaPropMarket = "PTS" | "REB" | "AST" | "3PM" | "PRA" | "STL" | "BLK";

export interface NbaPropDefensiveMatchup {
  readonly opponentDefRating: number;
  readonly rank: number;
  readonly totalTeamsRated: number;
  readonly matchupFactor: number;
  readonly paceFactor: number;
  readonly label: "Favorable Matchup" | "Neutral Matchup" | "Tough Defense";
  readonly spotTag: string;
}

export interface NbaPropCheatsheetRow {
  readonly id: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly kickoffUtc: string;
  readonly player: string;
  readonly team: string;
  readonly opponent: string;
  readonly market: NbaPropMarket | string;
  readonly line: number;
  readonly side: "OVER" | "UNDER";
  readonly americanOdds: number;
  readonly fairLine: number;
  readonly sharpFairProb: number;
  readonly modelProb: number;
  readonly edgePct: number;
  readonly evPct: number;
  readonly l5HitRate: number | null;
  readonly l10HitRate: number | null;
  readonly sampleGames: number;
  readonly defensiveMatchup: NbaPropDefensiveMatchup;
  readonly conviction: number;
  readonly convictionDisplay: string;
  readonly tierStatus: typeof NBA_TIER_STATUS;
  readonly readinessTier: typeof NBA_READINESS_TIER;
  readonly badge: typeof NBA_SHADOW_BADGE;
  readonly isPaperPlay: boolean;
  readonly statusLabel: string;
  readonly reason: string;
}

export interface NbaPropsApiPayload {
  readonly ok: boolean;
  readonly sport: "NBA";
  readonly slateDate: string;
  readonly generatedAtUtc: string;
  readonly tierStatus: typeof NBA_TIER_STATUS;
  readonly readinessTier: typeof NBA_READINESS_TIER;
  readonly badge: typeof NBA_SHADOW_BADGE;
  readonly convictionCap: number;
  readonly sleepWindow: {
    readonly active: boolean;
    readonly enforced: boolean;
    readonly windowUtc: string;
    readonly windowCt: string;
    readonly neonTouched: false;
  };
  readonly counts: {
    readonly total: number;
    readonly paperPlays: number;
    readonly byMarket: Readonly<Record<string, number>>;
  };
  readonly rows: readonly NbaPropCheatsheetRow[];
}

interface RawSummaryGame {
  readonly game_id?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly dossier_rel_path?: string;
}

interface RawWorkflowSummary {
  readonly slate_date?: string;
  readonly generated_at_utc?: string;
  readonly readiness_tier?: string;
  readonly games?: readonly RawSummaryGame[];
}

interface RawPropEvaluation {
  readonly pickId?: string;
  readonly gameId?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly market_group?: string;
  readonly market?: string;
  readonly line?: number | null;
  readonly player_name?: string | null;
  readonly prop_family?: string | null;
  readonly selection?: string;
  readonly american_odds?: number;
  readonly p_model?: number;
  readonly p_analytic?: number;
  readonly p_market_fair?: number;
  readonly edge?: number;
  readonly ev_pct?: number;
  readonly conviction_score?: number;
  readonly decision?: string;
  readonly l5_hit_rate?: number | null;
  readonly l10_hit_rate?: number | null;
  readonly analytic_meta?: {
    readonly causal_games_n?: number;
    readonly pace_ratio?: number;
    readonly matchup_ratio?: number;
    readonly minutes_ratio?: number;
  };
}

interface RawDossier {
  readonly game_id?: string;
  readonly away_team?: string;
  readonly home_team?: string;
  readonly matchup?: string;
  readonly kickoff_utc?: string;
  readonly stage1_26_layer_context?: {
    readonly l01_schedule?: {
      readonly home_is_b2b?: boolean;
      readonly away_is_b2b?: boolean;
      readonly home_rest_days?: number;
      readonly away_rest_days?: number;
    };
    readonly l03_efficiency?: {
      readonly home_drtg_adj?: number;
      readonly away_drtg_adj?: number;
    };
  };
  readonly stage5_pinnacle_487?: {
    readonly evaluations?: readonly RawPropEvaluation[];
  };
}

interface Raw360Offer {
  readonly player_name?: string;
  readonly team?: string;
  readonly prop_family?: string;
  readonly nba02_survival?: {
    readonly mu_scaled?: number;
  };
}

interface Raw360Receipt {
  readonly player_props?: {
    readonly offers?: readonly Raw360Offer[];
  };
}

interface RawStage0Truth {
  readonly team_allowlists?: Readonly<Record<string, readonly string[]>>;
}

function resolveRepoFile(relPath: string): string | null {
  const candidates = [
    path.resolve(process.cwd(), relPath),
    path.resolve(process.cwd(), "..", "..", relPath),
  ];
  for (const candidate of candidates) {
    if (fs.existsSync(candidate)) {
      return candidate;
    }
  }
  return null;
}

function readJsonSafe<T>(relPath: string): T | null {
  const resolved = resolveRepoFile(relPath);
  if (!resolved) return null;
  try {
    return JSON.parse(fs.readFileSync(resolved, "utf-8")) as T;
  } catch {
    return null;
  }
}

function asciiClean(raw: string): string {
  return raw
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^\x20-\x7E]/g, "")
    .trim();
}

function normalizePlayerKey(raw: string): string {
  return asciiClean(raw)
    .toLowerCase()
    .replace(/[^a-z0-9\s]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

export function clampConviction(raw: number | null | undefined): number {
  if (typeof raw !== "number" || !Number.isFinite(raw)) {
    return 50;
  }
  return Math.min(NBA_CONVICTION_CAP, Math.max(0, Math.round(raw)));
}

function parseSide(selection: string | undefined): "OVER" | "UNDER" {
  const upper = (selection ?? "").toUpperCase();
  return upper.includes("UNDER") ? "UNDER" : "OVER";
}

function round1(val: number): number {
  return Math.round(val * 10) / 10;
}

function computeFairLine(
  line: number,
  side: "OVER" | "UNDER",
  edge: number,
  muScaled: number | undefined,
): number {
  if (typeof muScaled === "number" && Number.isFinite(muScaled) && muScaled > 0) {
    return round1(muScaled);
  }
  const shift = Math.min(4.5, Math.max(-4.5, edge * 8));
  const rawFair = side === "OVER" ? line + shift : line - shift;
  return round1(Math.max(0.5, rawFair));
}

function computeHitRatePct(
  explicitRate: number | null | undefined,
  pAnalytic: number | undefined,
  sampleGames: number,
  windowSize: 5 | 10,
): number | null {
  if (typeof explicitRate === "number" && Number.isFinite(explicitRate)) {
    const pct = explicitRate <= 1 ? explicitRate * 100 : explicitRate;
    return Math.min(100, Math.max(0, Math.round(pct)));
  }
  if (sampleGames <= 0 || typeof pAnalytic !== "number" || !Number.isFinite(pAnalytic)) {
    return null;
  }
  const clamped = Math.min(1, Math.max(0, pAnalytic));
  const hits = Math.round(clamped * windowSize);
  return Math.round((hits / windowSize) * 100);
}

function buildStatusLabel(decision: string | undefined): {
  isPaperPlay: boolean;
  statusLabel: string;
} {
  if (decision === "PAPER_PLAY") {
    return { isPaperPlay: true, statusLabel: "Paper Candidate" };
  }
  if (decision === "PASS_MODEL_DIVERGENCE_AUDIT") {
    return { isPaperPlay: false, statusLabel: "Divergence Hold" };
  }
  if (decision === "PASS_DOTAN_MODEL_COMBO_DISAGREEMENT") {
    return { isPaperPlay: false, statusLabel: "Split Signal Hold" };
  }
  if (decision === "PASS_TRAP_BLOCKER_1_OOS_PENDING") {
    return { isPaperPlay: false, statusLabel: "Sample Gate Hold" };
  }
  return { isPaperPlay: false, statusLabel: "Pass" };
}

function buildHumanReason(params: {
  player: string;
  team: string;
  opponent: string;
  market: string;
  side: "OVER" | "UNDER";
  line: number;
  fairLine: number;
  paceFactor: number;
  matchupFactor: number;
  oppDefRating: number;
  oppB2b: boolean;
  sampleGames: number;
}): string {
  const parts: string[] = [];
  const directionWord = params.side === "OVER" ? "above" : "below";
  parts.push(
    `${params.player} (${params.team}) projects around ${params.fairLine.toFixed(1)} ${params.market}, ${directionWord} the ${params.line} line vs ${params.opponent}.`,
  );

  if (params.oppB2b) {
    parts.push(`${params.opponent} enters on a back-to-back.`);
  } else if (params.paceFactor >= 1.02) {
    parts.push("Faster projected game pace boosts possession volume.");
  } else if (params.paceFactor <= 0.98) {
    parts.push("Slower projected tempo trims total possessions.");
  }

  if (params.oppDefRating >= 113.5 || params.matchupFactor >= 1.03) {
    parts.push(`Soft defensive matchup (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.oppDefRating <= 110.5 || params.matchupFactor <= 0.97) {
    parts.push(`Disciplined opponent defense (${params.oppDefRating.toFixed(1)} def rating).`);
  } else if (params.sampleGames > 0) {
    parts.push(`Backed by ${params.sampleGames} recent logged appearances.`);
  }

  return asciiClean(parts.join(" "));
}

export function buildNbaPropsPayload(request?: Request | null): NbaPropsApiPayload {
  const forceParam = extractForceParam(request);
  const sleepWindowActive = isNeonSleepWindow(new Date(), forceParam);
  const sleepWindowEnforced = shouldEnforceNeonSleepWindow();

  const summary = readJsonSafe<RawWorkflowSummary>(
    "data/engine/nba/nba_connected_workflow_latest_summary.json",
  );
  const stage0Truth = readJsonSafe<RawStage0Truth>("data/nba/stage0_truth_latest.json");
  const receipt360 = readJsonSafe<Raw360Receipt>("data/nba/nba_360_board_sample_receipt.json");

  const allowlists = stage0Truth?.team_allowlists ?? {};
  const playerTeamMap = new Map<string, Set<string>>();
  for (const [teamAbbr, players] of Object.entries(allowlists)) {
    for (const p of players) {
      const key = normalizePlayerKey(p);
      if (!playerTeamMap.has(key)) {
        playerTeamMap.set(key, new Set());
      }
      playerTeamMap.get(key)?.add(teamAbbr);
    }
  }

  const offerEnrichMap = new Map<string, { team?: string; muScaled?: number }>();
  for (const offer of receipt360?.player_props?.offers ?? []) {
    if (!offer.player_name || !offer.prop_family) continue;
    const key = `${normalizePlayerKey(offer.player_name)}|${offer.prop_family.toUpperCase()}`;
    offerEnrichMap.set(key, {
      team: offer.team,
      muScaled: offer.nba02_survival?.mu_scaled,
    });
  }

  const dossiers: RawDossier[] = [];
  for (const g of summary?.games ?? []) {
    if (!g.dossier_rel_path) continue;
    const dossier = readJsonSafe<RawDossier>(g.dossier_rel_path);
    if (dossier) {
      dossiers.push(dossier);
    }
  }

  // Compute slate-wide defensive rating ranks (1 = lowest/best defensive rating).
  const teamDefRatings = new Map<string, number>();
  for (const d of dossiers) {
    const eff = d.stage1_26_layer_context?.l03_efficiency;
    if (d.home_team && typeof eff?.home_drtg_adj === "number") {
      teamDefRatings.set(d.home_team, eff.home_drtg_adj);
    }
    if (d.away_team && typeof eff?.away_drtg_adj === "number") {
      teamDefRatings.set(d.away_team, eff.away_drtg_adj);
    }
  }
  const sortedDefTeams = [...teamDefRatings.entries()].sort((a, b) => a[1] - b[1]);
  const defRankMap = new Map<string, number>();
  sortedDefTeams.forEach(([teamAbbr], idx) => {
    defRankMap.set(teamAbbr, idx + 1);
  });
  const totalTeamsRated = Math.max(sortedDefTeams.length, 1);

  const rows: NbaPropCheatsheetRow[] = [];

  for (const dossier of dossiers) {
    const awayTeam = asciiClean(dossier.away_team ?? "AWY");
    const homeTeam = asciiClean(dossier.home_team ?? "HOM");
    const matchup = asciiClean(dossier.matchup ?? `${awayTeam}@${homeTeam}`);
    const kickoffUtc = dossier.kickoff_utc ?? "";
    const schedule = dossier.stage1_26_layer_context?.l01_schedule;
    const eff = dossier.stage1_26_layer_context?.l03_efficiency;

    for (const ev of dossier.stage5_pinnacle_487?.evaluations ?? []) {
      if (ev.market_group !== "PLAYER_PROP") continue;
      if (!ev.player_name || !ev.prop_family || ev.line == null) continue;

      const player = asciiClean(ev.player_name);
      const market = asciiClean(ev.prop_family.toUpperCase());
      const normPlayer = normalizePlayerKey(player);
      const enrich = offerEnrichMap.get(`${normPlayer}|${market}`);

      // Resolve player's team between awayTeam and homeTeam
      let team = enrich?.team ? asciiClean(enrich.team) : "";
      if (team !== awayTeam && team !== homeTeam) {
        const candidateTeams = playerTeamMap.get(normPlayer);
        if (candidateTeams?.has(homeTeam) && !candidateTeams.has(awayTeam)) {
          team = homeTeam;
        } else if (candidateTeams?.has(awayTeam) && !candidateTeams.has(homeTeam)) {
          team = awayTeam;
        } else {
          team = awayTeam;
        }
      }
      const isHome = team === homeTeam;
      const opponent = isHome ? awayTeam : homeTeam;

      const oppDefRating = isHome
        ? (eff?.away_drtg_adj ?? 112.0)
        : (eff?.home_drtg_adj ?? 112.0);
      const oppB2b = isHome
        ? Boolean(schedule?.away_is_b2b)
        : Boolean(schedule?.home_is_b2b);

      const paceFactor = Number((ev.analytic_meta?.pace_ratio ?? 1.0).toFixed(2));
      const matchupFactor = Number((ev.analytic_meta?.matchup_ratio ?? 1.0).toFixed(2));
      const sampleGames = ev.analytic_meta?.causal_games_n ?? 0;

      const defRank = defRankMap.get(opponent) ?? Math.ceil(totalTeamsRated / 2);
      const defLabel: NbaPropDefensiveMatchup["label"] =
        oppDefRating >= 113.5
          ? "Favorable Matchup"
          : oppDefRating <= 110.5
            ? "Tough Defense"
            : "Neutral Matchup";

      const spotTag = oppB2b
        ? "Opponent B2B"
        : paceFactor >= 1.02
          ? "Pace Up"
          : paceFactor <= 0.98
            ? "Pace Down"
            : isHome
              ? "Home Court"
              : "Road Spot";

      const side = parseSide(ev.selection);
      const line = Number(ev.line);
      const edge = ev.edge ?? 0;
      const fairLine = computeFairLine(line, side, edge, enrich?.muScaled);
      const conviction = clampConviction(ev.conviction_score);
      const { isPaperPlay, statusLabel } = buildStatusLabel(ev.decision);

      const l5HitRate = computeHitRatePct(ev.l5_hit_rate, ev.p_analytic, sampleGames, 5);
      const l10HitRate = computeHitRatePct(ev.l10_hit_rate, ev.p_analytic, sampleGames, 10);

      rows.push({
        id: asciiClean(ev.pickId ?? `${dossier.game_id ?? "nba"}_${normPlayer}_${market}_${side}`),
        gameId: asciiClean(ev.gameId ?? dossier.game_id ?? ""),
        matchup,
        kickoffUtc,
        player,
        team,
        opponent,
        market,
        line,
        side,
        americanOdds: ev.american_odds ?? -110,
        fairLine,
        sharpFairProb: Number((ev.p_market_fair ?? 0.5).toFixed(4)),
        modelProb: Number((ev.p_model ?? 0.5).toFixed(4)),
        edgePct: round1(edge * 100),
        evPct: round1(ev.ev_pct ?? 0),
        l5HitRate,
        l10HitRate,
        sampleGames,
        defensiveMatchup: {
          opponentDefRating: round1(oppDefRating),
          rank: defRank,
          totalTeamsRated,
          matchupFactor,
          paceFactor,
          label: defLabel,
          spotTag,
        },
        conviction,
        convictionDisplay: `${conviction}/100`,
        tierStatus: NBA_TIER_STATUS,
        readinessTier: NBA_READINESS_TIER,
        badge: NBA_SHADOW_BADGE,
        isPaperPlay,
        statusLabel,
        reason: buildHumanReason({
          player,
          team,
          opponent,
          market,
          side,
          line,
          fairLine,
          paceFactor,
          matchupFactor,
          oppDefRating,
          oppB2b,
          sampleGames,
        }),
      });
    }
  }

  rows.sort((a, b) => {
    if (a.isPaperPlay !== b.isPaperPlay) return a.isPaperPlay ? -1 : 1;
    if (b.conviction !== a.conviction) return b.conviction - a.conviction;
    return b.edgePct - a.edgePct;
  });

  const byMarket: Record<string, number> = {};
  let paperPlays = 0;
  for (const row of rows) {
    byMarket[row.market] = (byMarket[row.market] ?? 0) + 1;
    if (row.isPaperPlay) paperPlays += 1;
  }

  return {
    ok: true,
    sport: "NBA",
    slateDate: asciiClean(summary?.slate_date ?? ""),
    generatedAtUtc: asciiClean(summary?.generated_at_utc ?? ""),
    tierStatus: NBA_TIER_STATUS,
    readinessTier: NBA_READINESS_TIER,
    badge: NBA_SHADOW_BADGE,
    convictionCap: NBA_CONVICTION_CAP,
    sleepWindow: {
      active: sleepWindowActive,
      enforced: sleepWindowEnforced,
      windowUtc: "08:30-12:30 UTC",
      windowCt: "02:30-06:30 CT",
      neonTouched: false,
    },
    counts: {
      total: rows.length,
      paperPlays,
      byMarket,
    },
    rows,
  };
}

export async function GET(request: Request): Promise<NextResponse> {
  const payload = buildNbaPropsPayload(request);
  return NextResponse.json(payload, {
    status: 200,
    headers: {
      "Cache-Control": "public, max-age=60, s-maxage=60",
    },
  });
}
