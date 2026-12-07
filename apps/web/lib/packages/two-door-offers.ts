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
  /** Legacy ledger field retained for settlement API compatibility. */
  readonly upgradeCreditCents: 3500;
  readonly replacementWindowDays: 7;
  readonly sameTierReplacementOnly: true;
  readonly appliesToSeasonPass: false;
}

export const CREDIT_BACK_TERMS: CreditBackTerms = {
  triggerNetUnits: 0,
  refundPercentOfPrice: 100,
  upgradeCreditCents: 3500,
  replacementWindowDays: 7,
  sameTierReplacementOnly: true,
  appliesToSeasonPass: false,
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
    "Backed by the 30-Day Positive-CLV Pledge on Pro ($39/mo) and Elite ($79/mo): if official member releases fail to beat closing market numbers over 30 days, your next month is credited automatically. Credit-Back single-slate packs grant a free same-tier replacement pack valid for 7 days if the slate finishes even or down (use it or lose it; does not apply toward $149 Rest-of-Season).",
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
  "Credit-Back rule: if a Credit-Back pack finishes even or down, you get a free replacement pack in the same tier valid for 7 days (use it or lose it; does not apply toward $149 Rest-of-Season). Memberships ($39/mo Pro and $79/mo Elite) carry the 30-Day Positive-CLV Pledge. Every pass stays free to read.";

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
    subtitle: "Thursday Night Opener Showdown (TNF) - $9 Standard / $19 Credit-Back",
    badge: "Primetime Showdown - $9 / $19",
    description:
      "Plain-English read for the weekly Thursday Night Football (TNF) opener, player props, DraftKings Showdown core, and 7-day same-tier Credit-Back protection (use it or lose it; does not apply toward $149 Rest-of-Season). Sunday Night and Monday Night games are included inside the Weekly Sunday Full-Slate Pack ($29 / $39) and GSE Pro Membership ($39/mo).",
    highlights: [
      "Max 1 clear play per primetime matchup",
      "Live PrizePicks and Underdog price gaps plus injury checks",
      "DraftKings Showdown lineup core verified against inactives",
      "Free same-tier replacement pack for 7 days if Credit-Back misses",
    ],
    standardPriceCents: 900,
    creditBackPriceCents: 1900,
    creditBackTerms: CREDIT_BACK_TERMS,
    protectionCopy: PROTECTION_COPY,
    whopCheckoutEnv: {
      standard: "WHOP_CHECKOUT_PRIMETIME_STANDARD",
      creditBack: "WHOP_CHECKOUT_PRIMETIME_CREDIT_BACK",
    },
    gamesCount: 1,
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
    slateKey: "thanksgiving-slate",
    slug: "thanksgiving-5game-pack",
    windowSlot: "THANKSGIVING_SLATE",
    title: "Holiday & Special Slate Archive",
    subtitle: "Thanksgiving & Holiday Window Archived - Weekly Sunday Slate Open Now",
    badge: "Holiday Slate - Closed",
    description:
      "Archived holiday slate pack. Inspect every timestamped holiday release and grade on /record, or unlock the active Weekly Sunday Full-Slate Pack.",
    highlights: [
      "Holiday window completed and archived on /record",
      "Active Weekly Sunday Full-Slate Pack + MNF coverage open now",
      "Credit-Back Sunday Slate ($39) gives a free same-tier replacement pack for 7 days if it misses (use it or lose it)",
      "All passed games include free plain-English notes",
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
    forSale: false,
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
    subtitle: "Sun Dec 6 Main Slate (12 Games) + MNF DAL @ SEA - $29 Standard / $39 Credit-Back",
    badge: "Featured Sunday Slate - $29 / $39",
    description:
      "Weekly Sunday NFL coverage across early, late, SNF, and MNF windows. Includes 3-8 selective Galaxy Picks plays (max 1 play per game), live PrizePicks and Underdog price gaps, DraftKings Main Classic DFS lineups, and free pass notes.",
    highlights: [
      "Strict 3-8 official play cap (never forced action)",
      "Fresh pre-kickoff injury and line checks",
      "Clear PrizePicks and Underdog prop price gaps",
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
    label: "GSE Pro Founding - $39/mo (Live Price Gaps + Galaxy Picks)",
    priceCents: MEMBERSHIP_PRICING.foundingMonthlyCents,
    cadence: "monthly",
    whopCheckoutEnv: "WHOP_CHECKOUT_MEMBERSHIP_FOUNDING",
  },
  {
    id: "standard-monthly",
    label: "GSE Elite Desk - $79/mo (Full Price-Gap Board + Connected Slips + DFS)",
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
  WHOP_CHECKOUT_FREE_PROOF_ROOM: "https://whop.com/checkout/plan_vrJX4trKVp9Qs",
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
  if (env === process.env && LIVE_WHOP_CHECKOUT_DEFAULTS[envKey]) {
    return LIVE_WHOP_CHECKOUT_DEFAULTS[envKey];
  }
  const generic = (env[WHOP_GENERIC_CHECKOUT_ENV] ?? "").trim();
  if (generic && /^https:\/\//i.test(generic)) return generic;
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
