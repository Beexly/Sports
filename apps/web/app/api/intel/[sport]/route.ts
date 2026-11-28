/**
 * Public-by-design read-only cross-book hold & fair-value feed (AGENT_BRIEF Part 2 #4).
 * GET-only, zero DB reads/writes, zero paid pick exposure; backed by tracked
 * crossbook_edges.csv with a 200-row cap, 60s CDN cache, and clientIp rate limiting.
 */
import { NextRequest, NextResponse } from "next/server";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import {
  loadIntelFeedRows,
  normalizeIntelSport,
  SUPPORTED_INTEL_SPORTS,
} from "@/lib/intel/bundle-data";

const MAX_FEED_ROWS = 200;
const CACHE_HEADER = "public, s-maxage=60, stale-while-revalidate=120";

export async function GET(
  req: NextRequest,
  context: { params: { sport: string } },
): Promise<NextResponse> {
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

  const { rows, staleness, sourceCount } = loadIntelFeedRows(sport, limit);

  return NextResponse.json(
    {
      sport: sport.toUpperCase(),
      count: rows.length,
      totalAvailable: sourceCount,
      maxRows: MAX_FEED_ROWS,
      cachedSeconds: 60,
      staleness,
      rows,
    },
    {
      status: 200,
      headers: { "Cache-Control": CACHE_HEADER },
    },
  );
}
