import { NextRequest, NextResponse } from "next/server";
import { loadEvBoard } from "@/app/api/ev/route";
import {
  computeOddsCdcDeltas,
  getOddsCdcStreamBaseline,
  setOddsCdcStreamBaseline,
} from "@/lib/ev/odds-cdc-stream";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";

export const dynamic = "force-dynamic";

export function GET(request?: NextRequest): Promise<Response>;
export function GET(request: NextRequest): Promise<Response>;
export async function GET(request?: NextRequest): Promise<Response> {
  const [board, viewer] = await Promise.all([loadEvBoard(), getViewerEntitlements()]);
  const isPro = Boolean(viewer.canSeePremiumPicks || viewer.canUseFantasyFull);
  const deltaPayload = computeOddsCdcDeltas(
    getOddsCdcStreamBaseline(),
    board.edges,
    board.generated_at,
    40,
  );
  setOddsCdcStreamBaseline(board.edges);

  const responseBody = {
    ok: true,
    unlocked: isPro,
    schema: deltaPayload.schema,
    generatedAtUtc: deltaPayload.generatedAtUtc,
    counts: deltaPayload.counts,
    sportVelocity: deltaPayload.sportVelocity,
    events: isPro ? deltaPayload.events : [],
    hiddenCount: isPro ? 0 : deltaPayload.counts.totalEvents,
  };

  const formatParam = request?.nextUrl?.searchParams?.get("format")?.toLowerCase() ?? "";
  const acceptHeader = request?.headers?.get("accept")?.toLowerCase() ?? "";
  const wantsSse = formatParam === "sse" || acceptHeader.includes("text/event-stream");

  if (wantsSse) {
    const sseBody = `event: odds_cdc\ndata: ${JSON.stringify(responseBody)}\n\n`;
    return new NextResponse(sseBody, {
      status: 200,
      headers: {
        "Content-Type": "text/event-stream; charset=utf-8",
        "Cache-Control": "no-store, max-age=0",
      },
    });
  }

  return NextResponse.json(responseBody, {
    status: 200,
    headers: {
      "Cache-Control": "no-store, max-age=0",
    },
  });
}
