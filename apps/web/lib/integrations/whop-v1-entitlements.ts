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
  plan_LPIZ56mbxu2sX: "sunday-full-slate-pack",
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
  prod_kmm8wSrtDyoaZ: "sunday-full-slate-pack",
  prod_KrOhmnzYaBFBX: "sunday-nfl-5pct-slate",
  prod_56tNywfOXu9D0: "redzone-dfs-pro-pack",
  prod_zaZTH81ry62xM: "week8-all-access",
  prod_nZCodleRfIA18: "global-multisport-pro",
};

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
  const metaTier = typeof metadata.tier === "string" ? metadata.tier.trim().toUpperCase() : "";
  if (
    planId === "plan_RfS7KJHdLIbA3" ||
    planId === "plan_lyi84loo2aMJ0" ||
    planId === "plan_eTtNKm8CMa5tp" ||
    gsePackSlug === "week8-all-access" ||
    gsePackSlug === "season-membership" ||
    metaTier === "ELITE" ||
    metaTier === "GSE_ELITE"
  ) {
    return "ELITE";
  }
  if (planId === "plan_38ybjdK4BU88I" || metaTier === "GSE_PRO" || metaTier === "PRO") {
    return "PRO";
  }
  if (gsePackSlug && WHOP_SLUG_ALLOWLIST.has(gsePackSlug)) {
    return "PRO";
  }
  return "FREE";
}

export function mapWhopEventToGseEntitlement(envelope: WhopWebhookEnvelope): GseWhopEntitlementGrant {
  const data = (envelope.data ?? {}) as Record<string, unknown>;
  const planObj = (data.plan ?? {}) as Record<string, unknown>;
  const productObj = (data.product ?? {}) as Record<string, unknown>;
  const metadata = ((data.metadata ??
    productObj.metadata ??
    planObj.metadata) ??
    {}) as Record<string, unknown>;

  const rawPlanId =
    typeof data.plan_id === "string"
      ? data.plan_id
      : typeof planObj.id === "string"
        ? planObj.id
        : null;
  const rawProductId =
    typeof data.product_id === "string"
      ? data.product_id
      : typeof productObj.id === "string"
        ? productObj.id
        : null;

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
        : gsePackSlug === "global-multisport-pro" || gsePackSlug === "season-membership"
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

  const userObj = (data.user ?? data.member ?? {}) as Record<string, unknown>;
  const buyerEmail =
    typeof data.email === "string"
      ? data.email
      : typeof userObj.email === "string"
        ? userObj.email
        : null;
  const whopUserId = typeof userObj.id === "string" ? userObj.id : null;
  const entityId = typeof data.id === "string" ? data.id : null;
  const recoveryUrl = typeof data.recovery_url === "string" ? data.recovery_url : null;

  let action: GseWhopEntitlementGrant["action"] = "IGNORE";
  if (
    envelope.type === "payment.succeeded" ||
    envelope.type === "membership.activated" ||
    envelope.type === "membership.went_valid"
  ) {
    action = "GRANT";
  } else if (
    envelope.type === "refund.created" ||
    envelope.type === "dispute.created" ||
    envelope.type === "membership.went_invalid"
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
