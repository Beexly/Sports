/**
 * Hardened Whop v1 Standard Webhooks Verifier & GSE Entitlements Mapper.
 *
 * Implements Whop's Standard Webhooks HMAC-SHA256 specification
 * ({webhook-id}.{webhook-timestamp}.{rawBody}) with constant-time comparison,
 * 300-second replay protection, webhook-id idempotency deduplication, and
 * deterministic SHA-256 receipt digests.
 */
import crypto from "node:crypto";

export interface WhopWebhookEnvelope<T = Record<string, unknown>> {
  id: string;
  type: string;
  api_version: string;
  api_version_date?: string | null;
  timestamp: string;
  account_id?: string | null;
  company_id?: string | null;
  data: T;
}

export interface GseWhopEntitlementGrant {
  webhookId: string;
  eventType: string;
  action: "GRANT" | "REVOKE" | "RECOVERY_REQUIRED" | "IGNORE";
  gsePackSlug: string | null;
  entitlementType: "FREE_PREVIEW" | "ONE_TIME_PACK" | "MONTHLY_SUBSCRIPTION" | null;
  subscriptionTier: "FREE" | "PRO" | "ELITE";
  buyerEmail: string | null;
  whopUserId: string | null;
  whopPaymentOrMembershipId: string | null;
  recoveryUrl: string | null;
  receiptSha256: string;
}

const PROCESSED_WEBHOOK_IDS = new Set<string>();
const MAX_IDEMPOTENCY_CACHE = 5000;

export const WHOP_SLUG_ALLOWLIST = new Set<string>([
  "free-proof-room",
  "tnf-all-in-pack",
  "primetime-showdown-pack",
  "thanksgiving-5game-pack",
  "sunday-full-slate-pack",
  "sgp-correlation-basket",
  "sunday-nfl-5pct-slate",
  "redzone-dfs-pro-pack",
  "week8-all-access",
  "global-multisport-pro",
  "season-membership",
]);

export const WHOP_PLAN_ID_TO_PACK_SLUG: Readonly<Record<string, string>> = {
  plan_vrJX4trKVp9Qs: "free-proof-room",
  plan_0hpAyNY6P0kCg: "primetime-showdown-pack",
  plan_YSP45q7ambsFX: "primetime-showdown-pack",
  plan_7PAdKsKwd0I4e: "thanksgiving-5game-pack",
  plan_5xNuUDR90Q8u3: "thanksgiving-5game-pack",
  plan_dtbuLS510yf7z: "sunday-full-slate-pack",
  plan_sJD1XkNEFaPS4: "sunday-full-slate-pack",
  plan_kwZsIGavKmNNQ: "sunday-full-slate-pack",
  plan_uQBNjfb1VOsWu: "season-membership",
  plan_LPIZ56mbxu2sX: "sgp-correlation-basket",
  plan_IyQZXkw65pgAz: "sunday-nfl-5pct-slate",
  plan_bETkfuLzudWoh: "redzone-dfs-pro-pack",
  plan_eTtNKm8CMa5tp: "week8-all-access",
  plan_38ybjdK4BU88I: "global-multisport-pro",
  plan_RfS7KJHdLIbA3: "global-multisport-pro",
  plan_lyi84loo2aMJ0: "global-multisport-pro",
};

export const WHOP_PRODUCT_ID_TO_PACK_SLUG: Readonly<Record<string, string>> = {
  prod_62WWBPsQBESk7: "free-proof-room",
  prod_gaOKwBQQcPLi2: "primetime-showdown-pack",
  prod_Al5hkLeaotlra: "thanksgiving-5game-pack",
  prod_UpMpbWPaiv0eo: "sunday-full-slate-pack",
  prod_AMfKV7HsjETHF: "season-membership",
  prod_kmm8wSrtDyoaZ: "sgp-correlation-basket",
  prod_KrOhmnzYaBFBX: "sunday-nfl-5pct-slate",
  prod_56tNywfOXu9D0: "redzone-dfs-pro-pack",
  prod_zaZTH81ry62xM: "week8-all-access",
  prod_nZCodleRfIA18: "global-multisport-pro",
};

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : {};
}

function firstNonEmptyString(...candidates: unknown[]): string | null {
  for (const c of candidates) {
    if (typeof c === "string" && c.trim().length > 0) {
      return c.trim();
    }
  }
  return null;
}

export function extractWhopPlanAndProductIds(data: Record<string, unknown>): {
  planId: string | null;
  productId: string | null;
  buyerEmail: string | null;
  whopUserId: string | null;
  metadata: Record<string, unknown>;
} {
  const planObj = asRecord(data.plan);
  const productObj = asRecord(data.product);
  const accessPassObj = asRecord(data.access_pass);
  const membershipObj = asRecord(data.membership);
  const membershipPlanObj = asRecord(membershipObj.plan);
  const membershipProductObj = asRecord(membershipObj.product);
  const membershipAccessPassObj = asRecord(membershipObj.access_pass);
  const userObj = asRecord(data.user ?? data.member);
  const membershipUserObj = asRecord(membershipObj.user ?? membershipObj.member);

  const planId = firstNonEmptyString(
    data.plan_id,
    planObj.id,
    membershipObj.plan_id,
    membershipPlanObj.id,
  );
  const productId = firstNonEmptyString(
    data.product_id,
    productObj.id,
    data.access_pass_id,
    accessPassObj.id,
    membershipObj.product_id,
    membershipProductObj.id,
    membershipObj.access_pass_id,
    membershipAccessPassObj.id,
  );
  const buyerEmail = firstNonEmptyString(
    data.email,
    userObj.email,
    membershipObj.email,
    membershipUserObj.email,
  );
  const whopUserId = firstNonEmptyString(
    userObj.id,
    data.user_id,
    membershipUserObj.id,
    membershipObj.user_id,
  );
  const metadata =
    (data.metadata && typeof data.metadata === "object" && !Array.isArray(data.metadata)
      ? (data.metadata as Record<string, unknown>)
      : null) ??
    (productObj.metadata && typeof productObj.metadata === "object" && !Array.isArray(productObj.metadata)
      ? (productObj.metadata as Record<string, unknown>)
      : null) ??
    (planObj.metadata && typeof planObj.metadata === "object" && !Array.isArray(planObj.metadata)
      ? (planObj.metadata as Record<string, unknown>)
      : null) ??
    (membershipObj.metadata && typeof membershipObj.metadata === "object" && !Array.isArray(membershipObj.metadata)
      ? (membershipObj.metadata as Record<string, unknown>)
      : null) ??
    {};

  return { planId, productId, buyerEmail, whopUserId, metadata };
}

export function verifyWhopStandardWebhook(params: {
  rawBody: string;
  headers: Record<string, string | undefined>;
  secret: string;
  nowSec?: number;
  toleranceSec?: number;
}): { duplicate: boolean; envelope: WhopWebhookEnvelope } {
  const { rawBody, headers, secret, toleranceSec = 300 } = params;
  const nowSec = params.nowSec ?? Math.floor(Date.now() / 1000);

  if (!secret || secret.trim().length < 12) {
    throw new Error("WHOP_WEBHOOK_SECRET is unset or too short");
  }

  const lower: Record<string, string> = {};
  for (const [k, v] of Object.entries(headers)) {
    if (typeof v === "string") lower[k.toLowerCase()] = v;
  }

  const webhookId = lower["webhook-id"];
  const webhookTs = lower["webhook-timestamp"];
  const webhookSig = lower["webhook-signature"];

  if (!webhookId || !webhookTs || !webhookSig) {
    throw new Error("Missing Standard Webhooks signature headers");
  }

  const tsNum = Number(webhookTs);
  if (!Number.isFinite(tsNum) || Math.abs(nowSec - tsNum) > toleranceSec) {
    throw new Error("Whop webhook timestamp outside allowed 300s window");
  }

  const signedPayload = `${webhookId}.${webhookTs}.${rawBody}`;
  const keyCandidates: Buffer[] = [Buffer.from(secret, "utf8")];
  if (secret.startsWith("whsec_")) {
    keyCandidates.push(Buffer.from(secret.slice(6), "base64"));
  }

  const v1Parts = webhookSig
    .split(" ")
    .map((p) => p.trim())
    .filter((p) => p.startsWith("v1,"));

  if (v1Parts.length === 0) {
    throw new Error("Missing v1 signature prefix in webhook-signature");
  }

  let verified = false;
  for (const keyBuf of keyCandidates) {
    const expected = Buffer.from(
      crypto.createHmac("sha256", keyBuf).update(signedPayload, "utf8").digest("base64"),
      "utf8",
    );
    for (const part of v1Parts) {
      const actual = Buffer.from(part.slice(3), "utf8");
      if (expected.length === actual.length && crypto.timingSafeEqual(expected, actual)) {
        verified = true;
        break;
      }
    }
    if (verified) break;
  }

  if (!verified) {
    throw new Error("Whop webhook HMAC-SHA256 verification failed");
  }

  const envelope = JSON.parse(rawBody) as WhopWebhookEnvelope;
  if (PROCESSED_WEBHOOK_IDS.has(webhookId)) {
    return { duplicate: true, envelope };
  }
  if (PROCESSED_WEBHOOK_IDS.size >= MAX_IDEMPOTENCY_CACHE) {
    const oldest = PROCESSED_WEBHOOK_IDS.values().next().value;
    if (oldest) PROCESSED_WEBHOOK_IDS.delete(oldest);
  }
  PROCESSED_WEBHOOK_IDS.add(webhookId);

  return { duplicate: false, envelope };
}

export function resolveWhopSubscriptionTier(
  planId: string | null,
  productId: string | null,
  metadata: Record<string, unknown>,
  gsePackSlug: string | null,
): "FREE" | "PRO" | "ELITE" {
  if (
    planId === "plan_vrJX4trKVp9Qs" ||
    productId === "prod_62WWBPsQBESk7" ||
    gsePackSlug === "free-proof-room" ||
    gsePackSlug === "open-field-pass"
  ) {
    return "FREE";
  }
  const hasAllowlistedSlug = Boolean(gsePackSlug && WHOP_SLUG_ALLOWLIST.has(gsePackSlug));
  const metaTier = typeof metadata.tier === "string" ? metadata.tier.trim().toUpperCase() : "";
  if (
    planId === "plan_RfS7KJHdLIbA3" ||
    planId === "plan_lyi84loo2aMJ0" ||
    planId === "plan_uQBNjfb1VOsWu" ||
    planId === "plan_eTtNKm8CMa5tp" ||
    productId === "prod_AMfKV7HsjETHF" ||
    gsePackSlug === "week8-all-access" ||
    gsePackSlug === "season-membership" ||
    (hasAllowlistedSlug && (metaTier === "ELITE" || metaTier === "GSE_ELITE"))
  ) {
    return "ELITE";
  }
  if (
    planId === "plan_38ybjdK4BU88I" ||
    planId === "plan_dtbuLS510yf7z" ||
    planId === "plan_sJD1XkNEFaPS4" ||
    planId === "plan_kwZsIGavKmNNQ" ||
    productId === "prod_UpMpbWPaiv0eo" ||
    (hasAllowlistedSlug && (metaTier === "GSE_PRO" || metaTier === "PRO"))
  ) {
    return "PRO";
  }
  if (hasAllowlistedSlug) {
    return "PRO";
  }
  return "FREE";
}

export function mapWhopEventToGseEntitlement(envelope: WhopWebhookEnvelope): GseWhopEntitlementGrant {
  const data = asRecord(envelope.data);
  const {
    planId: rawPlanId,
    productId: rawProductId,
    buyerEmail,
    whopUserId,
    metadata,
  } = extractWhopPlanAndProductIds(data);

  const rawSlug =
    (typeof metadata.gse_pack_slug === "string" ? metadata.gse_pack_slug : null) ??
    (rawPlanId ? WHOP_PLAN_ID_TO_PACK_SLUG[rawPlanId] ?? null : null) ??
    (rawProductId ? WHOP_PRODUCT_ID_TO_PACK_SLUG[rawProductId] ?? null : null);
  const gsePackSlug = rawSlug && WHOP_SLUG_ALLOWLIST.has(rawSlug) ? rawSlug : null;

  const rawTier = typeof metadata.gse_entitlement_type === "string" ? metadata.gse_entitlement_type : null;
  const entitlementType =
    gsePackSlug === "free-proof-room"
      ? "FREE_PREVIEW"
      : rawTier === "FREE_PREVIEW" || rawTier === "ONE_TIME_PACK" || rawTier === "MONTHLY_SUBSCRIPTION"
        ? rawTier
        : rawPlanId === "plan_uQBNjfb1VOsWu"
          ? "ONE_TIME_PACK"
          : rawPlanId === "plan_kwZsIGavKmNNQ" ||
              gsePackSlug === "global-multisport-pro" ||
              gsePackSlug === "season-membership"
            ? "MONTHLY_SUBSCRIPTION"
            : gsePackSlug
              ? "ONE_TIME_PACK"
              : null;
  const subscriptionTier = resolveWhopSubscriptionTier(
    rawPlanId,
    rawProductId,
    metadata,
    gsePackSlug,
  );

  const membershipObj = asRecord(data.membership);
  const entityId = firstNonEmptyString(data.id, data.membership_id, membershipObj.id);
  const recoveryUrl = typeof data.recovery_url === "string" ? data.recovery_url : null;
  const rawStatus = firstNonEmptyString(data.status, membershipObj.status);
  const normalizedStatus = rawStatus ? rawStatus.toLowerCase() : "";
  const validFlag =
    typeof data.valid === "boolean"
      ? data.valid
      : typeof membershipObj.valid === "boolean"
        ? membershipObj.valid
        : null;

  const isRevokeStatus =
    validFlag === false ||
    normalizedStatus === "canceled" ||
    normalizedStatus === "cancelled" ||
    normalizedStatus === "expired" ||
    normalizedStatus === "refunded" ||
    normalizedStatus === "past_due" ||
    normalizedStatus === "past_due_unpaid" ||
    normalizedStatus === "unpaid" ||
    normalizedStatus === "invalid" ||
    normalizedStatus === "revoked" ||
    normalizedStatus === "terminated" ||
    normalizedStatus === "unresolved";

  const isActiveGrantStatus =
    validFlag !== false &&
    (normalizedStatus === "active" ||
      normalizedStatus === "trialing" ||
      normalizedStatus === "completed" ||
      (normalizedStatus === "" && validFlag === true));

  const canGrantPaidEntitlement = Boolean(
    gsePackSlug && gsePackSlug !== "free-proof-room" && subscriptionTier !== "FREE",
  );

  let action: GseWhopEntitlementGrant["action"] = "IGNORE";
  if (
    envelope.type === "payment.succeeded" ||
    envelope.type === "membership.activated" ||
    envelope.type === "membership.went_valid"
  ) {
    action = canGrantPaidEntitlement ? "GRANT" : "IGNORE";
  } else if (envelope.type === "membership.updated") {
    if (isRevokeStatus) {
      action = "REVOKE";
    } else if (isActiveGrantStatus && canGrantPaidEntitlement) {
      action = "GRANT";
    } else {
      action = "IGNORE";
    }
  } else if (
    envelope.type === "refund.created" ||
    envelope.type === "dispute.created" ||
    envelope.type === "membership.went_invalid" ||
    envelope.type === "membership.deactivated" ||
    envelope.type === "membership.canceled" ||
    envelope.type === "membership.cancelled" ||
    envelope.type === "membership.expired"
  ) {
    action = "REVOKE";
  } else if (envelope.type === "payment.requires_action" || envelope.type === "payment.failed") {
    action = "RECOVERY_REQUIRED";
  }

  const receiptSha256 = crypto
    .createHash("sha256")
    .update(
      JSON.stringify({
        webhookId: envelope.id,
        eventType: envelope.type,
        action,
        gsePackSlug,
        buyerEmail,
        entityId,
      }),
    )
    .digest("hex");

  return {
    webhookId: envelope.id,
    eventType: envelope.type,
    action,
    gsePackSlug,
    entitlementType,
    subscriptionTier,
    buyerEmail,
    whopUserId,
    whopPaymentOrMembershipId: entityId,
    recoveryUrl,
    receiptSha256,
  };
}
