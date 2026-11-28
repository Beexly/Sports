import { createHash, timingSafeEqual } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { authorizeCronRequest } from "@/lib/cron/authorize";
import {
  ALLOWED_INGEST_PACKS,
  isNeonSleepWindowUtc,
  runPack,
  UnknownIngestPackError,
} from "@/lib/ingest";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

function extractBearer(req: NextRequest): string | null {
  const raw = req.headers.get("authorization");
  if (!raw) return null;
  const match = raw.match(/^Bearer\s+(.+)$/i);
  return match?.[1]?.trim() || null;
}

function hasAnyConfiguredIngestSecret(): boolean {
  return Boolean(
    process.env["INGEST_TOKEN"]?.trim() ||
      process.env["CRON_SECRET"]?.trim() ||
      process.env["CRON_SECRET_PREVIOUS"]?.trim(),
  );
}

function matchesIngestToken(presented: string | null): boolean {
  const configured = process.env["INGEST_TOKEN"]?.trim();
  if (!configured || !presented) return false;
  const digestA = createHash("sha256").update(presented, "utf8").digest();
  const digestB = createHash("sha256").update(configured, "utf8").digest();
  return timingSafeEqual(digestA, digestB);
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
  if (!hasAnyConfiguredIngestSecret()) {
    return NextResponse.json(
      { error: "ingest_not_configured" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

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

  if (isNeonSleepWindowUtc() && req.nextUrl.searchParams.get("force") !== "1") {
    return NextResponse.json(
      { error: "neon_sleep_window_active" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

  const pack = req.nextUrl.searchParams.get("pack");
  if (!pack || pack.trim().length === 0) {
    return NextResponse.json(
      { error: "pack required", allowedPacks: ALLOWED_INGEST_PACKS },
      { status: 422, headers: { "Cache-Control": "no-store" } },
    );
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
        { status: 422, headers: { "Cache-Control": "no-store" } },
      );
    }
    return NextResponse.json(
      { error: "ingest pack failed" },
      { status: 500, headers: { "Cache-Control": "no-store" } },
    );
  }
}
