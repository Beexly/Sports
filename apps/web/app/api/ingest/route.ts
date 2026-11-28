import { timingSafeEqual } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { authorizeCronRequest } from "@/lib/cron/authorize";
import { ALLOWED_INGEST_PACKS, runPack, UnknownIngestPackError } from "@/lib/ingest";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

function extractBearer(req: NextRequest): string | null {
  const raw = req.headers.get("authorization");
  if (!raw) return null;
  const match = raw.match(/^Bearer\s+(.+)$/i);
  return match?.[1]?.trim() || null;
}

function matchesIngestToken(presented: string | null): boolean {
  const configured = process.env["INGEST_TOKEN"]?.trim();
  if (!configured || !presented) return false;
  const a = Buffer.from(presented, "utf8");
  const b = Buffer.from(configured, "utf8");
  if (a.length !== b.length) return false;
  return timingSafeEqual(a, b);
}

function isAuthorizedIngestCaller(req: NextRequest): boolean {
  const bearer = extractBearer(req);
  if (matchesIngestToken(bearer)) return true;
  // Also accept CRON_SECRET bearer via the repo's shared timing-safe authorizer.
  try {
    return authorizeCronRequest(req, { mode: "bearer_only" }).ok;
  } catch {
    return false;
  }
}

export async function POST(req: NextRequest): Promise<NextResponse> {
  if (!isAuthorizedIngestCaller(req)) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Ingest"',
          "Cache-Control": "no-store",
        },
      },
    );
  }

  const pack = req.nextUrl.searchParams.get("pack");
  if (!pack || pack.trim().length === 0) {
    return NextResponse.json({ error: "pack required" }, { status: 400 });
  }

  try {
    const result = await runPack(pack);
    return NextResponse.json(result, {
      status: 200,
      headers: { "Cache-Control": "no-store" },
    });
  } catch (err) {
    if (err instanceof UnknownIngestPackError) {
      return NextResponse.json(
        { error: err.message, allowedPacks: ALLOWED_INGEST_PACKS },
        { status: 400 },
      );
    }
    return NextResponse.json({ error: "ingest pack failed" }, { status: 500 });
  }
}
