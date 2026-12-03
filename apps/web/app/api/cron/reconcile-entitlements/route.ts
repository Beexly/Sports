/**
 * Vercel cron — reconcile Stripe → DB subscription entitlements.
 *
 * The Stripe webhook is the primary writer of entitlement; this is the
 * self-healing BACKSTOP. A missed / failed webhook delivery (we saw real
 * `customer.subscription.created` 500s in production) leaves a paying customer
 * with no access and no automatic recovery. This route periodically pulls
 * authoritative Stripe state and repairs the DB — granting missed upgrades and,
 * only on POSITIVE confirmation, downgrading stale paid rows. See
 * `lib/billing/reconcile-entitlements.ts` for the fail-safe guarantees.
 *
 * Schedule is declared in `vercel.json` (root and apps/web mirror): "45 * * * *",
 * HOURLY since 2026-09-05. It ran once a day on the premise that every cron was
 * daily (Vercel Hobby's minimum); the project has run fifteen-minute crons on Pro
 * for months, and a paying member whose webhook delivery failed and who never
 * loaded the success redirect stayed charged-without-access for up to 24h.
 * Immediacy is still covered by the on-demand post-checkout reconcile
 * (`reconcileUserEntitlement`); this scheduled pass is the self-healing safety
 * net, idempotent and fail-safe by design.
 *
 * Authentication: Vercel invokes the route with
 *   Authorization: Bearer <CRON_SECRET>
 * via the shared `cronAuthError` helper — a public call without the right token
 * returns 401 (or 500 if CRON_SECRET is unset), exactly like every other cron.
 */

import { NextResponse } from "next/server";
import { DurableWriteStoreUnavailableError } from "@sports/db";
import { cronAuthError } from "@/lib/cron/authorize";
import {
  extractForceParam,
  isNeonSleepWindow,
  neonSleepSkipResponse,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { reconcileEntitlements } from "@/lib/billing/reconcile-entitlements";
import { reconcileWhopEntitlements } from "@/lib/billing/reconcile-whop-entitlements";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const fetchCache = "force-no-store";
export const maxDuration = 300; // Vercel hobby/pro cron caps at 5 min

export async function GET(request: Request): Promise<NextResponse> {
  const denied = cronAuthError(request);
  if (denied) return denied;

  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), extractForceParam(request))) {
    return neonSleepSkipResponse("reconcile-entitlements");
  }

  try {
    const summary = await reconcileEntitlements();
    let whopSummary: Awaited<ReturnType<typeof reconcileWhopEntitlements>> | null = null;
    try {
      whopSummary = await reconcileWhopEntitlements();
    } catch (whopErr) {
      whopSummary = {
        skipped: false,
        reason: whopErr instanceof Error ? whopErr.message : "WHOP_RECONCILE_ERROR",
        checked: 0,
        granted: 0,
        revoked: 0,
        ignoredFree: 0,
        errors: 1,
        listReliable: false,
      };
    }

    return NextResponse.json({
      // `ok` reflects a clean pass: any Stripe/Whop/DB error means some checks were
      // skipped fail-safe (nothing wrongly revoked) and the operator should look.
      ok: summary.errors === 0 && (whopSummary?.errors ?? 0) === 0,
      // Rows that still need a human (an un-cancelled member whose paid tier
      // cannot be restored until the operator maps the price id). Not an
      // error, so `ok` stays truthful about the pass; surfaced on its own so
      // monitoring never reads "success" over an unrestored membership
      // (Devin Review, #736).
      attention: summary.repairNeedsOperator > 0,
      checked: summary.checked,
      granted: summary.granted,
      downgraded: summary.downgraded,
      repaired: summary.repaired,
      repairNeedsOperator: summary.repairNeedsOperator,
      errors: summary.errors,
      listReliable: summary.listReliable,
      whop: whopSummary,
    });
  } catch (err) {
    if (err instanceof DurableWriteStoreUnavailableError) {
      // GSE-SEC-033: the durable store can't persist — fail closed at the cron
      // boundary with a typed 503 so the operator sees it on the next review,
      // rather than a misleading "ok:true" from writes that silently no-oped.
      return NextResponse.json(
        { ok: false, error: "durable write store unavailable" },
        { status: 503 },
      );
    }
    throw err;
  }
}
