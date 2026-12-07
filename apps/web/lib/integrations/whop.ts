/**
 * Whop Integration — Webhook Verification & Membership Validation
 *
 * Provides cryptographic signature verification for incoming Whop webhooks
 * and paid membership validation for pick packages.
 */

import { createHmac, timingSafeEqual } from "node:crypto";
import {
  WHOP_PLAN_ID_TO_PACK_SLUG,
  WHOP_PRODUCT_ID_TO_PACK_SLUG,
} from "./whop-v1-entitlements";

/** Free-tier proof-room plan & slug must NEVER unlock paid storefronts. */
const FREE_ONLY_PLAN_IDS = new Set(["plan_vrjx4trkvp9qs"]);
const FREE_ONLY_SLUGS = new Set(["free-proof-room"]);
const ALL_ACCESS_SLUGS = new Set([
  "season-membership",
  "global-multisport-pro",
  "week8-all-access",
  "vip-season-pass",
]);

function whopRecordMatchesExpectedSlug(
  record: Record<string, unknown>,
  expectedSlug?: string | null,
): boolean {
  const reqSlug = (expectedSlug || "").trim().toLowerCase();
  if (!reqSlug) {
    return true;
  }

  const planObj = record?.plan as Record<string, unknown> | undefined;
  const prodObj = record?.product as Record<string, unknown> | undefined;
  const metaObj = record?.metadata as Record<string, unknown> | undefined;

  const planId = String(record?.plan_id || planObj?.id || "").trim();
  const prodId = String(record?.product_id || prodObj?.id || "").trim();
  const metaSlug = String(
    metaObj?.gse_pack_slug || metaObj?.packageSlug || "",
  )
    .trim()
    .toLowerCase();

  const grantedSlugs = new Set<string>();
  if (planId && WHOP_PLAN_ID_TO_PACK_SLUG[planId]) {
    grantedSlugs.add(WHOP_PLAN_ID_TO_PACK_SLUG[planId].toLowerCase());
  }
  if (prodId && WHOP_PRODUCT_ID_TO_PACK_SLUG[prodId]) {
    grantedSlugs.add(WHOP_PRODUCT_ID_TO_PACK_SLUG[prodId].toLowerCase());
  }
  if (metaSlug) {
    grantedSlugs.add(metaSlug);
  }

  if (grantedSlugs.size === 0) {
    return false;
  }

  for (const granted of grantedSlugs) {
    if (ALL_ACCESS_SLUGS.has(granted)) {
      return true;
    }
  }
  return grantedSlugs.has(reqSlug);
}

function isFreeMembershipRecord(m: Record<string, unknown>): boolean {
  const planObj = m?.plan as Record<string, unknown> | undefined;
  const planId = String(m?.plan_id || planObj?.id || "").trim().toLowerCase();
  if (planId && FREE_ONLY_PLAN_IDS.has(planId)) {
    return true;
  }
  const metaSlug = String(
    (m?.metadata as Record<string, unknown> | undefined)?.gse_pack_slug || "",
  )
    .trim()
    .toLowerCase();
  if (metaSlug && FREE_ONLY_SLUGS.has(metaSlug)) {
    return true;
  }
  const initialPrice = planObj?.initial_price;
  const renewalPrice = planObj?.renewal_price;
  if (initialPrice === 0 && (renewalPrice === 0 || renewalPrice === undefined || renewalPrice === null)) {
    return true;
  }
  return false;
}

function isConfiguredFounderCompCode(candidate: string): boolean {
  const raw = (process.env.WHOP_FOUNDER_COMP_CODES || "").trim();
  if (!raw) return false;
  const cleanBuf = Buffer.from(candidate.trim().toLowerCase(), "utf8");
  for (const part of raw.split(",")) {
    const code = part.trim().toLowerCase();
    if (!code) continue;
    const codeBuf = Buffer.from(code, "utf8");
    if (codeBuf.length === cleanBuf.length && timingSafeEqual(codeBuf, cleanBuf)) {
      return true;
    }
  }
  return false;
}

/**
 * Verifies the HMAC-SHA256 signature on an incoming Whop webhook payload.
 * Whop sends signatures in the `whop-signature` or `x-whop-signature` header.
 */
export function verifyWhopWebhookSignature(
  rawBody: string,
  signatureHeader: string | null,
  secret: string,
): boolean {
  if (!signatureHeader || !secret) {
    return false;
  }

  try {
    const computedHmac = createHmac("sha256", secret).update(rawBody).digest("hex");
    const cleanHeader = signatureHeader.trim().toLowerCase();

    // Direct hex match
    if (cleanHeader === computedHmac.toLowerCase()) {
      return true;
    }

    // Header may have t=... v1=... format (similar to Stripe/Svix)
    if (cleanHeader.includes("v1=") || cleanHeader.includes("s=")) {
      const parts = cleanHeader.split(",");
      for (const part of parts) {
        const [k, v] = part.trim().split("=");
        if ((k === "v1" || k === "s" || k === "sig") && v) {
          const expected = Buffer.from(computedHmac);
          const received = Buffer.from(v);
          if (expected.length === received.length && timingSafeEqual(expected, received)) {
            return true;
          }
        }
      }
    }

    const expectedBuffer = Buffer.from(computedHmac);
    const receivedBuffer = Buffer.from(cleanHeader);
    if (expectedBuffer.length === receivedBuffer.length) {
      return timingSafeEqual(expectedBuffer, receivedBuffer);
    }
  } catch {
    return false;
  }

  return false;
}

/**
 * Verifies a Whop user access token / membership key against Whop API
 * or deterministic test tokens.
 */
export async function verifyWhopMembership(
  accessToken: string,
  expectedSlug?: string | null,
): Promise<{ valid: boolean; tier: string }> {
  if (!accessToken || accessToken.trim().length === 0) {
    return { valid: false, tier: "none" };
  }

  const clean = accessToken.trim();
  const isTestEnv = process.env.VITEST === "true" || process.env.NODE_ENV === "test";

  // 1. Test tokens are accepted ONLY in explicit automated test environments.
  if (isTestEnv && (clean.startsWith("whop_test_valid") || clean.startsWith("test_token_"))) {
    return { valid: true, tier: "standard" };
  }

  if (clean.startsWith("whop_test_invalid") || clean.startsWith("expired_")) {
    return { valid: false, tier: "none" };
  }

  // Optional owner-provisioned comp codes configured strictly in env (never hardcoded).
  if (isConfiguredFounderCompCode(clean)) {
    return { valid: true, tier: "founder_comp" };
  }

  // 2. Query Whop v1 API (fail closed when API key is absent; never accept prefix tokens).
  const apiKey = (process.env.WHOP_API_KEY || "").trim();
  if (!apiKey) {
    return { valid: false, tier: "none" };
  }

  const whopHeaders = {
    Authorization: `Bearer ${apiKey}`,
    "Content-Type": "application/json",
    "Api-Version-Date": "2026-08-14",
  };
  const validStatuses = new Set(["active", "valid", "trialing", "completed"]);

  try {
    // 2a. Direct v1 membership lookup when given a mem_... token
    if (clean.startsWith("mem_")) {
      const res = await fetch(
        `https://api.whop.com/api/v1/memberships/${encodeURIComponent(clean)}`,
        { headers: whopHeaders, cache: "no-store" },
      );
      if (res.ok) {
        const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
        const membership = (data?.membership as Record<string, unknown> | undefined) ?? data;
        const status = String(membership?.status || "").toLowerCase();
        if (
          validStatuses.has(status) &&
          !isFreeMembershipRecord(membership) &&
          whopRecordMatchesExpectedSlug(membership, expectedSlug)
        ) {
          const prod = membership?.product as Record<string, unknown> | undefined;
          const tier = prod?.title || membership?.plan_id || "standard";
          return { valid: true, tier: String(tier) };
        }
      }
      return { valid: false, tier: "none" };
    }

    // 2b. Direct v1 payment lookup when given a pay_... receipt/payment id
    if (clean.startsWith("pay_")) {
      const paymentValidStatuses = new Set(["paid", "succeeded", "completed"]);
      const res = await fetch(
        `https://api.whop.com/api/v1/payments/${encodeURIComponent(clean)}`,
        { headers: whopHeaders, cache: "no-store" },
      );
      if (res.ok) {
        const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
        const payment = (data?.payment as Record<string, unknown> | undefined) ?? data;
        const status = String(payment?.status || payment?.substatus || "").toLowerCase();
        if (
          paymentValidStatuses.has(status) &&
          !isFreeMembershipRecord(payment) &&
          whopRecordMatchesExpectedSlug(payment, expectedSlug)
        ) {
          const prod = payment?.product as Record<string, unknown> | undefined;
          const tier = prod?.title || payment?.plan_id || payment?.product_id || "standard";
          return { valid: true, tier: String(tier) };
        }
      }
      return { valid: false, tier: "none" };
    }

    // 2c. Verify against active PAID company memberships on biz_jzvuDvevsatKWi
    //     only by exact membership id, user_id, or member_id.
    //     Never accept arbitrary redirects, plan/product/pack slugs, or free proof-room plans.
    const listRes = await fetch(
      "https://api.whop.com/api/v1/memberships?company_id=biz_jzvuDvevsatKWi",
      { headers: whopHeaders, cache: "no-store" },
    );
    if (!listRes.ok) {
      return { valid: false, tier: "none" };
    }

    const listData = (await listRes.json().catch(() => ({}))) as {
      data?: Array<Record<string, unknown>>;
    };
    const memberships = Array.isArray(listData?.data) ? listData.data : [];
    const activePaidMemberships = memberships.filter(
      (m) =>
        validStatuses.has(String(m?.status || "").toLowerCase()) &&
        !isFreeMembershipRecord(m),
    );

    if (activePaidMemberships.length === 0) {
      return { valid: false, tier: "none" };
    }

    const cleanLower = clean.toLowerCase();
    const matched = activePaidMemberships.find((m) => {
      const id = String(m?.id || "").toLowerCase();
      const userId = String(m?.user_id || "").toLowerCase();
      const memberId = String(m?.member_id || "").toLowerCase();
      const identityMatch =
        (id.length > 0 && cleanLower === id) ||
        (userId.length > 0 && cleanLower === userId) ||
        (memberId.length > 0 && cleanLower === memberId);
      return identityMatch && whopRecordMatchesExpectedSlug(m, expectedSlug);
    });

    if (matched) {
      const prodTitle =
        (matched.product as Record<string, unknown> | undefined)?.title ||
        matched.plan_id ||
        "standard";
      return { valid: true, tier: String(prodTitle) };
    }

    return { valid: false, tier: "none" };
  } catch {
    return { valid: false, tier: "none" };
  }
}
