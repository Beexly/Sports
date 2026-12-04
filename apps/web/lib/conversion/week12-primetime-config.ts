/**
 * Week 12 Thanksgiving Holiday Slate (CHI @ DET, PHI @ DAL, KC @ BUF, DEN @ PIT) Conversion Config
 * Strictly adheres to GSE Public Copy & Compliance Fence:
 * - Zero banned tout vocabulary or unverified historical banners; ledger proof points to /record
 * - Confidence strictly formatted as XX/100 (never %)
 * - Zero internal math jargon or sportsbook affiliate links
 */

export const WHOP_CHECKOUT_PLAN_MAP: Record<
  string,
  { planId: string; checkoutUrl: string; priceLabel: string; title: string }
> = {
  "primetime-showdown-pack": {
    planId: "plan_0hpAyNY6P0kCg",
    checkoutUrl: "https://whop.com/checkout/plan_0hpAyNY6P0kCg",
    priceLabel: "$9",
    title: "Week 12 Midweek Primetime Pack",
  },
  "thanksgiving-5game-pack": {
    planId: "plan_7PAdKsKwd0I4e",
    checkoutUrl: "https://whop.com/checkout/plan_7PAdKsKwd0I4e",
    priceLabel: "$14",
    title: "5-Game Thanksgiving Holiday Pack",
  },
  "sunday-full-slate-pack": {
    planId: "plan_dtbuLS510yf7z",
    checkoutUrl: "https://whop.com/checkout/plan_dtbuLS510yf7z",
    priceLabel: "$29",
    title: "Week 12 Sunday Main Slate Pack",
  },
  "sunday-full-slate-credit-back": {
    planId: "plan_sJD1XkNEFaPS4",
    checkoutUrl: "https://whop.com/checkout/plan_sJD1XkNEFaPS4",
    priceLabel: "$39",
    title: "Sunday Full Slate Pack Credit-Back ($39)",
  },
  "gse-pro-founding": {
    planId: "plan_38ybjdK4BU88I",
    checkoutUrl: "https://whop.com/checkout/plan_38ybjdK4BU88I",
    priceLabel: "$39/mo",
    title: "GSE Pro Founding Membership",
  },
  "season-membership:founding-monthly": {
    planId: "plan_38ybjdK4BU88I",
    checkoutUrl: "https://whop.com/checkout/plan_38ybjdK4BU88I",
    priceLabel: "$39/mo",
    title: "GSE Pro Founding Membership",
  },
  "gse-elite": {
    planId: "plan_RfS7KJHdLIbA3",
    checkoutUrl: "https://whop.com/checkout/plan_RfS7KJHdLIbA3",
    priceLabel: "$79/mo",
    title: "GSE Elite Membership",
  },
  "season-membership:standard-monthly": {
    planId: "plan_RfS7KJHdLIbA3",
    checkoutUrl: "https://whop.com/checkout/plan_RfS7KJHdLIbA3",
    priceLabel: "$79/mo",
    title: "GSE Elite Membership",
  },
  "gse-pro-rest-of-season": {
    planId: "plan_uQBNjfb1VOsWu",
    checkoutUrl: "https://whop.com/checkout/plan_uQBNjfb1VOsWu",
    priceLabel: "$149",
    title: "GSE Pro Rest-of-Season Pass",
  },
  "season-membership:rest-of-season": {
    planId: "plan_uQBNjfb1VOsWu",
    checkoutUrl: "https://whop.com/checkout/plan_uQBNjfb1VOsWu",
    priceLabel: "$149",
    title: "GSE Pro Rest-of-Season Pass",
  },
};

export const FREE_PROOF_ROOM_WHOP_URL = "https://whop.com/checkout/plan_vrJX4trKVp9Qs";
export const FREE_WAR_ROOM_WHOP_URL = FREE_PROOF_ROOM_WHOP_URL;
export const SUNDAY_CREDIT_BACK_WHOP_URL = "https://whop.com/checkout/plan_sJD1XkNEFaPS4";
export const REST_OF_SEASON_WHOP_URL = "https://whop.com/checkout/plan_uQBNjfb1VOsWu";
export const ACTIVE_PRE_KICKOFF_PROMO_CODE = "SHARP20";

export function resolveWhopCheckoutTarget(
  packageSlug: string | null,
  planParam?: string | null,
): string | null {
  if (!packageSlug) return null;
  const normalizedSlug = packageSlug.trim().toLowerCase();
  if (normalizedSlug === "season-membership") {
    const normalizedPlan = (planParam || "founding-monthly").trim().toLowerCase();
    const composite = `season-membership:${normalizedPlan}`;
    return WHOP_CHECKOUT_PLAN_MAP[composite]?.checkoutUrl ?? null;
  }
  return WHOP_CHECKOUT_PLAN_MAP[normalizedSlug]?.checkoutUrl ?? null;
}

/**
 * Normalizes stale Week 11 display labels on /picks without modifying active_sniper_card.json.
 */
export function normalizePublicSlateHeading(rawLabel: string | null | undefined): string {
  if (!rawLabel) return "Sealed Member Slate · Week 12 Primetime & Thanksgiving";
  return rawLabel
    .replace(/Sealed Member Slate\s*\(2026 Week 11\)/gi, "Sealed Member Slate (2026 Week 12 Holiday Window)")
    .replace(/\bWeek 10 NFL Desk\b/gi, "Week 12 NFL Primetime & Holiday Desk");
}

/**
 * Middleware Crawler & Public Storefront Allow-List:
 * Ensures external social link-preview bots (Twitterbot, Facebot, Applebot/iMessage,
 * Discordbot, Slackbot) and unauthenticated storefront crawls pass cleanly on
 * /packages, /pricing, /ev, /picks, /record, /stats, /board, /props, and /api/og.
 */
export const PUBLIC_STOREFRONT_AND_OG_PATHS: readonly string[] = [
  "/",
  "/links",
  "/packages",
  "/pricing",
  "/ev",
  "/picks",
  "/record",
  "/calibration",
  "/tools",
  "/rewards",
  "/stats",
  "/board",
  "/props",
  "/accountability",
  "/llms.txt",
  "/llms-full.txt",
  "/api/og",
  "/api/proof",
  "/api/health",
  "/api/packages/checkout",
  "/api/webhooks/whop",
];

const NEVER_PUBLIC_OPERATOR_PREFIXES = [
  "/admin",
  "/dashboard",
  "/cockpit",
  "/account",
  "/waitlist",
  "/auth",
] as const;

export function isPublicStorefrontOrPreviewRoute(pathname: string): boolean {
  if (
    NEVER_PUBLIC_OPERATOR_PREFIXES.some(
      (p) => pathname === p || pathname.startsWith(`${p}/`),
    )
  ) {
    return false;
  }
  if (pathname === "/") return true;
  return PUBLIC_STOREFRONT_AND_OG_PATHS.some(
    (prefix) => prefix !== "/" && (pathname === prefix || pathname.startsWith(`${prefix}/`)),
  );
}

export interface RawEvRow {
  id: string;
  matchup: string;
  sport: string;
  kickoffLabel: string;
  confidenceScore100: number;
  selectionSide?: string;
  marketLine?: string;
  playerName?: string;
  rationale?: string;
}

export interface PublicSafeEvRow {
  id: string;
  matchup: string;
  sport: string;
  kickoffLabel: string;
  confidenceDisplay: string;
  isFreePreview: boolean;
  selectionPreview: string;
}

/**
 * Server-only redaction serializer for /ev fast snapshot + streaming Suspense:
 * Exposes full detail ONLY for the top 3 free preview edges; strips selectionSide,
 * marketLine, and playerName from all gated Pro rows BEFORE crossing the server-client boundary.
 */
export function redactEvRowsForPublicPayload(
  rows: readonly RawEvRow[],
  freePreviewCount = 3,
): PublicSafeEvRow[] {
  return rows.map((row, idx) => {
    const clampedScore = Math.max(1, Math.min(99, Math.round(row.confidenceScore100)));
    const isFree = idx < freePreviewCount;
    return {
      id: row.id,
      matchup: row.matchup,
      sport: row.sport,
      kickoffLabel: row.kickoffLabel,
      confidenceDisplay: `${clampedScore}/100`,
      isFreePreview: isFree,
      selectionPreview: isFree
        ? [row.playerName, row.selectionSide, row.marketLine].filter(Boolean).join(" · ") ||
          "Open preview active"
        : "Members view official side & number",
    };
  });
}
