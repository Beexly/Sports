/**
 * Hourly Fail-Safe Whop API -> Neon DB & Purchase Ledger Entitlement Reconciler.
 *
 * Mirrors the fail-safe invariants of Stripe's `reconcile-entitlements.ts`:
 *   1. If WHOP_API_KEY is unset, skips cleanly with errors: 0.
 *   2. Never revokes on HTTP error, timeout, or partial API response (`listReliable: false`).
 *   3. Strictly ignores free Proof Room (`free-proof-room` / `plan_vrJX4trKVp9Qs`).
 *   4. Uses WHOP_PLAN_ID_TO_PACK_SLUG + WHOP_PRODUCT_ID_TO_PACK_SLUG + resolveWhopSubscriptionTier
 *      so PRO ($39) never cross-escalates to ELITE ($79/$149).
 */

import { db } from "@sports/db";
import {
  extractWhopPlanAndProductIds,
  WHOP_PLAN_ID_TO_PACK_SLUG,
  WHOP_PRODUCT_ID_TO_PACK_SLUG,
  resolveWhopSubscriptionTier,
} from "@/lib/integrations/whop-v1-entitlements";
import {
  recordPurchaseLedgerEntry,
  revokePurchaseLedgerAccess,
} from "@/lib/packages/purchase-ledger";

const DEFAULT_WHOP_COMPANY_ID = "biz_jzvuDvevsatKWi";
const GRANTING_STATUSES = new Set(["active", "trialing", "completed"]);
const REVOKING_STATUSES = new Set(["canceled", "cancelled", "expired", "refunded", "past_due_unpaid"]);

export interface WhopReconcileSummary {
  skipped: boolean;
  reason: string | null;
  checked: number;
  granted: number;
  revoked: number;
  ignoredFree: number;
  errors: number;
  listReliable: boolean;
}

export interface ReconcileWhopOptions {
  apiKey?: string;
  companyId?: string;
  fetchFn?: typeof fetch;
}

interface WhopMembershipApiRecord {
  id?: string;
  valid?: boolean;
  status?: string;
  email?: string | null;
  plan_id?: string | null;
  product_id?: string | null;
  plan?: { id?: string; initial_price?: number; renewal_price?: number; metadata?: Record<string, unknown> } | null;
  product?: { id?: string; metadata?: Record<string, unknown> } | null;
  user?: { id?: string; email?: string | null } | null;
  member?: { id?: string; email?: string | null } | null;
  metadata?: Record<string, unknown> | null;
}

function extractMembershipEmail(m: WhopMembershipApiRecord): string | null {
  const candidate = m.email ?? m.user?.email ?? m.member?.email ?? null;
  if (typeof candidate !== "string") return null;
  const clean = candidate.trim().toLowerCase();
  return clean || null;
}

function defaultAmountCents(slug: string, tier: "FREE" | "PRO" | "ELITE"): number {
  if (slug === "season-membership") return 14900;
  if (tier === "ELITE") return 7900;
  if (slug === "primetime-showdown-pack") return 900;
  if (slug === "thanksgiving-5game-pack") return 1400;
  if (slug === "sunday-full-slate-pack") return 2900;
  return 3900;
}

export async function reconcileWhopEntitlements(
  options: ReconcileWhopOptions = {},
): Promise<WhopReconcileSummary> {
  const apiKey = (options.apiKey ?? process.env.WHOP_API_KEY ?? "").trim();
  const companyId = (options.companyId ?? process.env.WHOP_COMPANY_ID ?? DEFAULT_WHOP_COMPANY_ID).trim();
  const fetchFn = options.fetchFn ?? fetch;

  if (!apiKey) {
    return {
      skipped: true,
      reason: "WHOP_API_KEY_UNSET",
      checked: 0,
      granted: 0,
      revoked: 0,
      ignoredFree: 0,
      errors: 0,
      listReliable: true,
    };
  }

  let memberships: WhopMembershipApiRecord[] = [];
  let listReliable = true;
  let errors = 0;

  try {
    const endpoint = `https://api.whop.com/api/v1/memberships?company_id=${encodeURIComponent(companyId)}&per=50`;
    const resp = await fetchFn(endpoint, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        Accept: "application/json",
      },
    });
    if (!resp.ok) {
      return {
        skipped: false,
        reason: `WHOP_API_HTTP_${resp.status}`,
        checked: 0,
        granted: 0,
        revoked: 0,
        ignoredFree: 0,
        errors: 1,
        listReliable: false,
      };
    }
    const payload = (await resp.json()) as { data?: WhopMembershipApiRecord[]; pagination?: { total_pages?: number; current_page?: number } };
    memberships = Array.isArray(payload?.data) ? payload.data : [];
    const totalPages = Number(payload?.pagination?.total_pages ?? 1);
    const currentPage = Number(payload?.pagination?.current_page ?? 1);
    if (Number.isFinite(totalPages) && totalPages > currentPage) {
      // Partial page set: still grant confirmed actives, but do not bulk-revoke on incomplete list
      listReliable = false;
    }
  } catch (err) {
    return {
      skipped: false,
      reason: err instanceof Error ? err.message : "WHOP_API_FETCH_FAILED",
      checked: 0,
      granted: 0,
      revoked: 0,
      ignoredFree: 0,
      errors: 1,
      listReliable: false,
    };
  }

  let checked = 0;
  let granted = 0;
  let revoked = 0;
  let ignoredFree = 0;

  for (const m of memberships) {
    checked += 1;
    const extracted = extractWhopPlanAndProductIds(m as Record<string, unknown>);
    const planId = extracted.planId;
    const productId = extracted.productId;
    const metadata = extracted.metadata;
    const rawSlug =
      (typeof metadata.gse_pack_slug === "string" ? metadata.gse_pack_slug : null) ??
      (planId ? WHOP_PLAN_ID_TO_PACK_SLUG[planId] ?? null : null) ??
      (productId ? WHOP_PRODUCT_ID_TO_PACK_SLUG[productId] ?? null : null);

    const tier = resolveWhopSubscriptionTier(planId, productId, metadata, rawSlug);
    if (tier === "FREE" || rawSlug === "free-proof-room") {
      ignoredFree += 1;
      continue;
    }
    if (!rawSlug) {
      continue;
    }

    const email = extractMembershipEmail(m) ?? (extracted.buyerEmail ? extracted.buyerEmail.toLowerCase() : null);
    const whopUserId = m.user?.id ?? m.member?.id ?? extracted.whopUserId ?? null;
    const membershipId = m.id || `whop_${planId || productId}_${email || whopUserId || checked}`;
    const cleanStatus = String(m.status || "").trim().toLowerCase();
    const isGranting = m.valid === true || GRANTING_STATUSES.has(cleanStatus);
    const isRevoking = m.valid === false || REVOKING_STATUSES.has(cleanStatus);

    try {
      if (isGranting && email) {
        await recordPurchaseLedgerEntry({
          sessionId: membershipId,
          packageSlug: rawSlug,
          customerEmail: email,
          userId: whopUserId,
          amountCents: defaultAmountCents(rawSlug, tier),
          currency: "usd",
          metadata: {
            provider: "whop_reconcile_cron",
            whopPlanId: planId,
            subscriptionTier: tier,
          },
        });
        if (rawSlug === "global-multisport-pro" || rawSlug === "season-membership") {
          const existingUser =
            typeof db?.user?.findFirst === "function"
              ? await db.user.findFirst({ where: { email }, select: { id: true } }).catch(() => null)
              : null;
          if (existingUser?.id && typeof db?.subscription?.upsert === "function") {
            await db.subscription.upsert({
              where: { userId: existingUser.id },
              update: { tier, status: "ACTIVE", pastDueSince: null },
              create: {
                userId: existingUser.id,
                stripeCustomerId: `whop:${whopUserId || existingUser.id}`,
                tier,
                status: "ACTIVE",
              },
            });
          }
        }
        granted += 1;
      } else if (isRevoking && listReliable) {
        await revokePurchaseLedgerAccess({
          email,
          userId: whopUserId,
          sessionId: membershipId,
        });
        if (email && typeof db?.user?.findFirst === "function" && typeof db?.subscription?.updateMany === "function") {
          const existingUser = await db.user
            .findFirst({ where: { email }, select: { id: true } })
            .catch(() => null);
          if (existingUser?.id) {
            await db.subscription.updateMany({
              where: { userId: existingUser.id },
              data: { tier: "FREE", status: "CANCELED" },
            });
          }
        }
        revoked += 1;
      }
    } catch {
      errors += 1;
    }
  }

  return {
    skipped: false,
    reason: null,
    checked,
    granted,
    revoked,
    ignoredFree,
    errors,
    listReliable,
  };
}
