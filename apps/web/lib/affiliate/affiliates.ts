/**
 * Centralized Partner & Geo-Aware Book Registry (Wave 5 / Phase 1 Unified).
 *
 * Strictly derives its 17 operators from `AFFILIATE_PARTNERS` in
 * `@/config/affiliates` so dark-launch status, promo params, partner codes,
 * and state eligibility stay in one canonical source of truth.
 *
 * Fail-closed by default:
 *   - All 17 operators ship with `enabled: false` in `@/config/affiliates`.
 *   - Partner redirects activate ONLY when either:
 *       (a) the operator's `enabled` flag in `@/config/affiliates` is `true`
 *           with a valid https URL, OR
 *       (b) `PARTNER_LINKS_ENABLED="true"` (or
 *           `NEXT_PUBLIC_PARTNER_LINKS_ENABLED="true"`) AND `PARTNER_URL_<KEY>`
 *           is set to a valid real-domain http(s) URL.
 *   - Zero imports from `packages/*`, `workers/*`, or `@sports/*`
 *     (enforced by `scripts/guardrails/affiliate-structural-separation.mjs`).
 */

import {
  AFFILIATE_PARTNERS,
  type AffiliateCategory,
  type AffiliatePartnerEntry,
  type AffiliatePartnerSlug,
} from "@/config/affiliates";

export type PartnerBookSlug = AffiliatePartnerSlug;

export interface PartnerBookConfig {
  readonly slug: PartnerBookSlug;
  readonly displayName: string;
  readonly category: AffiliateCategory;
  readonly bonusSummary: string;
  readonly envUrlKey: string;
  readonly envCodeKey: string;
  readonly envPublicCodeKey: string;
  readonly envPromoParamKey: string;
  readonly defaultPromoParam: string;
  readonly eligibleCountries: readonly string[];
  readonly allowedRegions: AffiliatePartnerEntry["allowedRegions"];
  readonly restrictedRegions: readonly string[];
}

export interface ClientPartnerBookInfo {
  readonly slug: PartnerBookSlug;
  readonly displayName: string;
  readonly category: AffiliateCategory;
  readonly bonusSummary: string;
  readonly isPartnerActive: boolean;
  readonly partnerCode: string | null;
}

const NON_RESTRICTED_US_EXCLUDED_STATES: ReadonlySet<string> = new Set([
  "HI",
  "ID",
  "MT",
  "NV",
  "WA",
]);

const INTERNATIONAL_COUNTRIES_BY_SLUG: Readonly<
  Partial<Record<PartnerBookSlug, readonly string[]>>
> = {
  bovada: ["US", "CA"],
  betonline: ["US", "CA"],
  betus: ["US", "CA"],
  mybookie: ["US", "CA"],
  thunderpick: ["CA", "GB", "DE", "AU"],
};

const EXTRA_STATE_RESTRICTIONS_BY_SLUG: Readonly<
  Partial<Record<PartnerBookSlug, readonly string[]>>
> = {
  bovada: ["DE", "MD", "NJ", "NV", "NY"],
  betonline: ["NJ", "NY"],
  betus: ["NJ", "NY", "PA"],
  mybookie: ["NJ", "NV", "NY"],
};

const DISALLOWED_PLACEHOLDER_HOSTS = new Set([
  "example.com",
  "example.org",
  "example.net",
  "localhost",
  "127.0.0.1",
  "0.0.0.0",
]);

const ENTRY_BY_SLUG: ReadonlyMap<PartnerBookSlug, AffiliatePartnerEntry> = new Map(
  AFFILIATE_PARTNERS.map((entry) => [entry.slug, entry]),
);

function buildPartnerBookConfig(entry: AffiliatePartnerEntry): PartnerBookConfig {
  const upperKey = entry.slug.toUpperCase();
  const restricted = [
    ...(entry.restrictedRegions ?? []),
    ...(EXTRA_STATE_RESTRICTIONS_BY_SLUG[entry.slug] ?? []),
  ];
  return {
    slug: entry.slug,
    displayName: entry.displayName,
    category: entry.category,
    bonusSummary: entry.bonusHeadline,
    envUrlKey: `PARTNER_URL_${upperKey}`,
    envCodeKey: `PARTNER_CODE_${upperKey}`,
    envPublicCodeKey: `NEXT_PUBLIC_PARTNER_CODE_${upperKey}`,
    envPromoParamKey: `PARTNER_PROMO_PARAM_${upperKey}`,
    defaultPromoParam: entry.promoParam,
    eligibleCountries: INTERNATIONAL_COUNTRIES_BY_SLUG[entry.slug] ?? ["US"],
    allowedRegions: entry.allowedRegions,
    restrictedRegions: Array.from(new Set(restricted)),
  };
}

export const PARTNER_BOOKS: Readonly<Record<PartnerBookSlug, PartnerBookConfig>> =
  Object.fromEntries(
    AFFILIATE_PARTNERS.map((entry) => [entry.slug, buildPartnerBookConfig(entry)]),
  ) as Readonly<Record<PartnerBookSlug, PartnerBookConfig>>;

export const PARTNER_BOOK_LIST: readonly PartnerBookConfig[] = Object.values(PARTNER_BOOKS);

function isTruthyFlag(val: string | undefined): boolean {
  const norm = (val ?? "").trim().toLowerCase();
  return norm === "true" || norm === "1" || norm === "yes" || norm === "on";
}

function isSafeDestinationUrl(raw: string | undefined): URL | null {
  const trimmed = (raw ?? "").trim();
  if (!trimmed) return null;
  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return null;
  }
  if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
    return null;
  }
  const host = parsed.hostname.toLowerCase();
  if (
    DISALLOWED_PLACEHOLDER_HOSTS.has(host) ||
    host.endsWith(".test") ||
    host.endsWith(".invalid") ||
    host.endsWith(".example") ||
    host.endsWith(".local")
  ) {
    return null;
  }
  return parsed;
}

export function isPartnerLinksEnabled(
  env: Record<string, string | undefined> = process.env,
): boolean {
  return (
    isTruthyFlag(env["PARTNER_LINKS_ENABLED"]) ||
    isTruthyFlag(env["NEXT_PUBLIC_PARTNER_LINKS_ENABLED"])
  );
}

export function getPartnerBookBySlug(slug: string): PartnerBookConfig | null {
  const clean = slug.trim().toLowerCase() as PartnerBookSlug;
  return PARTNER_BOOKS[clean] ?? null;
}

export function isPartnerBookActive(
  slug: string,
  env: Record<string, string | undefined> = process.env,
): boolean {
  const book = getPartnerBookBySlug(slug);
  if (!book) return false;
  const entry = ENTRY_BY_SLUG.get(book.slug);
  if (entry?.enabled === true) {
    const resolvedUrl = env[book.envUrlKey] ?? entry.baseUrl;
    return isSafeDestinationUrl(resolvedUrl) !== null;
  }
  if (!isPartnerLinksEnabled(env)) return false;
  return isSafeDestinationUrl(env[book.envUrlKey]) !== null;
}

export function getPartnerCode(
  slug: string,
  env: Record<string, string | undefined> = process.env,
): string | null {
  const book = getPartnerBookBySlug(slug);
  if (!book) return null;
  const direct = (env[book.envCodeKey] ?? "").trim();
  if (direct.length > 0) return direct;
  const publicCode = (env[book.envPublicCodeKey] ?? "").trim();
  if (publicCode.length > 0) return publicCode;
  const entry = ENTRY_BY_SLUG.get(book.slug);
  if (entry?.enabled === true && entry.partnerCode.trim().length > 0) {
    return entry.partnerCode.trim();
  }
  return null;
}

export function isBookEligibleForRegion(
  slug: string,
  country?: string | null,
  region?: string | null,
): boolean {
  const book = getPartnerBookBySlug(slug);
  if (!book) return false;

  const normCountry = (country ?? "US").trim().toUpperCase();
  if (!book.eligibleCountries.includes(normCountry)) {
    return false;
  }

  const normRegion = (region ?? "").trim().toUpperCase();
  if (!normRegion) {
    return true;
  }

  if (book.restrictedRegions.includes(normRegion)) {
    return false;
  }
  if (normCountry === "US") {
    if (book.allowedRegions === "NON_RESTRICTED_US") {
      return !NON_RESTRICTED_US_EXCLUDED_STATES.has(normRegion);
    }
    if (book.allowedRegions.length > 0) {
      return book.allowedRegions.includes(normRegion);
    }
  }
  return true;
}

export function resolveEligibleBooksForRegion(
  country?: string | null,
  region?: string | null,
  options?: {
    readonly includeInactive?: boolean;
    readonly env?: Record<string, string | undefined>;
  },
): ClientPartnerBookInfo[] {
  const env = options?.env ?? process.env;
  const includeInactive = options?.includeInactive ?? false;
  const results: ClientPartnerBookInfo[] = [];

  for (const book of PARTNER_BOOK_LIST) {
    if (!isBookEligibleForRegion(book.slug, country, region)) continue;
    const active = isPartnerBookActive(book.slug, env);
    if (!includeInactive && !active) continue;
    results.push({
      slug: book.slug,
      displayName: book.displayName,
      category: book.category,
      bonusSummary: book.bonusSummary,
      isPartnerActive: active,
      partnerCode: active ? getPartnerCode(book.slug, env) : null,
    });
  }
  return results;
}

export interface BuildPartnerDestinationParams {
  readonly subid?: string | null;
  readonly src?: string | null;
  readonly utmSource?: string | null;
  readonly utmMedium?: string | null;
  readonly utmCampaign?: string | null;
  readonly utmContent?: string | null;
  readonly market?: string | null;
  readonly game?: string | null;
  readonly env?: Record<string, string | undefined>;
}

export function buildPartnerDestinationUrl(
  slug: string,
  params: BuildPartnerDestinationParams = {},
): URL | null {
  const env = params.env ?? process.env;
  if (!isPartnerBookActive(slug, env)) return null;
  const book = getPartnerBookBySlug(slug);
  if (!book) return null;
  const entry = ENTRY_BY_SLUG.get(book.slug);

  const rawBaseUrl = env[book.envUrlKey] ?? (entry?.enabled ? entry.baseUrl : undefined);
  const base = isSafeDestinationUrl(rawBaseUrl);
  if (!base) return null;

  const destination = new URL(base.toString());
  const subid = (params.subid ?? env["AFFILIATE_SUBID"] ?? "gse").trim() || "gse";
  if (!destination.searchParams.has("subid")) {
    destination.searchParams.set("subid", subid.slice(0, 64));
  }

  const code = getPartnerCode(book.slug, env);
  const codeParamName =
    (env[book.envPromoParamKey] ?? book.defaultPromoParam).trim() ||
    book.defaultPromoParam;
  if (code && !destination.searchParams.has(codeParamName)) {
    destination.searchParams.set(codeParamName, code.slice(0, 64));
  }

  const optionalParams: ReadonlyArray<readonly [string, string | null | undefined]> = [
    ["src", params.src],
    ["utm_source", params.utmSource],
    ["utm_medium", params.utmMedium],
    ["utm_campaign", params.utmCampaign],
    ["utm_content", params.utmContent],
    ["market", params.market],
    ["game", params.game],
  ];
  for (const [key, val] of optionalParams) {
    const clean = (val ?? "").trim();
    if (clean && !destination.searchParams.has(key)) {
      destination.searchParams.set(key, clean.slice(0, 64));
    }
  }

  return destination;
}
