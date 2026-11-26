#!/usr/bin/env node
/**
 * sync-whop-storefront-catalog.mjs
 *
 * Keeps `infra/whop-storefront/storefront-products.json` strictly synchronized
 * with `apps/web/lib/integrations/whop-live-catalog.json` (the single source of
 * truth for current-week titles, Whop plan IDs, checkout URLs, and promo codes),
 * probes `https://galaxy-sports-edge.whop.site` & `https://www.galaxysportsedge.com/products.json`,
 * and optionally queries Whop v5 products API when `WHOP_API_KEY` is present.
 */
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const REPO_ROOT = resolve(import.meta.dirname || process.cwd(), "../..");
const LIVE_CATALOG_JSON = resolve(REPO_ROOT, "apps/web/lib/integrations/whop-live-catalog.json");
const STOREFRONT_JSON = resolve(REPO_ROOT, "infra/whop-storefront/storefront-products.json");
const WHOP_SITE_URL = "https://galaxy-sports-edge.whop.site";
const CANONICAL_PRODUCTS_FEED = "https://www.galaxysportsedge.com/products.json";

const KEY_TO_ENV = {
  free_proof_room: "WHOP_CHECKOUT_FREE_PROOF_ROOM",
  week12_wed_primetime_standard: "WHOP_CHECKOUT_PRIMETIME_STANDARD",
  week12_wed_primetime_credit_back: "WHOP_CHECKOUT_PRIMETIME_CREDIT_BACK",
  week12_thanksgiving_standard: "WHOP_CHECKOUT_THANKSGIVING_STANDARD",
  week12_thanksgiving_credit_back: "WHOP_CHECKOUT_THANKSGIVING_CREDIT_BACK",
  props_td_sgp_pack: "WHOP_CHECKOUT_SUNDAY_STANDARD",
  main_slate_signals: "WHOP_CHECKOUT_MAIN_SLATE_SIGNALS",
  redzone_dfs_pro: "WHOP_CHECKOUT_REDZONE_DFS_PRO",
  weekly_all_access: "WHOP_CHECKOUT_WEEKLY_ALL_ACCESS",
  pro_founding_monthly: "WHOP_CHECKOUT_MEMBERSHIP_FOUNDING",
  elite_standard_monthly: "WHOP_CHECKOUT_MEMBERSHIP_STANDARD",
  global_multisport_vip: "WHOP_CHECKOUT_MEMBERSHIP_REST_OF_SEASON",
};

const KEY_TO_DOOR = {
  free_proof_room: "free-proof-room",
  week12_wed_primetime_standard: "single-slate",
  week12_wed_primetime_credit_back: "single-slate",
  week12_thanksgiving_standard: "single-slate",
  week12_thanksgiving_credit_back: "single-slate",
  props_td_sgp_pack: "single-slate",
  main_slate_signals: "single-slate",
  redzone_dfs_pro: "single-slate",
  weekly_all_access: "single-slate",
  pro_founding_monthly: "membership",
  elite_standard_monthly: "membership",
  global_multisport_vip: "membership",
};

async function main() {
  const liveCatalog = JSON.parse(readFileSync(LIVE_CATALOG_JSON, "utf8"));
  const existing = JSON.parse(readFileSync(STOREFRONT_JSON, "utf8"));

  const syncedProducts = (liveCatalog.products || []).map((prod) => {
    const whopCheckoutEnv = KEY_TO_ENV[prod.key] || "WHOP_CHECKOUT_URL";
    const envVal = process.env[whopCheckoutEnv]?.trim();
    const isFree = Number(prod.priceUsd) === 0;
    return {
      id: prod.key,
      slug: prod.gsePackSlug,
      door: KEY_TO_DOOR[prod.key] || (prod.billingType === "renewal" ? "membership" : "single-slate"),
      title: prod.title,
      badge: isFree ? "Free Proof Room - $0" : `${prod.title}`,
      priceCents: Math.round(Number(prod.priceUsd) * 100),
      billingInterval: prod.billingType === "renewal" ? "monthly" : "one-time",
      currency: "usd",
      forSale: true,
      productId: prod.productId,
      planId: prod.variantId,
      whopCheckoutEnv,
      checkoutUrl: envVal || prod.checkoutUrl,
      pledge: isFree ? "Free Verified Ledger Preview" : "30-Day Positive-CLV Pledge",
    };
  });

  const updated = {
    schema: "gse.storefront-products.v2",
    whopCompanyId: liveCatalog.accountId || existing.whopCompanyId || "biz_jzvuDvevsatKWi",
    whopAppId: existing.whopAppId || "app_PrbVglxvAeazeA",
    storefrontUrl: liveCatalog.storefrontUrl || WHOP_SITE_URL,
    canonicalOrigin: "https://www.galaxysportsedge.com",
    canonicalJsonFeed: CANONICAL_PRODUCTS_FEED,
    legalRoutes: existing.legalRoutes,
    liveOriginRoutes: existing.liveOriginRoutes,
    promoCodes: liveCatalog.promoCodes || [],
    webhook: liveCatalog.webhook || null,
    products: syncedProducts,
    lastSyncedAt: new Date().toISOString(),
  };

  writeFileSync(STOREFRONT_JSON, JSON.stringify(updated, null, 2) + "\n", "utf8");

  let siteStatus = null;
  try {
    const r = await fetch(WHOP_SITE_URL, { method: "HEAD", signal: AbortSignal.timeout(10_000) });
    siteStatus = { status: r.status, xWhopApp: r.headers.get("x-whop-app"), ok: r.ok };
  } catch (err) {
    siteStatus = { ok: false, error: err instanceof Error ? err.message : String(err) };
  }

  let originFeedStatus = null;
  try {
    const r = await fetch(CANONICAL_PRODUCTS_FEED, { method: "HEAD", signal: AbortSignal.timeout(10_000) });
    originFeedStatus = { status: r.status, ok: r.ok };
  } catch (err) {
    originFeedStatus = { ok: false, error: err instanceof Error ? err.message : String(err) };
  }

  let whopApiProducts = null;
  const whopApiKey = process.env.WHOP_API_KEY?.trim();
  if (whopApiKey) {
    try {
      const r = await fetch(
        `https://api.whop.com/api/v5/products?company_id=${encodeURIComponent(updated.whopCompanyId)}`,
        {
          headers: { Authorization: `Bearer ${whopApiKey}` },
          signal: AbortSignal.timeout(10_000),
        },
      );
      whopApiProducts = { status: r.status, count: r.ok ? ((await r.json())?.data?.length ?? 0) : 0 };
    } catch (err) {
      whopApiProducts = { error: err instanceof Error ? err.message : String(err) };
    }
  } else {
    whopApiProducts = { configured: false, note: "Set WHOP_API_KEY to query api.whop.com/api/v5/products directly." };
  }

  console.log(
    JSON.stringify(
      {
        storefrontCatalogCount: syncedProducts.length,
        storefrontPath: "infra/whop-storefront/storefront-products.json",
        whopSiteUrl: WHOP_SITE_URL,
        siteStatus,
        originFeedStatus,
        whopApiProducts,
      },
      null,
      2,
    ),
  );
}

main().catch((err) => {
  console.error("[sync-whop-storefront-catalog] FAIL:", err instanceof Error ? err.message : String(err));
  process.exit(1);
});
