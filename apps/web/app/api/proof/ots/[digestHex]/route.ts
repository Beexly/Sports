import { NextRequest, NextResponse } from "next/server";
import { consumeRateLimit, clientIp } from "@/lib/api/rate-limit";
import { buildOtsProofEnvelope, isValidSha256Hex } from "@/lib/proof/ots-proof";

/**
 * GET /api/proof/ots/[digestHex] -- read-only OpenTimestamps commitment endpoint.
 *
 * Returns a raw upgradeable .ots file (`application/vnd.opentimestamps.ots`) by
 * default, or structured JSON inspection metadata when `?format=json` is passed.
 * Status is reported honestly as `calendar-pending` unless a Bitcoin block
 * header attestation is present.
 */

export const dynamic = "force-dynamic";

interface RouteContext {
  params: { digestHex: string };
}

export async function GET(req: NextRequest, context: RouteContext): Promise<NextResponse> {
  const rl = consumeRateLimit("public-proof-ots", clientIp(req), 60, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      { success: false, error: "Too many requests. Please wait and try again.", code: "rate_limited" },
      { status: 429, headers: { "Retry-After": String(rl.retryAfterSec) } },
    );
  }

  const rawDigest = context?.params?.digestHex ?? "";
  if (!isValidSha256Hex(rawDigest)) {
    return NextResponse.json(
      { error: "Provide a 64-character hexadecimal SHA-256 digest in /api/proof/ots/{digestHex}." },
      { status: 400 },
    );
  }

  const env = buildOtsProofEnvelope(rawDigest);
  const format = new URL(req.url).searchParams.get("format")?.trim().toLowerCase();

  if (format === "json") {
    return NextResponse.json(
      {
        digestHex: env.digestHex,
        status: env.status,
        bitcoinAttested: env.bitcoinAttested,
        bitcoinBlocks: env.bitcoinBlocks,
        pendingCalendars: env.pendingCalendars,
        otsBase64: env.otsBase64,
        note: env.note,
      },
      {
        status: 200,
        headers: { "cache-control": "public, max-age=300, s-maxage=300" },
      },
    );
  }

  return new NextResponse(Buffer.from(env.otsBytes), {
    status: 200,
    headers: {
      "content-type": "application/vnd.opentimestamps.ots",
      "content-disposition": `attachment; filename="${env.digestHex.slice(0, 16)}.ots"`,
      "cache-control": "public, max-age=300, s-maxage=300",
    },
  });
}
