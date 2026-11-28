import { NextRequest, NextResponse } from "next/server";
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
