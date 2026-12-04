import { createHash, createHmac, randomBytes, timingSafeEqual } from "node:crypto";

/**
 * Referral Ladder & Rewards domain logic.
 *
 * Pure domain + HMAC verification token primitives:
 *   - 5-tier referral ladder (0, 1, 3, 5, 10 verified friends)
 *   - Anti-fraud email normalization (lowercase, +tag stripping, Gmail dot removal,
 *     disposable-domain blocking, self-referral blocking)
 *   - Double-opt-in token mint + constant-time verify (`timingSafeEqual`)
 *   - Mandatory FTC 16 CFR 255 disclosure string
 */

export const FTC_REFERRAL_DISCLOSURE =
  "Material connection disclosure (FTC 16 CFR Part 255): Members who share a Galaxy Sports Edge referral link receive slate or membership store credits when referred friends complete verified double-opt-in enrollment. Credits have no cash withdrawal value and are subject to program terms.";

export const CREDIT_BACK_POLICY_COPY = {
  headline: "Credit-Back Replacement Slate Pass Policy",
  summary:
    "When a Credit-Back single-slate pack finishes even or down (at or below 0.00u net across its official plays at flat 1u stakes), you receive a free replacement pick pack in that exact same tier valid for the next 7 days (use it or lose it). Single-slate Credit-Back packs do not apply toward the $149 Rest-of-Season pass.",
  disclaimer:
    "This is an objective 7-day replacement store-credit policy for negative-or-flat slate settlements, never a win promise or outcome assurance. Credits are recorded once per (purchaseId, slateKey) upon official settlement.",
} as const;

export interface ReferralLadderTier {
  readonly minVerifiedFriends: number;
  readonly tierKey: string;
  readonly title: string;
  readonly rewardLabel: string;
  readonly rewardCents: number;
  readonly description: string;
}

export const REFERRAL_LADDER_TIERS: readonly ReferralLadderTier[] = [
  {
    minVerifiedFriends: 0,
    tierKey: "base-member",
    title: "Base Member",
    rewardLabel: "Referral Link Active",
    rewardCents: 0,
    description: "Register your email to activate your personal referral link and track verified opt-ins.",
  },
  {
    minVerifiedFriends: 1,
    tierKey: "slate-credit-10",
    title: "Tier 1 (1 Verified Friend)",
    rewardLabel: "$10 Slate Credit",
    rewardCents: 1000,
    description: "Unlock a $10 store credit applicable toward your next single-slate pack.",
  },
  {
    minVerifiedFriends: 3,
    tierKey: "next-single-slate-pack",
    title: "Tier 2 (3 Verified Friends)",
    rewardLabel: "Next Single-Slate Pack Credit",
    rewardCents: 2900,
    description: "Receive store credit covering a standard Sunday single-slate pack ($29 value).",
  },
  {
    minVerifiedFriends: 5,
    tierKey: "credit-back-replacement-pass",
    title: "Tier 3 (5 Verified Friends)",
    rewardLabel: "Credit-Back Replacement Slate Pass",
    rewardCents: 3900,
    description:
      "Unlock a $39 Credit-Back Replacement Slate Pass backed by the <= 0.00u store-credit settlement policy.",
  },
  {
    minVerifiedFriends: 10,
    tierKey: "door1-all-access-upgrade",
    title: "Tier 4 (10 Verified Friends)",
    rewardLabel: "1-Month Door 1 All-Access Upgrade Credit",
    rewardCents: 3900,
    description:
      "Receive a 1-month Door 1 Pro / All-Access membership upgrade credit across multi-sport tools and slates.",
  },
] as const;

export function resolveReferralTier(verifiedCount: number): ReferralLadderTier {
  const safeCount = Number.isFinite(verifiedCount) ? Math.max(0, Math.floor(verifiedCount)) : 0;
  let current = REFERRAL_LADDER_TIERS[0]!;
  for (const tier of REFERRAL_LADDER_TIERS) {
    if (safeCount >= tier.minVerifiedFriends) {
      current = tier;
    }
  }
  return current;
}

export function nextReferralTier(verifiedCount: number): ReferralLadderTier | null {
  const safeCount = Number.isFinite(verifiedCount) ? Math.max(0, Math.floor(verifiedCount)) : 0;
  for (const tier of REFERRAL_LADDER_TIERS) {
    if (tier.minVerifiedFriends > safeCount) {
      return tier;
    }
  }
  return null;
}

// ---------------------------------------------------------------------------
// Anti-fraud email normalization & self-referral guard
// ---------------------------------------------------------------------------

export const DISPOSABLE_EMAIL_DOMAINS: ReadonlySet<string> = new Set([
  "10minutemail.com",
  "10minutemail.net",
  "burnermail.io",
  "dispostable.com",
  "dropmail.me",
  "fakeinbox.com",
  "getnada.com",
  "guerrillamail.com",
  "guerrillamail.info",
  "guerrillamail.net",
  "guerrillamail.org",
  "inboxbear.com",
  "maildrop.cc",
  "mailinator.com",
  "mailnesia.com",
  "mintemail.com",
  "mohmal.com",
  "sharklasers.com",
  "temp-mail.io",
  "temp-mail.org",
  "tempmail.com",
  "tempmail.net",
  "throwawaymail.com",
  "trashmail.com",
  "trashmail.net",
  "yopmail.com",
  "yopmail.fr",
]);

const EMAIL_SHAPE_RE = /^[a-z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+$/i;

export type EmailFraudCheckResult =
  | {
      readonly ok: true;
      readonly rawEmail: string;
      readonly canonicalEmail: string;
      readonly domain: string;
    }
  | {
      readonly ok: false;
      readonly reason: "invalid_format" | "disposable_domain";
    };

/**
 * Normalize an email for referral anti-fraud deduplication:
 *  - Lowercase and trim whitespace
 *  - Validate standard RFC-like address shape
 *  - Reject known disposable/burner email domains
 *  - Strip `+tag` subaddressing from local part
 *  - Normalize `googlemail.com` -> `gmail.com` and strip dots in Gmail local part
 */
export function normalizeEmailForFraudCheck(email: string): EmailFraudCheckResult {
  if (typeof email !== "string") {
    return { ok: false, reason: "invalid_format" };
  }
  const trimmed = email.trim().toLowerCase();
  if (trimmed.length === 0 || trimmed.length > 254 || !EMAIL_SHAPE_RE.test(trimmed)) {
    return { ok: false, reason: "invalid_format" };
  }

  const atIdx = trimmed.lastIndexOf("@");
  if (atIdx <= 0 || atIdx >= trimmed.length - 1) {
    return { ok: false, reason: "invalid_format" };
  }

  const rawLocal = trimmed.slice(0, atIdx);
  let domain = trimmed.slice(atIdx + 1);

  if (DISPOSABLE_EMAIL_DOMAINS.has(domain)) {
    return { ok: false, reason: "disposable_domain" };
  }

  if (domain === "googlemail.com") {
    domain = "gmail.com";
  }

  const plusIdx = rawLocal.indexOf("+");
  let canonicalLocal = plusIdx >= 0 ? rawLocal.slice(0, plusIdx) : rawLocal;
  if (domain === "gmail.com") {
    canonicalLocal = canonicalLocal.replace(/\./g, "");
  }

  if (!canonicalLocal) {
    return { ok: false, reason: "invalid_format" };
  }

  return {
    ok: true,
    rawEmail: trimmed,
    canonicalEmail: `${canonicalLocal}@${domain}`,
    domain,
  };
}

export function isSelfReferral(referrerEmail: string, refereeEmail: string): boolean {
  const refA = normalizeEmailForFraudCheck(referrerEmail);
  const refB = normalizeEmailForFraudCheck(refereeEmail);
  if (!refA.ok || !refB.ok) return true;
  return refA.canonicalEmail === refB.canonicalEmail;
}

export function redactEmail(email: string): string {
  const trimmed = email.trim();
  const atIdx = trimmed.indexOf("@");
  if (atIdx <= 0) return "***";
  const local = trimmed.slice(0, atIdx);
  const domain = trimmed.slice(atIdx + 1);
  const first = local.slice(0, 1);
  return `${first}***@${domain}`;
}

// ---------------------------------------------------------------------------
// Signing secret + HMAC double-opt-in verification token
// ---------------------------------------------------------------------------

const DEV_ONLY_REWARDS_FALLBACK_SECRET = "gse-dev-rewards-signing-key-nonprod-only";
export const DEFAULT_VERIFICATION_TTL_MS = 48 * 60 * 60 * 1000;

export class RewardsSecretUnconfiguredError extends Error {
  constructor() {
    super("GSE_REWARDS_SECRET or CRON_SECRET is required in production.");
    this.name = "RewardsSecretUnconfiguredError";
  }
}

export function resolveRewardsSigningSecret(
  env: Record<string, string | undefined> = process.env,
): string {
  const rewardsSecret = env["GSE_REWARDS_SECRET"]?.trim();
  if (rewardsSecret) return rewardsSecret;
  const cronSecret = env["CRON_SECRET"]?.trim();
  if (cronSecret) return cronSecret;

  if (env["VERCEL_ENV"] === "production") {
    throw new RewardsSecretUnconfiguredError();
  }
  return DEV_ONLY_REWARDS_FALLBACK_SECRET;
}

export function deriveReferralCode(
  canonicalEmail: string,
  env: Record<string, string | undefined> = process.env,
): string {
  const secret = resolveRewardsSigningSecret(env);
  const digest = createHmac("sha256", secret)
    .update(`referral-code:${canonicalEmail}`)
    .digest("hex")
    .slice(0, 10)
    .toUpperCase();
  return `GSE-${digest}`;
}

export interface VerificationTokenPayload {
  readonly code: string;
  readonly email: string;
  readonly exp: number;
  readonly nonce: string;
}

export function mintVerificationToken(params: {
  readonly referrerCode: string;
  readonly refereeEmail: string;
  readonly ttlMs?: number;
  readonly nowMs?: number;
  readonly env?: Record<string, string | undefined>;
}): string {
  const norm = normalizeEmailForFraudCheck(params.refereeEmail);
  if (!norm.ok) {
    throw new Error(`Cannot mint token for invalid referee email (${norm.reason}).`);
  }
  const secret = resolveRewardsSigningSecret(params.env);
  const nowMs = params.nowMs ?? Date.now();
  const ttlMs = params.ttlMs ?? DEFAULT_VERIFICATION_TTL_MS;
  const payload: VerificationTokenPayload = {
    code: params.referrerCode.trim().toUpperCase(),
    email: norm.canonicalEmail,
    exp: nowMs + ttlMs,
    nonce: randomBytes(8).toString("hex"),
  };
  const payloadB64 = Buffer.from(JSON.stringify(payload), "utf8").toString("base64url");
  const sigB64 = createHmac("sha256", secret).update(payloadB64).digest("base64url");
  return `${payloadB64}.${sigB64}`;
}

export type VerifyTokenResult =
  | {
      readonly valid: true;
      readonly referrerCode: string;
      readonly canonicalEmail: string;
      readonly exp: number;
    }
  | {
      readonly valid: false;
      readonly reason: "malformed" | "invalid_signature" | "expired" | "invalid_email";
    };

export function verifyVerificationToken(
  token: string,
  options: {
    readonly nowMs?: number;
    readonly env?: Record<string, string | undefined>;
  } = {},
): VerifyTokenResult {
  if (typeof token !== "string") {
    return { valid: false, reason: "malformed" };
  }
  const parts = token.trim().split(".");
  if (parts.length !== 2 || !parts[0] || !parts[1]) {
    return { valid: false, reason: "malformed" };
  }
  const [payloadB64, providedSigB64] = parts;
  const secret = resolveRewardsSigningSecret(options.env);

  const expectedSig = createHmac("sha256", secret).update(payloadB64).digest();
  let providedSig: Buffer;
  try {
    providedSig = Buffer.from(providedSigB64, "base64url");
  } catch {
    return { valid: false, reason: "malformed" };
  }

  if (
    expectedSig.length !== providedSig.length ||
    !timingSafeEqual(expectedSig, providedSig)
  ) {
    return { valid: false, reason: "invalid_signature" };
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(Buffer.from(payloadB64, "base64url").toString("utf8"));
  } catch {
    return { valid: false, reason: "malformed" };
  }

  if (typeof parsed !== "object" || parsed === null) {
    return { valid: false, reason: "malformed" };
  }
  const rec = parsed as Record<string, unknown>;
  const code = typeof rec["code"] === "string" ? rec["code"].trim().toUpperCase() : "";
  const email = typeof rec["email"] === "string" ? rec["email"].trim().toLowerCase() : "";
  const exp = typeof rec["exp"] === "number" ? rec["exp"] : NaN;

  if (!code || !email || !Number.isFinite(exp)) {
    return { valid: false, reason: "malformed" };
  }
  const nowMs = options.nowMs ?? Date.now();
  if (exp <= nowMs) {
    return { valid: false, reason: "expired" };
  }

  const norm = normalizeEmailForFraudCheck(email);
  if (!norm.ok) {
    return { valid: false, reason: "invalid_email" };
  }

  return {
    valid: true,
    referrerCode: code,
    canonicalEmail: norm.canonicalEmail,
    exp,
  };
}

export function hashVerificationToken(token: string): string {
  return createHash("sha256").update(token.trim()).digest("hex");
}

export interface ReferralVerificationDispatchPayload {
  readonly referrerCode: string;
  readonly refereeRawEmail: string;
  readonly refereeCanonicalEmail: string;
  readonly token: string;
  readonly verifyPath: string;
}

export type ReferralVerificationDispatcher = (
  payload: ReferralVerificationDispatchPayload,
) => Promise<void> | void;

let activeVerificationDispatcher: ReferralVerificationDispatcher | null = null;

/**
 * Registers an in-process verification dispatcher hook (used by email relays
 * or integration tests to observe double-opt-in verification delivery without
 * exposing tokens in public HTTP responses).
 */
export function setReferralVerificationDispatcher(
  dispatcher: ReferralVerificationDispatcher | null,
): void {
  activeVerificationDispatcher = dispatcher;
}

export async function dispatchReferralVerification(
  payload: ReferralVerificationDispatchPayload,
): Promise<boolean> {
  let delivered = false;
  if (activeVerificationDispatcher) {
    try {
      await activeVerificationDispatcher(payload);
      delivered = true;
    } catch {
      // Never leak delivery errors onto public anti-enumeration invite responses.
    }
  }

  const webhookUrl = process.env["GSE_REFERRAL_VERIFICATION_WEBHOOK_URL"]?.trim();
  if (webhookUrl) {
    try {
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 4000);
      try {
        const res = await fetch(webhookUrl, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload),
          signal: controller.signal,
        });
        if (res.ok) delivered = true;
      } finally {
        clearTimeout(timer);
      }
    } catch {
      // Webhook failure stays silent to callers to prevent invite oracle side-channels.
    }
  }

  return delivered;
}
