// Vercel cron - NBA Sovereign V1 slate readiness & Stage-0/TIER_B probe.
//
// Auth: Bearer CRON_SECRET via cronAuthError (bearer_only).
// Sleep window: strictly skips all DB queries during 02:30-06:30 America/Chicago
// (08:30-12:30 UTC in CST) before touching Neon.
// Phases: ?phase=midday|live|settle (defaults to live).
// Never flips LIVE_BOARD, PUBLISH_LEDGER, PUBLIC_PICKS_ENABLED, or PERFORMANCE_STATS.

import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { NextResponse } from "next/server";
import { db, isStubMode } from "@sports/db";
import { jsonNoStore } from "@/lib/api/no-store";
import { cronAuthError } from "@/lib/cron/authorize";
import {
  extractForceParam,
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 300;

export type NbaCronPhase = "midday" | "live" | "settle";

const VALID_PHASES = new Set<NbaCronPhase>(["midday", "live", "settle"]);
const TIER_B_LABEL = "TIER_B_ENVIRONMENT_INTEL_AND_PAPER_LEARNING";
const MIN_LIVE_PINNACLE_487_PAPER_N = 150;
const DEFAULT_CLOSING_WINDOW_MINUTES: readonly number[] = [1, 15];
const DEFAULT_PRIORITY_PROP_MARKETS: readonly string[] = ["PTS", "REB"];
const DEFAULT_SUPPORTED_GAME_MARKETS: readonly string[] = ["moneyline", "spread", "total"];
const DEFAULT_FREE_FIRST_SETTLEMENT_UTC = "07:25";

function resolveRepoDataFile(relPath: string): string | null {
  const candidates = [
    resolve(process.cwd(), relPath),
    resolve(process.cwd(), "..", relPath),
    resolve(process.cwd(), "..", "..", relPath),
  ];
  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }
  return null;
}

function readJsonSafe(relPath: string): Record<string, unknown> | null {
  const resolved = resolveRepoDataFile(relPath);
  if (!resolved) return null;
  try {
    const raw = readFileSync(resolved, "utf8");
    const parsed: unknown = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
    return null;
  } catch {
    return null;
  }
}

function asString(v: unknown): string | null {
  return typeof v === "string" && v.trim().length > 0 ? v.trim() : null;
}

function asNumber(v: unknown): number | null {
  return typeof v === "number" && Number.isFinite(v) ? v : null;
}

function asArrayLength(v: unknown): number {
  return Array.isArray(v) ? v.length : 0;
}

function asNumberList(v: unknown, fallback: readonly number[]): readonly number[] {
  if (!Array.isArray(v)) return fallback;
  const parsed = v.filter((item): item is number => typeof item === "number" && Number.isFinite(item));
  return parsed.length > 0 ? parsed : fallback;
}

function asStringList(v: unknown, fallback: readonly string[]): readonly string[] {
  if (!Array.isArray(v)) return fallback;
  const parsed = v
    .map((item) => (typeof item === "string" ? item.trim() : ""))
    .filter((item) => item.length > 0);
  return parsed.length > 0 ? parsed : fallback;
}

export async function GET(request: Request): Promise<NextResponse> {
  const denied = cronAuthError(request);
  if (denied) return denied;

  const now = new Date();
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now, extractForceParam(request))) {
    return neonSleepSkipResponse("refresh-nba-slate");
  }

  const url = new URL(request.url);
  const rawPhase = (url.searchParams.get("phase") ?? "live").trim().toLowerCase();
  if (!VALID_PHASES.has(rawPhase as NbaCronPhase)) {
    return jsonNoStore(
      {
        ok: false,
        cron: "refresh-nba-slate",
        error: "Invalid phase; expected midday, live, or settle",
      },
      { status: 400 },
    );
  }
  const phase = rawPhase as NbaCronPhase;

  const stage0 = readJsonSafe("data/nba/stage0_truth_latest.json");
  const workflow = readJsonSafe("data/engine/nba/nba_connected_workflow_latest_summary.json");
  const pretipoffGate = readJsonSafe("data/engine/nba/nba_pretipoff_gate_latest.json");
  const modelHealth = readJsonSafe("data/calibration/nba_model_health.json");
  const phase2Fusion = readJsonSafe("data/calibration/nba_phase2_distillation_and_fusion_report.json");

  const stage0Summary = {
    present: stage0 !== null,
    slateDate: asString(stage0?.["slate_date"]),
    generatedAtUtc: asString(stage0?.["generated_at_utc"]),
    stage0ReceiptSha256: asString(stage0?.["stage0_receipt_sha256"]),
    scratchedCount: asArrayLength(stage0?.["scratched_players"]),
    doubtfulCount: asArrayLength(stage0?.["doubtful_players"]),
    bookPulledCount: asArrayLength(stage0?.["book_pulled_star_names"]),
    questionableReturnersCount: asArrayLength(stage0?.["questionable_returner_names"]),
  };

  const stage5Selection =
    workflow?.["stage5_slate_selection"] &&
    typeof workflow["stage5_slate_selection"] === "object"
      ? (workflow["stage5_slate_selection"] as Record<string, unknown>)
      : null;
  const rawTierBGate =
    stage5Selection?.["tier_b_gate_status"] &&
    typeof stage5Selection["tier_b_gate_status"] === "object"
      ? (stage5Selection["tier_b_gate_status"] as Record<string, unknown>)
      : null;

  const historicalOosPassed = rawTierBGate?.["historical_oos_passed"] === true;
  const livePaperN = asNumber(rawTierBGate?.["live_pinnacle_487_paper_n"]) ?? 0;
  const minRequired =
    asNumber(rawTierBGate?.["live_pinnacle_487_min_n_required"]) ?? MIN_LIVE_PINNACLE_487_PAPER_N;
  const liveSamplePassed =
    rawTierBGate?.["live_pinnacle_487_sample_passed"] === true && livePaperN >= minRequired;
  const tierAUnlocked =
    rawTierBGate?.["unlocked"] === true && historicalOosPassed && liveSamplePassed;

  // Fail-closed TIER_B gate: official public NBA picks stay locked until both
  // historical OOS and live Pinnacle 487 n >= 150 closing-line paper sample pass.
  const tierBStatus = {
    readinessTier: asString(workflow?.["readiness_tier"]) ?? TIER_B_LABEL,
    publishOfficialPicksAllowed: false,
    paperLedgerOnly: tierAUnlocked ? Boolean(workflow?.["paper_ledger_only"]) : true,
    historicalOosPassed,
    livePinnacle487PaperN: livePaperN,
    livePinnacle487MinRequired: minRequired,
    livePinnacle487SamplePassed: liveSamplePassed,
    unlocked: tierAUnlocked,
    failClosed: !tierAUnlocked,
  };

  const workflowReadiness = {
    present: workflow !== null,
    slateDate: asString(workflow?.["slate_date"]),
    generatedAtUtc: asString(workflow?.["generated_at_utc"]),
    gamesTotalCount: asNumber(workflow?.["games_total_count"]) ?? 0,
    gamesCompletedCount: asNumber(workflow?.["games_completed_count"]) ?? 0,
    selectedPaperPlaysCount: asArrayLength(stage5Selection?.["selected_paper_plays"]),
    stage0ReceiptSha256: asString(workflow?.["stage0_receipt_sha256"]),
    pretipoffGatePresent: pretipoffGate !== null,
    pretipoffGatePassed: pretipoffGate?.["gate_passed"] === true,
  };

  const healthPromo =
    modelHealth?.["promotion_gate"] && typeof modelHealth["promotion_gate"] === "object"
      ? (modelHealth["promotion_gate"] as Record<string, unknown>)
      : null;
  const captureSchedule =
    modelHealth?.["capture_schedule"] && typeof modelHealth["capture_schedule"] === "object"
      ? (modelHealth["capture_schedule"] as Record<string, unknown>)
      : null;
  const fusionTarget =
    phase2Fusion?.["target_check"] && typeof phase2Fusion["target_check"] === "object"
      ? (phase2Fusion["target_check"] as Record<string, unknown>)
      : null;

  const phase2Pinnacle487 = {
    closingCaptureWindowMinutes: asNumberList(
      captureSchedule?.["pinnacle_487_closing_window_minutes"],
      DEFAULT_CLOSING_WINDOW_MINUTES,
    ),
    priorityPropMarkets: asStringList(
      captureSchedule?.["priority_prop_markets"],
      DEFAULT_PRIORITY_PROP_MARKETS,
    ),
    supportedGameMarkets: asStringList(
      captureSchedule?.["supported_game_markets"],
      DEFAULT_SUPPORTED_GAME_MARKETS,
    ),
    freeFirstSettlementUtc:
      asString(captureSchedule?.["free_first_settlement_utc"]) ?? DEFAULT_FREE_FIRST_SETTLEMENT_UTC,
    captureActiveForPhase: phase === "live",
    settlementActiveForPhase: phase === "settle",
    modelHealthPresent: modelHealth !== null,
    phase2ReportPresent: phase2Fusion !== null,
    walkforwardFusedBrierMl: asNumber(healthPromo?.["walkforward_fused_brier_ml"]),
    walkforwardMarketBrierMl: asNumber(healthPromo?.["walkforward_market_brier_ml"]),
    moneylineTargetPassed: fusionTarget?.["moneyline_target_passed"] === true,
    allNbaFusedBeatsMarket: fusionTarget?.["all_nba_fused_beats_market"] === true,
  };

  let neonStatus: {
    queried: boolean;
    stubMode: boolean;
    latestSealedPacketId: string | null;
    latestLineupAuditId: string | null;
    error: string | null;
  } = {
    queried: false,
    stubMode: isStubMode(),
    latestSealedPacketId: null,
    latestLineupAuditId: null,
    error: null,
  };

  if (!isStubMode()) {
    try {
const DAILY_SLATE_WINDOW_SLOTS: readonly string[] = ["DAILY_MORNING", "daily_slate"];

      const dbAny = db as unknown as {
        nbaSealedSlatePacket?: {
          findFirst?: (args: {
            where?: { windowSlot?: string | { in: readonly string[] } };
            orderBy: { sealedAt: "desc" };
            select: { id: true };
          }) => Promise<{ id: string } | null>;
        };
        nbaLineupSheafAudit?: {
          findFirst?: (args: {
            orderBy: { auditedAt: "desc" };
            select: { id: true };
          }) => Promise<{ id: string } | null>;
        };
      };
      const [packet, audit] = await Promise.all([
        typeof dbAny?.nbaSealedSlatePacket?.findFirst === "function"
          ? dbAny.nbaSealedSlatePacket.findFirst({
              where: { windowSlot: { in: DAILY_SLATE_WINDOW_SLOTS } },
              orderBy: { sealedAt: "desc" },
              select: { id: true },
            })
          : Promise.resolve(null),
        typeof dbAny?.nbaLineupSheafAudit?.findFirst === "function"
          ? dbAny.nbaLineupSheafAudit.findFirst({
              orderBy: { auditedAt: "desc" },
              select: { id: true },
            })
          : Promise.resolve(null),
      ]);
      neonStatus = {
        queried: true,
        stubMode: false,
        latestSealedPacketId: packet?.id ?? null,
        latestLineupAuditId: audit?.id ?? null,
        error: null,
      };
    } catch (err) {
      neonStatus = {
        queried: true,
        stubMode: false,
        latestSealedPacketId: null,
        latestLineupAuditId: null,
        error: err instanceof Error ? err.message : String(err),
      };
    }
  }

  return jsonNoStore({
    ok: true,
    cron: "refresh-nba-slate",
    phase,
    checkedAtUtc: now.toISOString(),
    oddsApiRequired: false,
    mutatedPublicGates: false,
    stage0: stage0Summary,
    workflow: workflowReadiness,
    tierBGate: tierBStatus,
    phase2Pinnacle487,
    neon: neonStatus,
  });
}
