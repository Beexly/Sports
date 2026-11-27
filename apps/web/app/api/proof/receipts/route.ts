import { NextRequest, NextResponse } from "next/server";
import { db } from "@sports/db";
import { verifyReceiptIntegrity } from "@/lib/proof/receipt-proof";
import { SITE_URL } from "@/lib/seo/site-url";
import { consumeRateLimit, clientIp } from "@/lib/api/rate-limit";

/**
 * GET /api/proof/receipts — the enumerable, machine-verifiable record.
 *
 * The completion of the Proof surface: an agent reads /llms.txt, follows the
 * ledger summary at /api/proof/ledger, and lands here to enumerate every
 * SETTLED pick receipt and verify each one independently. Each row carries
 * the leaf preimage recipe (`sha256("leaf:" + pickId + ":" + payload)`), so a
 * skeptic recomputes the hash and compares it to `contentHash` themselves.
 *
 * LEAK-SAFETY (the load-bearing invariant): the query filters to picks that
 * are BOTH settled (`result != PENDING`) AND kicked off (`commenceTime <=
 * now`). Under /api/verify's disclosure policy a receipt's committed fields
 * open at kickoff/settlement, so this settled+kicked-off population is a
 * strict subset of "open" — a pre-kickoff, unsettled committed field can
 * never appear here, and this endpoint therefore cannot be used to free-ride
 * a paid pick before its game. Per-row committed fields are additionally
 * withheld unless the receipt's live tamper check passes.
 *
 * Honest-empty today: no settled receipts exist yet, so this returns an empty
 * list — not an error. A DB outage is a 503 (not a false "no receipts").
 */

export const dynamic = "force-dynamic";

const DEFAULT_LIMIT = 25;
const MAX_LIMIT = 100;

export async function GET(req: NextRequest): Promise<NextResponse> {
  // Public, anonymous, DB-heavy route (findMany with nested includes + per-row
  // verifyReceiptIntegrity calls). IP-keyed rate limit copied from the established
  // pattern in apps/web/app/api/verify/route.ts (consumeRateLimit + clientIp).
  const rl = consumeRateLimit("public-proof-receipts", clientIp(req), 60, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      { success: false, error: "Too many requests. Please wait and try again.", code: "rate_limited" },
      { status: 429, headers: { "Retry-After": String(rl.retryAfterSec) } },
    );
  }

  const url = new URL(req.url);
  const rawLimit = Number(url.searchParams.get("limit"));
  const limit =
    Number.isFinite(rawLimit) && rawLimit > 0
      ? Math.min(Math.floor(rawLimit), MAX_LIMIT)
      : DEFAULT_LIMIT;
  const cursor = url.searchParams.get("cursor")?.trim() || null;
  const now = new Date();

  let rows: Array<{
    id: string;
    pickId: string;
    payload: string;
    contentHash: string;
    line: number;
    entryOdds: number;
    marketFairProb: number;
    confidence: number;
    edgeScore: number;
    modelProb: number | null;
    modelVersion: string;
    asOf: Date;
    slateKey: string | null;
    pick: {
      result: string;
      pickType: string;
      game: {
        homeTeamName: string;
        awayTeamName: string;
        commenceTime: Date;
        sport: { name: string };
      } | null;
    } | null;
  }>;
  try {
    rows = await db.pickProofReceipt.findMany({
      // LEAK GATE — settled AND kicked off (strict subset of "open").
      where: {
        pick: {
          result: { not: "PENDING" },
          isPublished: true,
          isBootstrap: false,
          NOT: { modelVersion: "v5.0.0-seed" },
          game: { commenceTime: { lte: now } },
        },
      },
      include: {
        pick: {
          select: {
            result: true,
            pickType: true,
            game: {
              select: {
                homeTeamName: true,
                awayTeamName: true,
                commenceTime: true,
                sport: { select: { name: true } },
              },
            },
          },
        },
      },
      orderBy: [{ frozenAt: "desc" }, { id: "desc" }],
      take: limit + 1,
      ...(cursor ? { cursor: { id: cursor }, skip: 1 } : {}),
    });
  } catch {
    return NextResponse.json(
      { error: "The proof ledger is temporarily unavailable. This is not a verdict; try again shortly." },
      { status: 503 },
    );
  }

  const hasMore = rows.length > limit;
  const page = hasMore ? rows.slice(0, limit) : rows;

  const receipts = page.map((r) => {
    const v = verifyReceiptIntegrity({
      pickId: r.pickId,
      payload: r.payload,
      contentHash: r.contentHash,
      line: r.line,
      entryOdds: r.entryOdds,
      marketFairProb: r.marketFairProb,
      confidence: r.confidence,
      edgeScore: r.edgeScore,
      modelProb: r.modelProb,
      modelVersion: r.modelVersion,
      asOf: r.asOf,
    });
    const game = r.pick?.game ?? null;
    return {
      pickId: r.pickId,
      contentHash: r.contentHash,
      slateKey: r.slateKey ?? null,
      result: r.pick?.result ?? "UNKNOWN",
      // P3-7 (launch audit 2026-09-08): pickType was present only in the
      // payload string and the /api/verify payload — surface it as an explicit
      // row field so the enumeration API matches /api/verify's shape.
      pickType: r.pick?.pickType ?? null,
      frozenAt: v.frozenAt,
      modelVersion: v.modelVersion,
      verified: v.verified,
      game: game
        ? {
            matchup: `${game.awayTeamName} @ ${game.homeTeamName}`,
            sport: game.sport.name,
            commenceTime: game.commenceTime.toISOString(),
          }
        : null,
      committed: v.committed,
      // The leaf preimage — recompute sha256("leaf:"+pickId+":"+payload).
      payload: r.payload,
    };
  });

  const base = SITE_URL.replace(/\/+$/, "");
  return NextResponse.json(
    {
      doctrine:
        'Settled picks only. Each row opens per the same policy as /api/verify. Recompute sha256("leaf:" + pickId + ":" + payload) and compare to contentHash to verify any row yourself.',
      count: receipts.length,
      nextCursor: hasMore ? (page[page.length - 1]?.id ?? null) : null,
      receipts,
      verify: {
        humanVerifyUrl: `${base}/verify`,
        receiptVerifyUrl: `${base}/api/verify?hash=<64-hex-sha256>`,
        summaryUrl: `${base}/api/proof/ledger`,
      },
    },
    { status: 200, headers: { "cache-control": "public, max-age=120, s-maxage=120" } },
  );
}
