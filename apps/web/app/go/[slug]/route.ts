/**
 * Affiliate click redirect — GET /go/[slug]
 *
 * Routes every outbound partner click through a server-side gate before it
 * leaves the site:
 *
 *   1. Env-backed partner registry (`affiliates.ts`): fail-closed when
 *      unconfigured, geo-checked via `x-vercel-ip-country` and
 *      `x-vercel-ip-country-region`, attaches partner promo code + `subid`,
 *      zero Neon DB calls.
 *   2. DB promotion fallback (`db.promotion`): guarded by the Neon sleep window
 *      (`02:30-06:30 America/Chicago`) and click-time `evaluatePromotionForPublish`.
 *   3. Non-blocking PostHog telemetry (`affiliate_odds_click`), zero PII.
 */

import { NextResponse, type NextRequest } from "next/server";
import { db } from "@sports/db";
import { evaluatePromotionForPublish } from "@/lib/promotions/guards";
import {
  buildPartnerDestinationUrl,
  getPartnerBookBySlug,
  isBookEligibleForRegion,
  isPartnerBookActive,
} from "@/lib/affiliate/affiliates";
import {
  extractForceParam,
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

export const dynamic = "force-dynamic";

interface RouteContext {
  readonly params: { readonly slug: string };
}

function readGeo(request: NextRequest): { country: string; region: string | null } {
  const country = (request.headers.get("x-vercel-ip-country") ?? "US").trim().toUpperCase() || "US";
  const rawRegion =
    request.headers.get("x-vercel-ip-country-region") ??
    request.nextUrl.searchParams.get("state");
  const region = rawRegion ? rawRegion.trim().toUpperCase() : null;
  return { country, region };
}

export async function GET(
  request: NextRequest,
  context: RouteContext,
): Promise<NextResponse> {
  const origin = request.nextUrl.origin;
  const fallback = new URL("/promotions", origin);
  const rawSlug = context.params.slug;
  const slug = typeof rawSlug === "string" ? rawSlug.trim().toLowerCase() : "";

  if (!slug) {
    return NextResponse.json(
      { error: "Unknown partner link" },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }
  fallback.searchParams.set("from", slug);

  const { country, region } = readGeo(request);
  const sp = request.nextUrl.searchParams;

  // 1. Env-configured partner book fast path (zero Neon DB queries).
  const registryBook = getPartnerBookBySlug(slug);
  if (registryBook && isPartnerBookActive(slug)) {
    if (!isBookEligibleForRegion(slug, country, region)) {
      fallback.searchParams.set("geo", "restricted");
      return NextResponse.redirect(fallback, 302);
    }

    const destination = buildPartnerDestinationUrl(slug, {
      src: sp.get("src"),
      utmSource: sp.get("utm_source"),
      utmMedium: sp.get("utm_medium"),
      utmCampaign: sp.get("utm_campaign"),
      utmContent: sp.get("utm_content"),
      market: sp.get("market"),
      game: sp.get("game"),
    });
    if (!destination) {
      return NextResponse.redirect(fallback, 302);
    }

    void capturePostHogServerEvent("affiliate_odds_click", `geo:${country}:${region ?? "na"}`, {
      slug,
      operator: registryBook.slug,
      country,
      region: region ?? "unknown",
      market: sp.get("market") ?? "unknown",
      game: sp.get("game") ?? "unknown",
    });

    return NextResponse.redirect(destination, 302);
  }

  // 2. Guard Neon DB reads during the 02:30-06:30 CT sleep window.
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(new Date(), extractForceParam(request))) {
    if (registryBook) {
      return NextResponse.json(
        { error: "Unknown partner link" },
        { status: 404, headers: { "Cache-Control": "no-store" } },
      );
    }
    fallback.searchParams.set("sleep", "1");
    return NextResponse.redirect(fallback, 302);
  }

  // 3. Database-backed promotion fallback.
  let promo: Awaited<ReturnType<typeof db.promotion.findUnique>>;
  try {
    promo = await db.promotion.findUnique({ where: { slug } });
  } catch {
    return NextResponse.redirect(fallback, 302);
  }
  if (!promo || !promo.affiliateUrl) {
    return NextResponse.json(
      { error: "Unknown partner link" },
      { status: 404, headers: { "Cache-Control": "no-store" } },
    );
  }

  // Compliance re-check at click time — never forward a non-publishable promo.
  const verdict = evaluatePromotionForPublish(promo, { state: region });
  if (!verdict.publishable) {
    return NextResponse.redirect(fallback, 302);
  }

  let destination: URL;
  try {
    destination = new URL(promo.affiliateUrl);
  } catch {
    return NextResponse.redirect(fallback, 302);
  }
  if (destination.protocol !== "http:" && destination.protocol !== "https:") {
    return NextResponse.redirect(fallback, 302);
  }
  const subid = process.env["AFFILIATE_SUBID"] ?? "gse";
  if (!destination.searchParams.has("subid")) {
    destination.searchParams.set("subid", subid);
  }
  for (const attrKey of ["src", "utm_source", "utm_medium", "utm_campaign", "utm_content"]) {
    const val = sp.get(attrKey);
    if (val && !destination.searchParams.has(attrKey)) {
      destination.searchParams.set(attrKey, val.slice(0, 64));
    }
  }

  void capturePostHogServerEvent("affiliate_odds_click", `geo:${country}:${region ?? "na"}`, {
    slug,
    operator: promo.sportsbookKey,
    country,
    region: region ?? "unknown",
  });

  console.info(`[affiliate-click] slug=${slug} operator=${promo.sportsbookKey}`);

  return NextResponse.redirect(destination, 302);
}
