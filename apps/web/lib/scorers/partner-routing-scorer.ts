import { NextRequest } from "next/server";
import {
  AFFILIATE_PARTNERS,
  type AffiliatePartnerEntry,
} from "@/config/affiliates";
import {
  PARTNER_BOOK_LIST,
  buildPartnerDestinationUrl,
  isBookEligibleForRegion,
  isPartnerBookActive,
} from "@/lib/affiliate/affiliates";
import { OPERATOR_REGISTRY } from "@/lib/cockpit/operator-registry";
import { GET as handleGoRedirect } from "@/app/go/[slug]/route";

const VALID_PROMO_PARAMS = new Set(["promo", "promocode", "ref", "btag"]);
const PLACEHOLDER_HOSTS = new Set([
  "example.com",
  "example.org",
  "example.net",
  "localhost",
  "127.0.0.1",
  "0.0.0.0",
]);

export interface PartnerMissingEnvReport {
  readonly slug: string;
  readonly missingUrlEnv: string;
  readonly missingCodeEnv: string;
}

export interface PartnerRoutingScorerOptions {
  readonly includeSimulatedActiveEnv?: boolean;
  readonly partnersOverride?: readonly AffiliatePartnerEntry[];
  readonly envOverride?: Record<string, string | undefined>;
}

export interface PartnerRoutingScorerResult {
  readonly ok: boolean;
  readonly scorer: "partner_code_and_cta_routing";
  readonly violations: ReadonlyArray<string>;
  readonly warnings: ReadonlyArray<string>;
  readonly missingLiveEnvVars: ReadonlyArray<PartnerMissingEnvReport>;
  readonly summary: {
    readonly totalOperatorsAudited: number;
    readonly darkLaunchDefaultFailClosed: boolean;
    readonly simulatedActiveUrlsVerified: number;
    readonly routeRedirectsVerified: number;
    readonly registryOperatorsCount: number;
  };
}

function getCountryAndEligibleRegion(slug: string): {
  country: string;
  eligibleRegion: string | null;
  restrictedRegion: string | null;
} {
  if (slug === "thunderpick") {
    return { country: "CA", eligibleRegion: null, restrictedRegion: null };
  }
  if (slug === "prizepicks" || slug === "underdog" || slug === "betr" || slug === "boom") {
    return { country: "US", eligibleRegion: "TX", restrictedRegion: "NJ" };
  }
  if (slug === "drafters" || slug === "fliff" || slug === "thrillzz" || slug === "novig") {
    return { country: "US", eligibleRegion: "CA", restrictedRegion: "WA" };
  }
  if (slug === "draftkings" || slug === "fanduel" || slug === "betmgm" || slug === "caesars") {
    return { country: "US", eligibleRegion: "NJ", restrictedRegion: "TX" };
  }
  if (slug === "bovada" || slug === "betonline" || slug === "betus" || slug === "mybookie") {
    return { country: "US", eligibleRegion: "TX", restrictedRegion: "NJ" };
  }
  return { country: "US", eligibleRegion: "TX", restrictedRegion: "WA" };
}

function isNonPlaceholderHttpsUrl(rawUrl: string): URL | null {
  try {
    const parsed = new URL(rawUrl);
    if (parsed.protocol !== "https:") return null;
    const host = parsed.hostname.toLowerCase();
    if (
      PLACEHOLDER_HOSTS.has(host) ||
      host.endsWith(".test") ||
      host.endsWith(".invalid") ||
      host.endsWith(".example") ||
      host.endsWith(".local")
    ) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export async function scorePartnerCodeAndCtaRouting(
  options: PartnerRoutingScorerOptions = {},
): Promise<PartnerRoutingScorerResult> {
  const partners = options.partnersOverride ?? AFFILIATE_PARTNERS;
  const includeSim = options.includeSimulatedActiveEnv ?? true;
  const liveEnv = options.envOverride ?? process.env;
  const violations: string[] = [];
  const warnings: string[] = [];
  const missingLiveEnvVars: PartnerMissingEnvReport[] = [];

  if (partners.length !== 17) {
    violations.push(`expected_17_operators_found_${partners.length}`);
  }
  if (PARTNER_BOOK_LIST.length !== 17) {
    violations.push(`partner_book_list_count_mismatch:${PARTNER_BOOK_LIST.length}`);
  }

  // 1. Default dark-launch fail-closed posture check (with clean unset env)
  const cleanUnsetEnv: Record<string, string | undefined> = {};
  let darkLaunchDefaultFailClosed = true;
  for (const partner of partners) {
    if (partner.enabled !== false && !options.partnersOverride) {
      violations.push(`dark_launch_enabled_should_be_false:${partner.slug}`);
      darkLaunchDefaultFailClosed = false;
    }
    if (isPartnerBookActive(partner.slug, cleanUnsetEnv)) {
      violations.push(`fail_closed_active_when_env_unset:${partner.slug}`);
      darkLaunchDefaultFailClosed = false;
    }
    if (buildPartnerDestinationUrl(partner.slug, { env: cleanUnsetEnv }) !== null) {
      violations.push(`fail_closed_url_returned_when_env_unset:${partner.slug}`);
      darkLaunchDefaultFailClosed = false;
    }

    // Check promoParam, FTC disclosure, and 1-800-GAMBLER responsible gaming copy
    if (!VALID_PROMO_PARAMS.has(partner.promoParam)) {
      violations.push(`invalid_promo_param:${partner.slug}:${partner.promoParam}`);
    }
    if (!/FTC/i.test(partner.disclosureText) || !/commission/i.test(partner.disclosureText)) {
      violations.push(`missing_ftc_disclosure:${partner.slug}`);
    }
    if (!/1-800-GAMBLER/.test(partner.responsibleGamingText)) {
      violations.push(`missing_rg_hotline_disclosure:${partner.slug}`);
    }

    // Track missing live env vars for readiness reporting
    const upper = partner.slug.toUpperCase();
    const urlKey = `PARTNER_URL_${upper}`;
    const codeKey = `PARTNER_CODE_${upper}`;
    const pubCodeKey = `NEXT_PUBLIC_PARTNER_CODE_${upper}`;
    const hasUrl = Boolean((liveEnv[urlKey] ?? "").trim());
    const hasCode = Boolean((liveEnv[codeKey] ?? liveEnv[pubCodeKey] ?? "").trim());
    if (!hasUrl || !hasCode) {
      missingLiveEnvVars.push({
        slug: partner.slug,
        missingUrlEnv: hasUrl ? "" : urlKey,
        missingCodeEnv: hasCode ? "" : codeKey,
      });
    }
  }

  if (missingLiveEnvVars.length > 0) {
    warnings.push(
      `live_partner_env_unset_count:${missingLiveEnvVars.length}_of_${partners.length}`,
    );
  }

  // 2. Geo-blocking invariant spot checks across key DFS / contest / sportsbook operators
  for (const state of ["NJ", "NY", "WA"] as const) {
    if (isBookEligibleForRegion("prizepicks", "US", state)) {
      violations.push(`geo_block_failed:prizepicks:US:${state}`);
    }
    if (isBookEligibleForRegion("underdog", "US", state)) {
      violations.push(`geo_block_failed:underdog:US:${state}`);
    }
  }
  for (const state of ["HI", "ID", "MT", "NV", "WA"] as const) {
    if (isBookEligibleForRegion("drafters", "US", state)) {
      violations.push(`geo_block_failed:drafters:US:${state}`);
    }
  }

  // 3. Simulated active URL construction & GET /go/[slug] handler verification
  let simulatedActiveUrlsVerified = 0;
  let routeRedirectsVerified = 0;

  if (includeSim) {
    const simEnv: Record<string, string | undefined> = {
      PARTNER_LINKS_ENABLED: "true",
      AFFILIATE_SUBID: "gse",
    };

    for (const partner of partners) {
      const upper = partner.slug.toUpperCase();
      const baseParsed = isNonPlaceholderHttpsUrl(partner.baseUrl);
      if (!baseParsed) {
        violations.push(`invalid_partner_base_url:${partner.slug}:${partner.baseUrl}`);
        continue;
      }
      const expectedCode = `GALAXY_${upper}`;
      simEnv[`PARTNER_URL_${upper}`] = partner.baseUrl;
      simEnv[`PARTNER_CODE_${upper}`] = expectedCode;

      const dest = buildPartnerDestinationUrl(partner.slug, { env: simEnv });
      if (!dest) {
        violations.push(`active_destination_url_null:${partner.slug}`);
        continue;
      }
      if (dest.protocol !== "https:") {
        violations.push(`active_destination_not_https:${partner.slug}:${dest.toString()}`);
      }
      if (dest.searchParams.get(partner.promoParam) !== expectedCode) {
        violations.push(
          `active_destination_missing_promo_code:${partner.slug}:${partner.promoParam}`,
        );
      }
      if (dest.searchParams.get("subid") !== "gse") {
        violations.push(`active_destination_missing_subid:${partner.slug}`);
      }
      simulatedActiveUrlsVerified += 1;
    }

    // Invoke GET /go/[slug] directly with guarded process.env mutation
    const savedKeys = new Set<string>([
      "PARTNER_LINKS_ENABLED",
      "NEXT_PUBLIC_PARTNER_LINKS_ENABLED",
      "AFFILIATE_SUBID",
      ...partners.flatMap((p) => {
        const u = p.slug.toUpperCase();
        return [`PARTNER_URL_${u}`, `PARTNER_CODE_${u}`, `NEXT_PUBLIC_PARTNER_CODE_${u}`];
      }),
    ]);
    const previousEnv: Record<string, string | undefined> = {};
    for (const key of savedKeys) {
      previousEnv[key] = process.env[key];
    }

    try {
      for (const [k, v] of Object.entries(simEnv)) {
        if (v !== undefined) process.env[k] = v;
      }

      // Test active redirect for representative operators across all 4 promoParam styles
      for (const slug of ["prizepicks", "underdog", "drafters", "fliff", "novig", "bovada"] as const) {
        const partner = partners.find((p) => p.slug === slug);
        if (!partner) continue;
        const { country, eligibleRegion } = getCountryAndEligibleRegion(slug);
        const headers = new Headers({
          "x-vercel-ip-country": country,
          ...(eligibleRegion ? { "x-vercel-ip-country-region": eligibleRegion } : {}),
        });
        const req = new NextRequest(`https://www.galaxysportsedge.com/go/${slug}?src=ws2_audit`, {
          headers,
        });
        const res = await handleGoRedirect(req, { params: { slug } });
        if (res.status !== 302) {
          violations.push(`go_route_expected_302:${slug}:got_${res.status}`);
          continue;
        }
        const loc = res.headers.get("location");
        const parsedLoc = loc ? isNonPlaceholderHttpsUrl(loc) : null;
        const expectedCode = `GALAXY_${slug.toUpperCase()}`;
        if (!parsedLoc) {
          violations.push(`go_route_invalid_location:${slug}:${String(loc)}`);
        } else {
          if (parsedLoc.searchParams.get(partner.promoParam) !== expectedCode) {
            violations.push(`go_route_location_missing_promo:${slug}:${partner.promoParam}`);
          }
          if (parsedLoc.searchParams.get("subid") !== "gse") {
            violations.push(`go_route_location_missing_subid:${slug}`);
          }
          routeRedirectsVerified += 1;
        }
      }

      // Test geo-restricted redirect -> /promotions?from=<slug>&geo=restricted (302)
      const restrictedChecks: Array<readonly [string, string]> = [
        ["prizepicks", "NJ"],
        ["underdog", "NY"],
        ["drafters", "WA"],
      ];
      for (const [slug, state] of restrictedChecks) {
        const req = new NextRequest(`https://www.galaxysportsedge.com/go/${slug}`, {
          headers: new Headers({
            "x-vercel-ip-country": "US",
            "x-vercel-ip-country-region": state,
          }),
        });
        const res = await handleGoRedirect(req, { params: { slug } });
        const loc = res.headers.get("location") ?? "";
        if (res.status !== 302 || !loc.includes("/promotions") || !loc.includes("geo=restricted")) {
          violations.push(`go_route_geo_restrict_failed:${slug}:${state}:status=${res.status}:loc=${loc}`);
        } else {
          routeRedirectsVerified += 1;
        }
      }

      // Test empty and unknown slugs -> 404
      for (const badSlug of ["", "nonexistent_book_ws2"]) {
        const req = new NextRequest(`https://www.galaxysportsedge.com/go/${badSlug || "empty"}`);
        const res = await handleGoRedirect(req, { params: { slug: badSlug } });
        if (res.status !== 404) {
          violations.push(`go_route_bad_slug_expected_404:${badSlug || "EMPTY"}:got_${res.status}`);
        } else {
          routeRedirectsVerified += 1;
        }
      }
    } finally {
      for (const [key, oldVal] of Object.entries(previousEnv)) {
        if (oldVal === undefined) {
          delete process.env[key];
        } else {
          process.env[key] = oldVal;
        }
      }
    }
  }

  return {
    ok: violations.length === 0,
    scorer: "partner_code_and_cta_routing",
    violations,
    warnings,
    missingLiveEnvVars,
    summary: {
      totalOperatorsAudited: partners.length,
      darkLaunchDefaultFailClosed,
      simulatedActiveUrlsVerified,
      routeRedirectsVerified,
      registryOperatorsCount: OPERATOR_REGISTRY.length,
    },
  };
}
