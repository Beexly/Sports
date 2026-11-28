import { createHash } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import { auth } from "@/lib/auth";
import { authorizeCronRequest } from "@/lib/cron/authorize";
import { isNeonSleepWindowUtc } from "@/lib/ingest";
import {
  defaultReferralRegistry,
  normalizeReferralEmail,
} from "@/lib/referrals/referral-ladder";

export const dynamic = "force-dynamic";

function sha256Short(value: string): string {
  return createHash("sha256").update(value, "utf8").digest("hex").slice(0, 24);
}

/**
 * Authenticated milestone snapshot for the signed-in member (`await auth()`).
 * Checks the Neon Sleep Window (`02:30-06:30 America/Chicago`) and per-IP rate limit
 * BEFORE calling `auth()` so zero Neon DB queries (`db.user.findUnique`) fire during sleep hours.
 */
export async function GET(req: NextRequest): Promise<NextResponse> {
  if (isNeonSleepWindowUtc()) {
    return NextResponse.json(
      { error: "neon_sleep_window_active" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

  const rl = consumeRateLimit("api:referrals:get", clientIp(req), 60, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      { error: "rate_limited" },
      {
        status: 429,
        headers: { "Retry-After": String(rl.retryAfterSec), "Cache-Control": "no-store" },
      },
    );
  }

  const session = await auth().catch(() => null);
  const email = session?.user?.email?.trim();
  if (!email) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Referrals"',
          "Cache-Control": "no-store",
        },
      },
    );
  }
  const snap = defaultReferralRegistry.snapshotFor(email);
  return NextResponse.json(snap, {
    status: 200,
    headers: { "Cache-Control": "no-store" },
  });
}

/**
 * Record a referral attempt:
 * - Signed-in member (`await auth()`) can register a pending double-opt-in invite
 *   (`emailVerified` forced `false` so clients can NEVER self-attest inbox verification),
 *   recording the caller's `clientIp(req)` digest under `pendingInvites`.
 * - Verified double-opt-in callback (`authorizeCronRequest` with `CRON_SECRET`) may
 *   record `emailVerified: true` once inbox confirmation completes, using canonical
 *   24-char hex `refereeIpHash`, `refereeIp`, or the stored pending-invite IP hash.
 */
export async function POST(req: NextRequest): Promise<NextResponse> {
  if (isNeonSleepWindowUtc()) {
    return NextResponse.json(
      { error: "neon_sleep_window_active" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }

  let operatorCallback = false;
  try {
    operatorCallback = authorizeCronRequest(req, { mode: "bearer_only" }).ok;
  } catch {
    operatorCallback = false;
  }

  if (!operatorCallback) {
    const rl = consumeRateLimit("api:referrals:invite", clientIp(req), 20, 60_000);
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

  const session = operatorCallback ? null : await auth().catch(() => null);
  const sessionEmail = session?.user?.email?.trim() ?? null;

  if (!operatorCallback && !sessionEmail) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Referrals"',
          "Cache-Control": "no-store",
        },
      },
    );
  }

  let body: Record<string, unknown>;
  try {
    body = (await req.json()) as Record<string, unknown>;
  } catch {
    return NextResponse.json(
      { error: "invalid_json" },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }

  const referrerEmail = operatorCallback
    ? String(body["referrerEmail"] ?? "").trim()
    : (sessionEmail ?? "");
  const refereeEmail = String(body["refereeEmail"] ?? "").trim();

  const refereeCheck = normalizeReferralEmail(refereeEmail);
  if (!refereeCheck.ok) {
    return NextResponse.json(
      {
        counted: false,
        reason: refereeCheck.reason ?? "invalid_or_disposable_referee_email",
      },
      { status: 422, headers: { "Cache-Control": "no-store" } },
    );
  }

  const referrerCheck = normalizeReferralEmail(referrerEmail);
  if (!referrerCheck.ok) {
    return NextResponse.json(
      {
        counted: false,
        reason: "invalid_referrer_email",
      },
      { status: 422, headers: { "Cache-Control": "no-store" } },
    );
  }
  const rawProvidedIpHash =
    typeof body["refereeIpHash"] === "string" ? body["refereeIpHash"].trim().toLowerCase() : "";
  if (operatorCallback && rawProvidedIpHash.length > 0 && !/^[0-9a-f]{24}$/.test(rawProvidedIpHash)) {
    return NextResponse.json(
      {
        counted: false,
        reason: "invalid_referee_ip_hash",
      },
      { status: 422, headers: { "Cache-Control": "no-store" } },
    );
  }
  const explicitRefereeIpHash =
    rawProvidedIpHash.length === 24
      ? rawProvidedIpHash
      : typeof body["refereeIp"] === "string" && body["refereeIp"].trim().length > 0
        ? sha256Short(body["refereeIp"].trim())
        : null;

  const resolvedIpHash = operatorCallback
    ? (explicitRefereeIpHash ??
      defaultReferralRegistry.pendingIpHashFor(referrerEmail, refereeEmail))
    : sha256Short(clientIp(req));

  if (!resolvedIpHash) {
    return NextResponse.json(
      {
        counted: false,
        reason: "missing_referee_ip_attribution",
      },
      { status: 422, headers: { "Cache-Control": "no-store" } },
    );
  }

  const evaluation = defaultReferralRegistry.recordAttempt({
    referrerEmail,
    refereeEmail,
    // Security invariant: only a verified server callback (`CRON_SECRET`) can mark `emailVerified: true`.
    emailVerified: operatorCallback && body["emailVerified"] === true,
    ipHash: resolvedIpHash,
    occurredAtMs: Date.now(),
  });

  return NextResponse.json(evaluation, {
    status: 200,
    headers: { "Cache-Control": "no-store" },
  });
}
