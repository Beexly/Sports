/**
 * Canonical Dark-Launched Affiliate & Partner Configuration.
 *
 * All entries ship with `enabled: false` by default (dark-launched) until an
 * operator agreement is signed, compliance review is complete, and the
 * partner code / approved tracking URL is confirmed.
 *
 * Structural Separation Law:
 *   This file MUST NEVER import from `packages/*`, `workers/*`, or `@sports/*`.
 *   Pick scoring, grading, and model research remain 100% independent of
 *   partner relationships (enforced in CI by affiliate-structural-separation).
 *
 * Default vanity request target:
 *   While `enabled: false`, `partnerCode` defaults to `"GALAXY"` (or the
 *   corresponding `NEXT_PUBLIC_PARTNER_CODE_<KEY>` env override) as the target
 *   vanity code requested during partner onboarding. Disabled partners never
 *   emit outbound redirect URLs (`buildAffiliateRedirectUrl` returns `null`).
 */

export type AffiliateCategory =
  | "dfs_pickem"
  | "dfs_contest"
  | "sportsbook"
  | "prediction_market";

export type AffiliatePromoParam = "promo" | "promocode" | "ref" | "btag";

export type AffiliatePartnerSlug =
  | "prizepicks"
  | "underdog"
  | "drafters"
  | "betr"
  | "boom"
  | "fliff"
  | "thrillzz"
  | "novig"
  | "bovada"
  | "betonline"
  | "betus"
  | "mybookie"
  | "thunderpick"
  | "draftkings"
  | "fanduel"
  | "betmgm"
  | "caesars";

export interface AffiliatePartnerEntry {
  readonly slug: AffiliatePartnerSlug;
  readonly displayName: string;
  readonly enabled: boolean;
  readonly partnerCode: string;
  readonly promoParam: AffiliatePromoParam;
  readonly baseUrl: string;
  readonly betslipDeepLinkTemplate?: string;
  readonly bonusHeadline: string;
  readonly category: AffiliateCategory;
  readonly allowedRegions: readonly string[] | "NON_RESTRICTED_US";
  readonly restrictedRegions?: readonly string[];
  readonly minimumAge: number;
  readonly termsUrl: string;
  readonly disclosureText: string;
  readonly responsibleGamingText: string;
}

const STANDARD_DISCLOSURE_TEXT =
  "Paid partner link. Galaxy Sports Edge may earn a commission on eligible signups under FTC 16 CFR Part 255. Partner links never influence picks or model grades.";

const STANDARD_RG_TEXT =
  "21+ only where eligible. Gambling problem? Call 1-800-GAMBLER. Informational analysis only.";

const NON_RESTRICTED_US_EXCLUDED_STATES: ReadonlySet<string> = new Set([
  "HI",
  "ID",
  "MT",
  "NV",
  "WA",
]);

const DFS_PICKEM_ELIGIBLE_STATES: readonly string[] = [
  "AK",
  "AL",
  "AR",
  "AZ",
  "CA",
  "DC",
  "FL",
  "GA",
  "IL",
  "KS",
  "KY",
  "MA",
  "MN",
  "NC",
  "ND",
  "NE",
  "NM",
  "OK",
  "OR",
  "RI",
  "SC",
  "SD",
  "TN",
  "TX",
  "UT",
  "VA",
  "VT",
  "WI",
  "WV",
  "WY",
];

const REGULATED_US_SPORTSBOOK_STATES: readonly string[] = [
  "AZ",
  "CO",
  "CT",
  "DC",
  "IA",
  "IL",
  "IN",
  "KS",
  "KY",
  "LA",
  "MA",
  "MD",
  "ME",
  "MI",
  "NC",
  "NH",
  "NJ",
  "NY",
  "OH",
  "OR",
  "PA",
  "TN",
  "VA",
  "VT",
  "WV",
  "WY",
];

export const AFFILIATE_PARTNERS: readonly AffiliatePartnerEntry[] = [
  {
    slug: "prizepicks",
    displayName: "PrizePicks",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_PRIZEPICKS"] ?? "GALAXY",
    promoParam: "promo",
    baseUrl: process.env["PARTNER_URL_PRIZEPICKS"] ?? "https://app.prizepicks.com",
    betslipDeepLinkTemplate: "https://app.prizepicks.com/board?promo={partnerCode}",
    bonusHeadline: "Up to $100 first-deposit bonus match",
    category: "dfs_pickem",
    allowedRegions: DFS_PICKEM_ELIGIBLE_STATES,
    restrictedRegions: ["NJ", "NY", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.prizepicks.com/terms",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "underdog",
    displayName: "Underdog",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_UNDERDOG"] ?? "GALAXY",
    promoParam: "promo",
    baseUrl: process.env["PARTNER_URL_UNDERDOG"] ?? "https://underdogfantasy.com",
    betslipDeepLinkTemplate: "https://underdogfantasy.com/pick-em?promo={partnerCode}",
    bonusHeadline: "Up to $100 first-deposit bonus match",
    category: "dfs_pickem",
    allowedRegions: DFS_PICKEM_ELIGIBLE_STATES,
    restrictedRegions: ["NJ", "NY", "WA"],
    minimumAge: 21,
    termsUrl: "https://underdogfantasy.com/terms",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "drafters",
    displayName: "Drafters",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_DRAFTERS"] ?? "GALAXY",
    promoParam: "promo",
    baseUrl: process.env["PARTNER_URL_DRAFTERS"] ?? "https://drafters.com",
    bonusHeadline: "Up to $100 first-deposit bonus",
    category: "dfs_contest",
    allowedRegions: "NON_RESTRICTED_US",
    restrictedRegions: ["HI", "ID", "MT", "NV", "WA"],
    minimumAge: 21,
    termsUrl: "https://drafters.com/terms-of-use",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "betr",
    displayName: "Betr Picks",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BETR"] ?? "GALAXY",
    promoParam: "promo",
    baseUrl: process.env["PARTNER_URL_BETR"] ?? "https://www.betr.app",
    bonusHeadline: "Up to $250 welcome deposit match",
    category: "dfs_pickem",
    allowedRegions: DFS_PICKEM_ELIGIBLE_STATES,
    restrictedRegions: ["NJ", "NY", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.betr.app/terms-of-use",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "boom",
    displayName: "Boom Fantasy",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BOOM"] ?? "GALAXY",
    promoParam: "promo",
    baseUrl: process.env["PARTNER_URL_BOOM"] ?? "https://www.boomfantasy.com",
    bonusHeadline: "Up to $100 first-entry bonus",
    category: "dfs_pickem",
    allowedRegions: DFS_PICKEM_ELIGIBLE_STATES,
    restrictedRegions: ["NJ", "NY", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.boomfantasy.com/terms-of-service",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "fliff",
    displayName: "Fliff",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_FLIFF"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_FLIFF"] ?? "https://www.getfliff.com",
    bonusHeadline: "Up to $100 welcome coin package",
    category: "prediction_market",
    allowedRegions: "NON_RESTRICTED_US",
    restrictedRegions: ["HI", "ID", "LA", "MT", "NV", "TN", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.getfliff.com/terms-of-use",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "thrillzz",
    displayName: "Thrillzz",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_THRILLZZ"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_THRILLZZ"] ?? "https://www.thrillzz.com",
    bonusHeadline: "Up to $100 welcome package",
    category: "prediction_market",
    allowedRegions: "NON_RESTRICTED_US",
    restrictedRegions: ["AL", "GA", "HI", "ID", "IN", "IA", "KY", "LA", "MI", "MN", "MS", "MT", "NV", "NY", "OH", "SC", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.thrillzz.com/terms-and-conditions",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "novig",
    displayName: "Novig",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_NOVIG"] ?? "GALAXY",
    promoParam: "ref",
    baseUrl: process.env["PARTNER_URL_NOVIG"] ?? "https://www.novig.us",
    bonusHeadline: "Up to $100 welcome bonus",
    category: "prediction_market",
    allowedRegions: "NON_RESTRICTED_US",
    restrictedRegions: ["AL", "AZ", "CO", "ID", "LA", "MI", "MT", "NV", "NJ", "TN", "WA"],
    minimumAge: 21,
    termsUrl: "https://www.novig.us/terms",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "bovada",
    displayName: "Bovada",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BOVADA"] ?? "GALAXY",
    promoParam: "btag",
    baseUrl: process.env["PARTNER_URL_BOVADA"] ?? "https://www.bovada.lv",
    bonusHeadline: "Up to $250 sports welcome bonus",
    category: "sportsbook",
    allowedRegions: [],
    minimumAge: 21,
    termsUrl: "https://www.bovada.lv/terms-of-service",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "betonline",
    displayName: "BetOnline",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BETONLINE"] ?? "GALAXY",
    promoParam: "btag",
    baseUrl: process.env["PARTNER_URL_BETONLINE"] ?? "https://www.betonline.ag",
    bonusHeadline: "Up to $250 sports welcome bonus",
    category: "sportsbook",
    allowedRegions: [],
    minimumAge: 21,
    termsUrl: "https://www.betonline.ag/terms-and-conditions",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "betus",
    displayName: "BetUS",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BETUS"] ?? "GALAXY",
    promoParam: "btag",
    baseUrl: process.env["PARTNER_URL_BETUS"] ?? "https://www.betus.com.pa",
    bonusHeadline: "Up to $250 sports welcome bonus",
    category: "sportsbook",
    allowedRegions: [],
    minimumAge: 21,
    termsUrl: "https://www.betus.com.pa/terms-and-conditions/",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "mybookie",
    displayName: "MyBookie",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_MYBOOKIE"] ?? "GALAXY",
    promoParam: "btag",
    baseUrl: process.env["PARTNER_URL_MYBOOKIE"] ?? "https://www.mybookie.ag",
    bonusHeadline: "Up to $250 first-deposit bonus",
    category: "sportsbook",
    allowedRegions: [],
    minimumAge: 21,
    termsUrl: "https://www.mybookie.ag/terms-and-conditions/",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "thunderpick",
    displayName: "Thunderpick",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_THUNDERPICK"] ?? "GALAXY",
    promoParam: "ref",
    baseUrl: process.env["PARTNER_URL_THUNDERPICK"] ?? "https://thunderpick.io",
    bonusHeadline: "Up to $250 first-deposit bonus",
    category: "sportsbook",
    allowedRegions: [],
    minimumAge: 21,
    termsUrl: "https://thunderpick.io/terms-and-conditions",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "draftkings",
    displayName: "DraftKings Sportsbook",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_DRAFTKINGS"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_DRAFTKINGS"] ?? "https://sportsbook.draftkings.com",
    betslipDeepLinkTemplate:
      "https://sportsbook.draftkings.com/?promocode={partnerCode}",
    bonusHeadline: "Up to $200 bonus bets on first wager",
    category: "sportsbook",
    allowedRegions: REGULATED_US_SPORTSBOOK_STATES,
    restrictedRegions: ["TX"],
    minimumAge: 21,
    termsUrl: "https://sportsbook.draftkings.com/help/terms-of-use",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "fanduel",
    displayName: "FanDuel Sportsbook",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_FANDUEL"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_FANDUEL"] ?? "https://sportsbook.fanduel.com",
    betslipDeepLinkTemplate:
      "https://sportsbook.fanduel.com/?promocode={partnerCode}",
    bonusHeadline: "Up to $150 bonus bets on first wager",
    category: "sportsbook",
    allowedRegions: REGULATED_US_SPORTSBOOK_STATES,
    restrictedRegions: ["TX"],
    minimumAge: 21,
    termsUrl: "https://www.fanduel.com/terms",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "betmgm",
    displayName: "BetMGM",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_BETMGM"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_BETMGM"] ?? "https://sports.betmgm.com",
    betslipDeepLinkTemplate:
      "https://sports.betmgm.com/?promocode={partnerCode}",
    bonusHeadline: "Up to $250 first-bet bonus",
    category: "sportsbook",
    allowedRegions: REGULATED_US_SPORTSBOOK_STATES,
    restrictedRegions: ["TX"],
    minimumAge: 21,
    termsUrl: "https://www.betmgm.com/en/p/terms-and-conditions",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
  {
    slug: "caesars",
    displayName: "Caesars Sportsbook",
    enabled: false,
    partnerCode: process.env["NEXT_PUBLIC_PARTNER_CODE_CAESARS"] ?? "GALAXY",
    promoParam: "promocode",
    baseUrl: process.env["PARTNER_URL_CAESARS"] ?? "https://www.caesars.com/sportsbook-and-casino",
    betslipDeepLinkTemplate:
      "https://www.caesars.com/sportsbook-and-casino?promocode={partnerCode}",
    bonusHeadline: "Up to $250 first-bet bonus",
    category: "sportsbook",
    allowedRegions: REGULATED_US_SPORTSBOOK_STATES,
    restrictedRegions: ["TX"],
    minimumAge: 21,
    termsUrl: "https://www.caesars.com/sportsbook-and-casino/terms-of-service",
    disclosureText: STANDARD_DISCLOSURE_TEXT,
    responsibleGamingText: STANDARD_RG_TEXT,
  },
] as const;

export function getActiveAffiliatePartners(
  partners: readonly AffiliatePartnerEntry[] = AFFILIATE_PARTNERS
): readonly AffiliatePartnerEntry[] {
  return partners.filter((partner) => partner.enabled === true);
}

export function getAffiliatePartner(
  bookSlug: string,
  partners: readonly AffiliatePartnerEntry[] = AFFILIATE_PARTNERS
): AffiliatePartnerEntry | undefined {
  if (!bookSlug) return undefined;
  const normalized = bookSlug.trim().toLowerCase();
  return partners.find((partner) => partner.slug === normalized);
}

export function isPartnerEligibleInRegion(
  partner: AffiliatePartnerEntry,
  country: string | null | undefined,
  region: string | null | undefined
): boolean {
  if (!partner.enabled) return false;
  if (!country || country.trim().toUpperCase() !== "US") return false;
  if (!region) return false;

  const state = region.trim().toUpperCase();
  if (!/^[A-Z]{2}$/.test(state)) return false;

  if (partner.restrictedRegions && partner.restrictedRegions.includes(state)) {
    return false;
  }

  if (partner.allowedRegions === "NON_RESTRICTED_US") {
    return !NON_RESTRICTED_US_EXCLUDED_STATES.has(state);
  }

  return partner.allowedRegions.includes(state);
}

export function resolveEligiblePartnersForRegion(
  country: string | null | undefined,
  region: string | null | undefined,
  partners: readonly AffiliatePartnerEntry[] = AFFILIATE_PARTNERS
): readonly AffiliatePartnerEntry[] {
  return partners.filter((partner) =>
    isPartnerEligibleInRegion(partner, country, region)
  );
}

export function buildAffiliateRedirectUrl(
  partner: AffiliatePartnerEntry,
  queryParams?: Readonly<Record<string, string | number | boolean | null | undefined>>
): string | null {
  if (!partner.enabled) return null;

  const url = new URL(partner.baseUrl);
  if (partner.partnerCode && partner.partnerCode.trim().length > 0) {
    url.searchParams.set(partner.promoParam, partner.partnerCode.trim());
  }

  if (queryParams) {
    for (const [key, value] of Object.entries(queryParams)) {
      if (value === null || value === undefined) continue;
      if (key === partner.promoParam) continue;
      const str = String(value).trim();
      if (str.length === 0) continue;
      url.searchParams.set(key, str);
    }
  }

  return url.toString();
}
