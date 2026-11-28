/**
 * Public-by-design read-only cross-book hold & fair-value feed (AGENT_BRIEF Part 2 #4).
 * GET-only, zero DB reads/writes, zero paid pick exposure; backed by tracked
 * crossbook_edges.csv with a 200-row cap, 60s CDN cache, and clientIp rate limiting.
 */
import { createHash, timingSafeEqual } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import {
  loadIntelFeedRows,
  normalizeIntelSport,
  SUPPORTED_INTEL_SPORTS,
} from "@/lib/intel/bundle-data";

const MAX_FEED_ROWS = 200;
const CACHE_HEADER = "public, s-maxage=60, stale-while-revalidate=120";

function timingSafeMatches(presented: string, expected: string): boolean {
  const a = createHash("sha256").update(presented, "utf8").digest();
  const b = createHash("sha256").update(expected, "utf8").digest();
  return timingSafeEqual(a, b);
}

function verifyApiKey(req: NextRequest): { ok: true; authenticated: boolean } | { ok: false } {
  const headerKey = req.headers.get("x-api-key")?.trim() ?? null;
  const authHeader = req.headers.get("authorization");
  const bearerKey = authHeader?.match(/^Bearer\s+(.+)$/i)?.[1]?.trim() ?? null;
  const presented = headerKey || bearerKey;
  const requireKey = process.env["GSE_INTEL_REQUIRE_API_KEY"] === "true";
  const secrets = [
    process.env["GSE_INTEL_API_KEY"]?.trim(),
    process.env["CRON_SECRET"]?.trim(),
    process.env["CRON_SECRET_PREVIOUS"]?.trim(),
  ].filter((s): s is string => Boolean(s));

  if (!presented) {
    return requireKey ? { ok: false } : { ok: true, authenticated: false };
  }
  if (secrets.length === 0) {
    return { ok: false };
  }
  const matched = secrets.some((s) => timingSafeMatches(presented, s));
  return matched ? { ok: true, authenticated: true } : { ok: false };
}

export async function GET(
  req: NextRequest,
  context: { params: { sport: string } },
): Promise<NextResponse> {
  const apiKeyAuth = verifyApiKey(req);
  if (!apiKeyAuth.ok) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Intel API"',
          "Cache-Control": "no-store",
        },
      },
    );
  }
  if (!apiKeyAuth.authenticated) {
    const rl = consumeRateLimit("api:intel:sport:get", clientIp(req), 120, 60_000);
    if (!rl.ok) {
      return NextResponse.json(
        { error: "rate_limited" },
        {
          status: 429,
          headers: { "Retry-After": String(rl.retryAfterSec), "Cache-Control": "no-store" },
        },
      );
    }
  }

  const sport = normalizeIntelSport(context.params.sport);
  if (!sport) {
    return NextResponse.json(
      {
        error: "unknown_sport",
        supportedSports: SUPPORTED_INTEL_SPORTS,
      },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }

  const limitParam = Number(req.nextUrl.searchParams.get("limit") ?? String(MAX_FEED_ROWS));
  const limit = Number.isFinite(limitParam)
    ? Math.max(1, Math.min(MAX_FEED_ROWS, Math.floor(limitParam)))
    : MAX_FEED_ROWS;

  const isPrivateAuthRead =
    apiKeyAuth.authenticated || process.env["GSE_INTEL_REQUIRE_API_KEY"] === "true";
  const { rows, staleness, sourceCount } = loadIntelFeedRows(sport, limit);

  return NextResponse.json(
    {
      sport: sport.toUpperCase(),
      count: rows.length,
      totalAvailable: sourceCount,
      maxRows: MAX_FEED_ROWS,
      cachedSeconds: isPrivateAuthRead ? 0 : 60,
      staleness,
      rows,
    },
    {
      status: 200,
      headers: {
        "Cache-Control": isPrivateAuthRead ? "private, no-store" : CACHE_HEADER,
        Vary: "Authorization, x-api-key",
      },
    },
  );
}
