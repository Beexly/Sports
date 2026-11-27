/**
 * Two-door storefront offers and unified Whop value ladder.
 *
 * Door 1 -- Pro ($39/mo founding), Elite ($79/mo), & Rest-of-Season ($149)
 *           Includes the year-round Multi-Sport +EV & Pick'em Scanner
 *           (PrizePicks / Underdog / sharp consensus across NFL, NBA, NHL, CFB),
 *           Sniper 5 NFL Official Card (3-8 plays/week max), and DK DFS Cores.
 * Door 2 -- Auto-Rotating Single-Slate Packs ($9 Primetime / $14 Holiday / $29 Sunday)
 *           Stage-5 gated so checkout opens only when official plays qualify.
 *
 * Payment provider: Whop checkout links (account biz_jzvuDvevsatKWi).
 * Copy fence: zero win rates, zero units strings, zero false FanDuel claims, pure ASCII.
 */

import type { PickPackageOffering } from "./catalog";

export type SingleSlateKey =
  | "primetime-showdown"
  | "thanksgiving-slate"
  | "sunday-full-slate";

export type PackWindowSlot =
  | "TNF"
  | "SUN_EARLY"
  | "SUN_MAIN"
  | "SUN_LATE"
  | "SNF"
  | "MNF"
  | "WEEKEND_PASS"
  | "WEEKLY_PASS"
  | "THANKSGIVING_SLATE";

export interface CreditBackTerms {
  readonly triggerNetUnits: 0;
  readonly refundPercentOfPrice: 100;
  readonly upgradeCreditCents: 3500;
}

export const CREDIT_BACK_TERMS: CreditBackTerms = {
  triggerNetUnits: 0,
  refundPercentOfPrice: 100,
  upgradeCreditCents: 3500,
};

export interface PositiveClvPledgeTerms {
  readonly pledgeName: string;
  readonly windowDays: 30;
  readonly upgradeCreditWindowHours: 72;
  readonly tnfImpulseCreditCents: 900;
  readonly summary: string;
}

export const POSITIVE_CLV_PLEDGE: PositiveClvPledgeTerms = {
  pledgeName: "30-Day Positive-CLV Pledge",
  windowDays: 30,
  upgradeCreditWindowHours: 72,
  tnfImpulseCreditCents: 900,
  summary:
    "Backed by the 30-Day Positive-CLV Pledge: if official member releases fail to outpace closing market numbers over your 30-day evaluation window, your next billing cycle is credited automatically. $9 impulse pack buyers also receive a 72-hour full $9 credit toward $39/mo Pro.",
};

export interface SingleSlatePackOffer extends PickPackageOffering {
  readonly door: "single-slate";
  readonly slateKey: SingleSlateKey;
  readonly creditBackPriceCents: number;
  readonly creditBackTerms: CreditBackTerms;
  readonly whopCheckoutEnv: {
    readonly standard: string;
    readonly creditBack: string;
  };
  readonly protectionCopy: string;
}

const PROTECTION_COPY =
  "Backed by the 30-Day Positive-CLV Pledge plus a 72-hour $9 upgrade credit toward Pro ($39/mo) or Elite ($79/mo) membership. Every passed market ships with free transparent reasoning.";

/**
 * Reference schedule export preserved for backward compatibility across consumers.
 */
export const WEEK11_VERIFIED_SLATE = {
  season: 2026,
  week: 12,
  tnfMatchup: "GB @ LAR | CHI @ DET | PHI @ DAL | KC @ BUF | DEN @ PIT",
  totalGames: 5,
  games: [
    { matchup: "CIN @ WAS", window: "MNF", kickoffEt: "Mon Nov 23 8:15 PM" },
    { matchup: "GB @ LAR", window: "Wednesday Primetime (Netflix)", kickoffEt: "Wed Nov 25 8:00 PM ET" },
    { matchup: "CHI @ DET", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 1:00 PM ET" },
    { matchup: "PHI @ DAL", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 4:30 PM ET" },
    { matchup: "KC @ BUF", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 8:20 PM ET" },
    { matchup: "DEN @ PIT", window: "Black Friday Week 12", kickoffEt: "Fri Nov 27 3:00 PM ET" },
  ],
  thanksgivingWeek12Games: [
    { matchup: "GB @ LAR", window: "Wednesday Primetime (Netflix)", kickoffEt: "Wed Nov 25 8:00 PM ET" },
    { matchup: "CHI @ DET", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 1:00 PM ET" },
    { matchup: "PHI @ DAL", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 4:30 PM ET" },
    { matchup: "KC @ BUF", window: "Thanksgiving Week 12", kickoffEt: "Thu Nov 26 8:20 PM ET" },
    { matchup: "DEN @ PIT", window: "Black Friday Week 12", kickoffEt: "Fri Nov 27 3:00 PM ET" },
  ],
} as const;

export const WEEK10_VERIFIED_SLATE = WEEK11_VERIFIED_SLATE.games;

export const TWO_DOOR_PACK_OFFERS: readonly SingleSlatePackOffer[] = [
  {
    door: "single-slate",
    slateKey: "primetime-showdown",
    slug: "primetime-showdown-pack",
    windowSlot: "PRIMETIME",
    title: "Primetime Showdown Pack",
    subtitle: "Wednesday GB @ LAR Completed (Wait for Active Thanksgiving $14 Door)",
    badge: "Midweek Primetime - Closed",
    description:
      "Full five-stage Sniper read for Week 12 primetime showdown windows, player props, correlated angles, DraftKings Showdown core, and a 72-hour upgrade credit toward $39/mo Pro under the 30-Day Positive-CLV Pledge.",
    highlights: [
      "Strict max 1 high-conviction play per primetime matchup",
      "Live PrizePicks & Underdog pick'em discrepancies + post-inactives check",
      "DraftKings Showdown optimal core + zero-excluded inactive checks",
      "Backed by the 30-Day Positive-CLV Pledge and free pass notes",
    ],
    standardPriceCents: 900,
    creditBackPriceCents: 1900,
    creditBackTerms: CREDIT_BACK_TERMS,
    protectionCopy: PROTECTION_COPY,
    whopCheckoutEnv: {
      standard: "WHOP_CHECKOUT_PRIMETIME_STANDARD",
      creditBack: "WHOP_CHECKOUT_PRIMETIME_CREDIT_BACK",
    },
    gamesCount: 2,
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: false,
    stripeProductId: "",
    stripePriceId: "",
    stripeLookupKey: "",
  },
  {
    door: "single-slate",
    slateKey: "thanksgiving-slate",
    slug: "thanksgiving-5game-pack",
    windowSlot: "THANKSGIVING_SLATE",
    title: "Week 12 Black Friday (DEN @ PIT) & Holiday Pack",
    subtitle: "Black Friday Today: DEN @ PIT (3:00 PM ET / 2:00 PM CT Prime Video) + Holiday Recap (CHI -1.5 & PHI +8.5 Won) - $14",
    badge: "Black Friday DEN @ PIT - $14",
    description:
      "Pre-kickoff Black Friday release for Broncos at Steelers (Today 3:00 PM ET / 2:00 PM CT, Prime Video) following a 2-0 Thanksgiving Sniper spread card (full ledger on /record). Unlocks Stage-5 Sniper plays, 360 player prop edges across all 7 market suites, and DraftKings Showdown optimal cores.",
    highlights: [
      "Black Friday DEN @ PIT Today (2:00 PM CT): Main Lines, 1Q/1H, Kicking & IDP",
      "Postgame Thanksgiving 2-0 Merkle Sniper Receipts Verified on /record",
      "DraftKings Black Friday Showdown (#157076) Cash & 20-Max GPP Cores",
      "Backed by the 30-Day Positive-CLV Pledge and transparent pass notes",
    ],
    standardPriceCents: 1400,
    creditBackPriceCents: 2400,
    creditBackTerms: CREDIT_BACK_TERMS,
    protectionCopy: PROTECTION_COPY,
    whopCheckoutEnv: {
      standard: "WHOP_CHECKOUT_THANKSGIVING_STANDARD",
      creditBack: "WHOP_CHECKOUT_THANKSGIVING_CREDIT_BACK",
    },
    gamesCount: 5,
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: true,
    stripeProductId: "",
    stripePriceId: "",
    stripeLookupKey: "",
  },
  {
    door: "single-slate",
    slateKey: "sunday-full-slate",
    slug: "sunday-full-slate-pack",
    windowSlot: "SUNDAY_FULL",
    title: "Weekly Sunday Full-Slate Pack",
    subtitle: "Active Sunday Early + Afternoon + SNF Sniper Card & DraftKings Cores",
    badge: "Sunday Full Slate - $29",
    description:
      "Complete weekly Sunday NFL coverage across early, late, and SNF windows. Delivers 3-8 ultra-selective Sniper releases (strict <= 1 play per game), live PrizePicks/Underdog +EV edges, and DraftKings Main Classic DFS cores while publishing honest pass reasoning.",
    highlights: [
      "Strict 3-8 official Sniper card limit (zero forced action)",
      "Live pre-kickoff 90-min injury & line-steam verification",
      "Full +EV soft-book player prop & pick'em discrepancy sheet",
      "DraftKings Sunday Main Classic cash and GPP DFS cores",
    ],
    standardPriceCents: 2900,
    creditBackPriceCents: 3900,
    creditBackTerms: CREDIT_BACK_TERMS,
    protectionCopy: PROTECTION_COPY,
    whopCheckoutEnv: {
      standard: "WHOP_CHECKOUT_SUNDAY_STANDARD",
      creditBack: "WHOP_CHECKOUT_SUNDAY_CREDIT_BACK",
    },
    gamesCount: 13,
    includesProps: true,
    includesSgp: true,
    includesDfs: true,
    forSale: true,
    stripeProductId: "",
    stripePriceId: "",
    stripeLookupKey: "",
  },
];

export function getSingleSlateOffer(slug: string): SingleSlatePackOffer | undefined {
  return TWO_DOOR_PACK_OFFERS.find((o) => o.slug === slug);
}

export function isSingleSlateOfferSlug(slug: string): boolean {
  return TWO_DOOR_PACK_OFFERS.some((o) => o.slug === slug);
}

// ---------------------------------------------------------------------------
// Door 1 -- Pro ($39/mo), Elite ($79/mo) & Seasonal ($149) Memberships
// ---------------------------------------------------------------------------

export const FOUNDING_SEAT_LIMIT = 100;
export const SEASON_MEMBERSHIP_SLUG = "season-membership";

export const MEMBERSHIP_PRICING = {
  /** $39.00/mo -- Pro tier founding monthly rate (first 100 members). */
  foundingMonthlyCents: 3900,
  /** $79.00/mo -- Elite tier monthly rate (multi-sport +EV + MME DFS + full card). */
  standardMonthlyCents: 7900,
  /** $149 one-time -- rest of season + playoffs pass. */
  restOfSeasonCents: 14900,
} as const;

export type MembershipPlanId = "founding-monthly" | "standard-monthly" | "rest-of-season";

export interface MembershipPlan {
  readonly id: MembershipPlanId;
  readonly label: string;
  readonly priceCents: number;
  readonly cadence: "monthly" | "one-time";
  readonly whopCheckoutEnv: string;
}

export const MEMBERSHIP_PLANS: readonly MembershipPlan[] = [
  {
    id: "founding-monthly",
    label: "GSE Pro Founding - $39/mo (Live Multi-Sport +EV Scanner + Sniper 5)",
    priceCents: MEMBERSHIP_PRICING.foundingMonthlyCents,
    cadence: "monthly",
    whopCheckoutEnv: "WHOP_CHECKOUT_MEMBERSHIP_FOUNDING",
  },
  {
    id: "standard-monthly",
    label: "GSE Elite Desk - $79/mo (Full +EV Board + Correlated Slips + DK MME DFS)",
    priceCents: MEMBERSHIP_PRICING.standardMonthlyCents,
    cadence: "monthly",
    whopCheckoutEnv: "WHOP_CHECKOUT_MEMBERSHIP_STANDARD",
  },
  {
    id: "rest-of-season",
    label: "Rest of season + playoffs pass - $149 one-time",
    priceCents: MEMBERSHIP_PRICING.restOfSeasonCents,
    cadence: "one-time",
    whopCheckoutEnv: "WHOP_CHECKOUT_MEMBERSHIP_REST_OF_SEASON",
  },
];

export function selectMembershipMonthlyPrice(memberIndex: number): {
  priceCents: number;
  rate: "founding" | "standard";
} {
  if (!Number.isInteger(memberIndex) || memberIndex < 0) {
    throw new Error(`memberIndex must be a non-negative integer, got ${memberIndex}`);
  }
  return memberIndex < FOUNDING_SEAT_LIMIT
    ? { priceCents: MEMBERSHIP_PRICING.foundingMonthlyCents, rate: "founding" }
    : { priceCents: MEMBERSHIP_PRICING.standardMonthlyCents, rate: "standard" };
}

export const FOUNDING_SEAT_COPY = `Founding pricing - first ${FOUNDING_SEAT_LIMIT} members`;

// ---------------------------------------------------------------------------
// Whop checkout-link resolution (env-driven, fail-closed)
// ---------------------------------------------------------------------------

export const WHOP_GENERIC_CHECKOUT_ENV = "WHOP_CHECKOUT_LINK";

export const LIVE_WHOP_CHECKOUT_DEFAULTS: Readonly<Record<string, string>> = {
  WHOP_CHECKOUT_PRIMETIME_STANDARD: "https://whop.com/checkout/plan_0hpAyNY6P0kCg",
  WHOP_CHECKOUT_PRIMETIME_CREDIT_BACK: "https://whop.com/checkout/plan_YSP45q7ambsFX",
  WHOP_CHECKOUT_THANKSGIVING_STANDARD: "https://whop.com/checkout/plan_7PAdKsKwd0I4e",
  WHOP_CHECKOUT_THANKSGIVING_CREDIT_BACK: "https://whop.com/checkout/plan_5xNuUDR90Q8u3",
  WHOP_CHECKOUT_SUNDAY_STANDARD: "https://whop.com/checkout/plan_dtbuLS510yf7z",
  WHOP_CHECKOUT_SUNDAY_CREDIT_BACK: "https://whop.com/checkout/plan_sJD1XkNEFaPS4",
  WHOP_CHECKOUT_MEMBERSHIP_FOUNDING: "https://whop.com/checkout/plan_38ybjdK4BU88I",
  WHOP_CHECKOUT_MEMBERSHIP_STANDARD: "https://whop.com/checkout/plan_RfS7KJHdLIbA3",
  WHOP_CHECKOUT_MEMBERSHIP_REST_OF_SEASON: "https://whop.com/checkout/plan_uQBNjfb1VOsWu",
};

export function resolveWhopCheckoutUrl(
  envKey: string,
  env: Record<string, string | undefined> = process.env,
): string | null {
  const raw = (env[envKey] ?? "").trim();
  if (raw && /^https:\/\//i.test(raw)) return raw;
  const generic = (env[WHOP_GENERIC_CHECKOUT_ENV] ?? "").trim();
  if (generic && /^https:\/\//i.test(generic)) return generic;
  if (env === process.env && LIVE_WHOP_CHECKOUT_DEFAULTS[envKey]) {
    return LIVE_WHOP_CHECKOUT_DEFAULTS[envKey];
  }
  return null;
}

export interface OfferCheckoutAvailability {
  readonly offerSlug: string;
  readonly standardConfigured: boolean;
  readonly creditBackConfigured: boolean;
}

export function singleSlateCheckoutAvailability(
  env: Record<string, string | undefined> = process.env,
): readonly OfferCheckoutAvailability[] {
  return TWO_DOOR_PACK_OFFERS.map((offer) => ({
    offerSlug: offer.slug,
    standardConfigured: resolveWhopCheckoutUrl(offer.whopCheckoutEnv.standard, env) !== null,
    creditBackConfigured: resolveWhopCheckoutUrl(offer.whopCheckoutEnv.creditBack, env) !== null,
  }));
}

export function membershipCheckoutAvailability(
  env: Record<string, string | undefined> = process.env,
): Readonly<Record<MembershipPlanId, boolean>> {
  const availability = {} as Record<MembershipPlanId, boolean>;
  for (const plan of MEMBERSHIP_PLANS) {
    availability[plan.id] = resolveWhopCheckoutUrl(plan.whopCheckoutEnv, env) !== null;
  }
  return availability;
}
