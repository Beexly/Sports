/**
 * Cloudflare Worker Autonomous Edge Orchestrator for gse-data-refresh.
 * - Enforces 02:30-06:30 America/Chicago Neon sleep window
 * - Exposes GET /watchdog multi-surface probe (Storefront + ML Sidecar + Kit Worker + ESPN Scoreboard)
 * - Auto-revalidates Vercel & dispatches Beexly/gse-public-nfl-feed when STATUS_FINAL games are detected
 */

export interface ProofR2Bucket {
  put(
    key: string,
    value: string,
    opts?: {
      httpMetadata?: { contentType?: string };
      customMetadata?: Record<string, string>;
    },
  ): Promise<unknown>;
}

export interface ProofExportReceipt {
  readonly receiptId: string;
  readonly season: number;
  readonly week: number;
  readonly status: string;
  readonly sha256: string;
  readonly payload: Record<string, unknown>;
  readonly preKickoffImmutable?: boolean;
}

export interface ProofExportResult {
  readonly written: boolean;
  readonly key?: string;
  readonly reason?: string;
}

export interface Env {
  ORIGIN_URL?: string;
  ML_SERVICE_URL?: string;
  KIT_PREVIEWS_URL?: string;
  CRON_SECRET?: string;
  GSE_REVALIDATE_SECRET?: string;
  GITHUB_FEED_TOKEN?: string;
  PICK_REFRESH_QUEUE?: { send(msg: unknown): Promise<void> };
  FEED_DISPATCH_CACHE?: {
    get(key: string): Promise<string | null>;
    put(key: string, value: string, opts?: { expirationTtl?: number }): Promise<void>;
  };
  PROOF_EXPORTS?: ProofR2Bucket;
}

/** Fail-closed export of sealed STATUS_FINAL (or immutable pre-kickoff seal) proofs to R2 gse-proof-exports. */
export async function exportProofReceipt(
  env: Env,
  receipt: ProofExportReceipt,
): Promise<ProofExportResult> {
  if (!env.PROOF_EXPORTS) {
    return { written: false, reason: "r2_binding_unconfigured" };
  }
  const isFinal = receipt.status === "STATUS_FINAL";
  const isPreKickoffSeal = receipt.status === "PRE_KICKOFF_SEAL" && receipt.preKickoffImmutable === true;
  if (!isFinal && !isPreKickoffSeal) {
    return { written: false, reason: "non_final_status_rejected" };
  }
  const sha = receipt.sha256.trim();
  if (!/^[a-fA-F0-9]{64}$/.test(sha)) {
    return { written: false, reason: "invalid_sha256" };
  }
  const safeId = receipt.receiptId.replace(/[^a-zA-Z0-9._-]/g, "_");
  if (!safeId) {
    return { written: false, reason: "invalid_receipt_id" };
  }
  const key = `proofs/${receipt.season}/week-${receipt.week}/${safeId}.json`;
  await env.PROOF_EXPORTS.put(key, JSON.stringify(receipt), {
    httpMetadata: { contentType: "application/json" },
    customMetadata: {
      sha256: sha.toLowerCase(),
      status: receipt.status,
    },
  });
  return { written: true, key };
}

const DISPATCHED_FINAL_FEED_KEYS = new Set<string>();

const ESPN_SCOREBOARD_URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard";

function isChicagoNeonSleepWindow(now: Date = new Date()): boolean {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(now);
  const byType = new Map(parts.map((p) => [p.type, p.value]));
  const rawHour = Number.parseInt(byType.get("hour") ?? "0", 10);
  const hour = rawHour === 24 ? 0 : rawHour;
  const minute = Number.parseInt(byType.get("minute") ?? "0", 10);
  const minuteOfDay = hour * 60 + minute;
  return minuteOfDay >= 150 && minuteOfDay < 390; // 02:30 - 06:30 CT
}

async function probeUrl(name: string, url: string, timeoutMs = 15000): Promise<{ name: string; url: string; status: number; ok: boolean }> {
  try {
    const res = await fetch(url, {
      headers: { "User-Agent": "Mozilla/5.0 gse-edge-watchdog/1.0" },
      signal: AbortSignal.timeout(timeoutMs),
    });
    return { name, url, status: res.status, ok: res.ok };
  } catch {
    return { name, url, status: 0, ok: false };
  }
}

async function readEspnScoreboardSummary(): Promise<{
  ok: boolean;
  week: number | null;
  totalGames: number;
  finalGames: number;
  finalEventIds: string[];
  liveGames: number;
  scheduledGames: number;
}> {
  try {
    const res = await fetch(ESPN_SCOREBOARD_URL, {
      headers: { "User-Agent": "gse-edge-watchdog/1.0" },
      signal: AbortSignal.timeout(8000),
    });
    if (!res.ok) {
      return { ok: false, week: null, totalGames: 0, finalGames: 0, finalEventIds: [], liveGames: 0, scheduledGames: 0 };
    }
    const json = (await res.json()) as {
      week?: { number?: number };
      events?: Array<{ id?: string; competitions?: Array<{ status?: { type?: { name?: string } } }> }>;
    };
    let finalGames = 0;
    const finalEventIds: string[] = [];
    let liveGames = 0;
    let scheduledGames = 0;
    const events = json.events ?? [];
    for (const ev of events) {
      const st = ev.competitions?.[0]?.status?.type?.name ?? "";
      if (st === "STATUS_FINAL") {
        finalGames += 1;
        if (typeof ev.id === "string" && ev.id.trim().length > 0) {
          finalEventIds.push(ev.id.trim());
        }
      }
      else if (st === "STATUS_IN_PROGRESS" || st === "STATUS_HALFTIME") liveGames += 1;
      else if (st === "STATUS_SCHEDULED") scheduledGames += 1;
    }
    finalEventIds.sort();
    return {
      ok: true,
      week: typeof json.week?.number === "number" ? json.week.number : null,
      totalGames: events.length,
      finalGames,
      finalEventIds,
      liveGames,
      scheduledGames,
    };
  } catch {
    return { ok: false, week: null, totalGames: 0, finalGames: 0, finalEventIds: [], liveGames: 0, scheduledGames: 0 };
  }
}

async function runWatchdogAudit(env: Env): Promise<{
  ok: boolean;
  allHealthy: boolean;
  neonSleepWindowActive: boolean;
  checkedAtUtc: string;
  surfaces: Array<{ name: string; url: string; status: number; ok: boolean }>;
  nflScoreboard: Awaited<ReturnType<typeof readEspnScoreboardSummary>>;
}> {
  const origin = (env.ORIGIN_URL ?? "https://www.galaxysportsedge.com").replace(/\/+$/, "");
  const mlUrl = (env.ML_SERVICE_URL ?? "https://gse-ml-service-z3nslqwvla-uc.a.run.app").replace(/\/+$/, "");
  const publicFeedUrl = "https://raw.githubusercontent.com/Beexly/gse-public-nfl-feed/main/data/2026/latest/master_dataset.json";

  const [health, evApi, evStream, contextApi, codexHub, mlHealth, publicFeedProbe, nflScoreboard] = await Promise.all([
    probeUrl("web_health", `${origin}/api/health`),
    probeUrl("ev_api", `${origin}/api/ev`),
    probeUrl("ev_stream", `${origin}/api/ev/stream`),
    probeUrl("context_api", `${origin}/api/context`),
    probeUrl("codex_hub", `${origin}/codex`),
    probeUrl("ml_service", `${mlUrl}/health`),
    probeUrl("public_nfl_feed", publicFeedUrl),
    readEspnScoreboardSummary(),
  ]);

  const surfaces = [health, evApi, evStream, contextApi, codexHub, mlHealth, publicFeedProbe];
  const allHealthy = surfaces.every((s) => s.ok) && nflScoreboard.ok;
  return {
    ok: true,
    allHealthy,
    neonSleepWindowActive: isChicagoNeonSleepWindow(),
    checkedAtUtc: new Date().toISOString(),
    surfaces,
    nflScoreboard,
  };
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    if (url.pathname === "/health") {
      return Response.json({
        ok: true,
        worker: "gse-data-refresh",
        runtime: "cloudflare-workers",
        neonSleepWindowActive: isChicagoNeonSleepWindow(),
      });
    }
    if (url.pathname === "/watchdog") {
      const report = await runWatchdogAudit(env);
      return Response.json(report, { status: report.allHealthy ? 200 : 207 });
    }
    if (request.method === "POST" && url.pathname === "/enqueue") {
      if (env.PICK_REFRESH_QUEUE) {
        await env.PICK_REFRESH_QUEUE.send({ trigger: "manual", requestedAt: new Date().toISOString() });
      }
      return Response.json({ ok: true, queued: Boolean(env.PICK_REFRESH_QUEUE) });
    }
    return new Response("gse-data-refresh autonomous edge orchestrator active", { status: 200 });
  },

  async scheduled(controller: { cron: string }, env: Env): Promise<void> {
    if (isChicagoNeonSleepWindow()) {
      console.log("[gse-data-refresh] skipped scheduled tick inside 02:30-06:30 CT Neon sleep window");
      return;
    }

    const origin = (env.ORIGIN_URL ?? "https://www.galaxysportsedge.com").replace(/\/+$/, "");
    const mlUrl = (env.ML_SERVICE_URL ?? "https://gse-ml-service-z3nslqwvla-uc.a.run.app").replace(/\/+$/, "");

    if (env.PICK_REFRESH_QUEUE) {
      await env.PICK_REFRESH_QUEUE.send({
        trigger: "cron",
        cron: controller.cron,
        scheduledAt: new Date().toISOString(),
      });
    }

    // Warm edge /ev + /api/context caches, Cloud Run ML sidecar, and check ESPN final whistles in parallel
    const [, , , sb] = await Promise.all([
      probeUrl("ev_warm", `${origin}/api/ev`),
      probeUrl("context_warm", `${origin}/api/context`),
      probeUrl("ml_warm", `${mlUrl}/health`),
      readEspnScoreboardSummary(),
    ]);

    if (sb.finalGames > 0) {
      const dispatchKey = `nfl-final:${sb.week ?? "na"}:${
        sb.finalEventIds.length > 0 ? sb.finalEventIds.join(",") : String(sb.finalGames)
      }`;
      const alreadyDispatchedMem = DISPATCHED_FINAL_FEED_KEYS.has(dispatchKey);
      const alreadyDispatchedKv =
        !alreadyDispatchedMem && env.FEED_DISPATCH_CACHE
          ? Boolean(await env.FEED_DISPATCH_CACHE.get(dispatchKey).catch(() => null))
          : false;

      if (!alreadyDispatchedMem && !alreadyDispatchedKv) {
        if (env.GSE_REVALIDATE_SECRET) {
          await fetch(`${origin}/api/revalidate`, {
            method: "POST",
            headers: {
              Authorization: `Bearer ${env.GSE_REVALIDATE_SECRET}`,
              "Content-Type": "application/json",
            },
            body: JSON.stringify({ tags: ["nfl-stats", "nfl-standings", "nfl-active-slate"] }),
          }).catch(() => undefined);
        }
        if (env.GITHUB_FEED_TOKEN) {
          const dispatchRes = await fetch("https://api.github.com/repos/Beexly/gse-public-nfl-feed/dispatches", {
            method: "POST",
            headers: {
              Authorization: `Bearer ${env.GITHUB_FEED_TOKEN}`,
              Accept: "application/vnd.github+json",
              "User-Agent": "gse-edge-watchdog/1.0",
            },
            body: JSON.stringify({
              event_type: "nfl-game-final",
              client_payload: {
                finalGames: sb.finalGames,
                finalEventIds: sb.finalEventIds,
                week: sb.week,
              },
            }),
          }).catch(() => null);
          if (dispatchRes?.ok) {
            if (DISPATCHED_FINAL_FEED_KEYS.size >= 128) {
              const oldest = DISPATCHED_FINAL_FEED_KEYS.values().next().value;
              if (oldest) DISPATCHED_FINAL_FEED_KEYS.delete(oldest);
            }
            DISPATCHED_FINAL_FEED_KEYS.add(dispatchKey);
            if (env.FEED_DISPATCH_CACHE) {
              await env.FEED_DISPATCH_CACHE.put(dispatchKey, new Date().toISOString(), {
                expirationTtl: 7 * 24 * 3600,
              }).catch(() => undefined);
            }
          } else if (dispatchRes) {
            console.error(`[gse-data-refresh] github dispatch failed: HTTP ${dispatchRes.status}`);
          }
        }
      }
    }

    if (env.CRON_SECRET) {
      const refreshRes = await fetch(`${origin}/api/cron/refresh-odds`, {
        method: "GET",
        headers: { Authorization: `Bearer ${env.CRON_SECRET}` },
      }).catch(() => null);
      if (!refreshRes || !refreshRes.ok) {
        console.error(
          `[gse-data-refresh] refresh-odds failed: ${refreshRes ? `HTTP ${refreshRes.status}` : "network error"}`,
        );
      }
    }
  },
};
