import { createHash, timingSafeEqual } from "node:crypto";
import { NextResponse } from "next/server";
import { z } from "zod";
import { consumePublicFormRateLimit } from "@/lib/api/public-form-rate-limit";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import {
  DEFAULT_VERIFICATION_TTL_MS,
  deriveReferralCode,
  dispatchReferralVerification,
  FTC_REFERRAL_DISCLOSURE,
  hashVerificationToken,
  isSelfReferral,
  mintVerificationToken,
  normalizeEmailForFraudCheck,
  RewardsSecretUnconfiguredError,
  verifyVerificationToken,
} from "@/lib/rewards/referral-ladder";
import { selectRewardsStore } from "@/lib/rewards/rewards-store";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const CODE_REGEX = /^[A-Za-z0-9_-]{4,32}$/;

function timingSafeMatches(presented: string, expected: string): boolean {
  const a = createHash("sha256").update(presented, "utf8").digest();
  const b = createHash("sha256").update(expected, "utf8").digest();
  return timingSafeEqual(a, b);
}

function verifyApiKey(req: Request): boolean {
  const headerKey = req.headers.get("x-api-key")?.trim() ?? null;
  const authHeader = req.headers.get("authorization");
  const bearerKey = authHeader?.match(/^Bearer\s+(.+)$/i)?.[1]?.trim() ?? null;
  const presented = headerKey || bearerKey;
  const configuredApiKey = process.env["GSE_REWARDS_API_KEY"]?.trim();
  const requireKey =
    process.env["GSE_REWARDS_REQUIRE_API_KEY"] === "true" || Boolean(configuredApiKey);
  const secrets = [
    configuredApiKey,
    process.env["GSE_REWARDS_ADMIN_SECRET"]?.trim(),
    process.env["CRON_SECRET"]?.trim(),
  ].filter((s): s is string => Boolean(s));

  if (!presented) {
    return !requireKey;
  }
  if (secrets.length === 0) {
    return false;
  }
  return secrets.some((s) => timingSafeMatches(presented, s));
}

const registerSchema = z.object({
  action: z.literal("register"),
  email: z.string().trim().min(1, "Email is required").max(254),
});

const inviteSchema = z.object({
  action: z.literal("invite"),
  referrerCode: z.string().trim().regex(CODE_REGEX, "Valid referral code is required"),
  refereeEmail: z.string().trim().min(1, "Friend email is required").max(254),
});

const verifySchema = z.object({
  action: z.literal("verify"),
  token: z.string().trim().min(10, "Verification token is required").max(2048),
});

const UNIFORM_INVITE_RESPONSE = {
  ok: true,
  status: "pending_verification",
  message: "Verification request recorded if eligible.",
  disclosure: FTC_REFERRAL_DISCLOSURE,
} as const;

function noStoreJson(body: unknown, status: number): NextResponse {
  return NextResponse.json(body, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}

export async function POST(request: Request): Promise<NextResponse> {
  if (!verifyApiKey(request)) {
    return noStoreJson({ ok: false, error: "Unauthorized API key" }, 401);
  }
  const rl = await consumePublicFormRateLimit(
    "rewards_referral",
    clientIp(request),
    30,
    60_000,
  );
  if (!rl.ok) {
    return NextResponse.json(
      { ok: false, error: "Too many requests" },
      {
        status: rl.status,
        headers: {
          "retry-after": String(rl.retryAfterSec),
          "Cache-Control": "no-store",
        },
      },
    );
  }

  let rawBody: unknown;
  try {
    rawBody = await request.json();
  } catch {
    return noStoreJson({ ok: false, error: "Invalid JSON body" }, 400);
  }

  if (typeof rawBody !== "object" || rawBody === null) {
    return noStoreJson({ ok: false, error: "Request body must be a JSON object" }, 400);
  }

  const action = (rawBody as { action?: unknown }).action;
  if (action !== "register" && action !== "invite" && action !== "verify") {
    return noStoreJson(
      { ok: false, error: "action must be one of: register, invite, verify" },
      400,
    );
  }

  const store = selectRewardsStore();
  if (store.backend === "unavailable") {
    return noStoreJson(
      { ok: false, error: "Rewards storage is unavailable on this host." },
      503,
    );
  }

  try {
    if (action === "register") {
      const parsed = registerSchema.safeParse(rawBody);
      if (!parsed.success) {
        return noStoreJson({ ok: false, error: "Valid email is required." }, 400);
      }
      const norm = normalizeEmailForFraudCheck(parsed.data.email);
      if (!norm.ok) {
        return noStoreJson(
          {
            ok: false,
            error:
              norm.reason === "disposable_domain"
                ? "Disposable email domains are not eligible for referral rewards."
                : "Enter a valid email address.",
          },
          400,
        );
      }

      const code = deriveReferralCode(norm.canonicalEmail);
      const { link } = await store.registerReferrer({
        rawEmail: norm.rawEmail,
        canonicalEmail: norm.canonicalEmail,
        code,
      });

      // Anti-enumeration: identical response shape for new and existing referrers.
      return noStoreJson(
        {
          ok: true,
          status: "active",
          code: link.code,
          referralPath: `/rewards?ref=${link.code}`,
          disclosure: FTC_REFERRAL_DISCLOSURE,
        },
        200,
      );
    }

    if (action === "invite") {
      const normalizedBody = {
        ...rawBody,
        referrerCode:
          (rawBody as { referrerCode?: unknown; code?: unknown }).referrerCode ??
          (rawBody as { code?: unknown }).code,
        refereeEmail:
          (rawBody as { refereeEmail?: unknown; email?: unknown }).refereeEmail ??
          (rawBody as { email?: unknown }).email,
      };
      const parsed = inviteSchema.safeParse(normalizedBody);
      if (!parsed.success) {
        return noStoreJson(
          { ok: false, error: "Valid referrerCode and refereeEmail are required." },
          400,
        );
      }

      const norm = normalizeEmailForFraudCheck(parsed.data.refereeEmail);
      if (!norm.ok) {
        return noStoreJson(
          {
            ok: false,
            error:
              norm.reason === "disposable_domain"
                ? "Disposable email domains are not eligible for referral rewards."
                : "Enter a valid friend email address.",
          },
          400,
        );
      }

      const referrer = await store.getReferrerByCode(parsed.data.referrerCode);
      if (!referrer || isSelfReferral(referrer.canonicalEmail, norm.canonicalEmail)) {
        // Anti-enumeration: identical uniform response for unknown codes and
        // self-referrals, without persisting or dispatching any verification token.
        return noStoreJson(UNIFORM_INVITE_RESPONSE, 200);
      }

      const token = mintVerificationToken({
        referrerCode: referrer.code,
        refereeEmail: norm.canonicalEmail,
      });
      const tokenHash = hashVerificationToken(token);
      const tokenExpiresAt = new Date(Date.now() + DEFAULT_VERIFICATION_TTL_MS).toISOString();

      const inviteResult = await store.recordInvite({
        referrerCode: referrer.code,
        refereeRawEmail: norm.rawEmail,
        refereeCanonicalEmail: norm.canonicalEmail,
        verificationTokenHash: tokenHash,
        verificationTokenExpiresAt: tokenExpiresAt,
      });

      if (!inviteResult.duplicate) {
        await dispatchReferralVerification({
          referrerCode: referrer.code,
          refereeRawEmail: norm.rawEmail,
          refereeCanonicalEmail: norm.canonicalEmail,
          token,
          verifyPath: `/rewards?verifyToken=${encodeURIComponent(token)}`,
        });
      }

      // Anti-enumeration: identical response for new invites, duplicate invites,
      // and emails already verified under another referrer.
      return noStoreJson(UNIFORM_INVITE_RESPONSE, 200);
    }

    // action === "verify"
    const parsed = verifySchema.safeParse(rawBody);
    if (!parsed.success) {
      return noStoreJson({ ok: false, error: "Valid verification token is required." }, 400);
    }

    const verifiedToken = verifyVerificationToken(parsed.data.token);
    if (!verifiedToken.valid) {
      return noStoreJson(
        { ok: false, error: "Invalid or expired verification token." },
        400,
      );
    }

    const referrer = await store.getReferrerByCode(verifiedToken.referrerCode);
    if (!referrer) {
      return noStoreJson({ ok: false, error: "Referral code not found." }, 404);
    }

    if (isSelfReferral(referrer.canonicalEmail, verifiedToken.canonicalEmail)) {
      return noStoreJson(
        { ok: false, error: "Self-referrals are not eligible." },
        400,
      );
    }

    await store.verifyReferral({
      referrerCode: referrer.code,
      refereeCanonicalEmail: verifiedToken.canonicalEmail,
    });

    const summary = await store.getLadderSummary(referrer.code);
    return noStoreJson(
      {
        ok: true,
        status: "verified",
        referrerCode: referrer.code,
        verifiedCount: summary?.verifiedCount ?? 0,
        tierKey: summary?.currentTier.tierKey ?? "base-member",
        disclosure: FTC_REFERRAL_DISCLOSURE,
      },
      200,
    );
  } catch (err) {
    if (err instanceof RewardsSecretUnconfiguredError) {
      return noStoreJson(
        { ok: false, error: "Rewards signing secret is not configured." },
        503,
      );
    }
    const msg = err instanceof Error ? err.message : "";
    if (/unavailable/i.test(msg)) {
      return noStoreJson(
        { ok: false, error: "Rewards storage is unavailable on this host." },
        503,
      );
    }
    return noStoreJson({ ok: false, error: "Could not process referral request." }, 500);
  }
}

export async function GET(request: Request): Promise<NextResponse> {
  if (!verifyApiKey(request)) {
    return noStoreJson({ ok: false, error: "Unauthorized API key" }, 401);
  }
  const rl = consumeRateLimit("rewards_referral_get", clientIp(request), 60, 60_000);
  if (!rl.ok) {
    return NextResponse.json(
      { ok: false, error: "Too many requests" },
      {
        status: 429,
        headers: {
          "retry-after": String(rl.retryAfterSec),
          "Cache-Control": "no-store",
        },
      },
    );
  }
  const { searchParams } = new URL(request.url);
  const code = searchParams.get("code")?.trim() ?? "";
  if (!CODE_REGEX.test(code)) {
    return noStoreJson({ ok: false, error: "Valid referral code is required." }, 400);
  }

  const store = selectRewardsStore();
  if (store.backend === "unavailable") {
    return noStoreJson(
      { ok: false, error: "Rewards storage is unavailable on this host." },
      503,
    );
  }

  try {
    const summary = await store.getLadderSummary(code);
    if (!summary) {
      return noStoreJson({ ok: false, error: "Referral code not found." }, 404);
    }
    return noStoreJson(
      {
        ok: true,
        ...summary,
        disclosure: FTC_REFERRAL_DISCLOSURE,
      },
      200,
    );
  } catch {
    return noStoreJson({ ok: false, error: "Could not load referral ladder." }, 500);
  }
}
