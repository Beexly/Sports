import { NextRequest, NextResponse } from "next/server";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import { extractB2bApiKey } from "@/lib/b2b/api-key-auth";
import { verifyApiKey } from "@/lib/proof/epochs-auth";
import { loadThreeLedgerEpochs } from "@/lib/proof/three-ledger-epochs";
import { SITE_URL } from "@/lib/seo/site-url";

export const dynamic = "force-dynamic";

export async function GET(req: NextRequest): Promise<NextResponse> {
  const authDecision = verifyApiKey(req);
  if (!authDecision.authorized) {
    return NextResponse.json(
      {
        success: false,
        error: "Valid API key required in x-api-key or Authorization Bearer header.",
        code: authDecision.reason ?? "unauthorized",
      },
      { status: 401 },
    );
  }

  const subject = authDecision.authenticated
    ? `key:${extractB2bApiKey(req) ?? "verified"}`
    : `ip:${clientIp(req)}`;
  const maxPerMinute = authDecision.authenticated ? 120 : 30;
  const rl = consumeRateLimit("public-proof-epochs", subject, maxPerMinute, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      {
        success: false,
        error: "Rate limit exceeded for proof epochs endpoint. Retry after cooldown.",
        code: "rate_limited",
      },
      { status: 429, headers: { "Retry-After": String(rl.retryAfterSec) } },
    );
  }

  try {
    const payload = loadThreeLedgerEpochs();
    const base = SITE_URL.replace(/\/+$/, "");
    const cacheControl = authDecision.authenticated
      ? "private, no-store"
      : "public, max-age=60, s-maxage=60, stale-while-revalidate=300";
    return NextResponse.json(
      {
        ...payload,
        authenticatedPartner: authDecision.authenticated,
        verify: {
          recordPageUrl: `${base}/record`,
          receiptsUrl: `${base}/api/proof/receipts`,
          ledgerSummaryUrl: `${base}/api/proof/ledger`,
        },
      },
      {
        status: 200,
        headers: {
          "cache-control": cacheControl,
          vary: "Authorization, x-api-key",
        },
      },
    );
  } catch {
    return NextResponse.json(
      {
        success: false,
        error: "Three-ledger epoch audit is temporarily unavailable. Try again shortly.",
        code: "epoch_audit_unavailable",
      },
      { status: 503 },
    );
  }
}
