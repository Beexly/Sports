import { NextResponse } from "next/server";
import { HELPLINE } from "@/lib/brand";
import whopLiveCatalog from "@/lib/integrations/whop-live-catalog.json";
import { isPackWindowOpen } from "@/lib/packages/current-slate-meta";
import { TWO_DOOR_PACK_OFFERS, MEMBERSHIP_PLANS, POSITIVE_CLV_PLEDGE } from "@/lib/packages/two-door-offers";

export const revalidate = 300;

export async function GET(): Promise<NextResponse> {
  const payload = {
    schema: "gse.storefront-products.v2",
    brand: "Galaxy Sports Edge",
    canonicalOrigin: "https://www.galaxysportsedge.com",
    packagesPage: "https://www.galaxysportsedge.com/packages",
    whopStorefrontUrl: whopLiveCatalog.storefrontUrl,
    whopCompanyId: whopLiveCatalog.accountId,
    pledge: {
      name: POSITIVE_CLV_PLEDGE.pledgeName,
      windowDays: POSITIVE_CLV_PLEDGE.windowDays,
      summary: POSITIVE_CLV_PLEDGE.summary,
    },
    singleSlateOffers: TWO_DOOR_PACK_OFFERS.map((offer) => ({
      slug: offer.slug,
      slateKey: offer.slateKey,
      title: offer.title,
      subtitle: offer.subtitle,
      badge: offer.badge,
      standardPriceCents: offer.standardPriceCents,
      creditBackPriceCents: offer.creditBackPriceCents,
      gamesCount: offer.gamesCount,
      forSale: offer.forSale !== false && isPackWindowOpen(offer.windowSlot),
      url: `https://www.galaxysportsedge.com/packages#${offer.slug}`,
    })),
    membershipPlans: MEMBERSHIP_PLANS.map((plan) => ({
      id: plan.id,
      title: plan.label,
      priceCents: plan.priceCents,
      cadence: plan.cadence,
      url: "https://www.galaxysportsedge.com/packages#season-membership",
    })),
    whopProducts: whopLiveCatalog.products.map((prod) => ({
      key: prod.key,
      gsePackSlug: prod.gsePackSlug,
      title: prod.title,
      priceUsd: prod.priceUsd,
      billingType: prod.billingType,
      productId: prod.productId,
      planId: prod.variantId,
      checkoutUrl: prod.checkoutUrl,
    })),
    promoCodes: whopLiveCatalog.promoCodes.map((pc) => ({
      code: pc.code,
      amountOffPts: pc.amountOffPct,
      status: pc.status,
    })),
    legal: {
      terms: "https://www.galaxysportsedge.com/terms",
      privacy: "https://www.galaxysportsedge.com/privacy",
      responsiblePlay: "https://www.galaxysportsedge.com/responsible-play",
      helpline: `21+ | ${HELPLINE.number}`,
    },
  };

  return NextResponse.json(payload, {
    status: 200,
    headers: {
      "Cache-Control": "public, s-maxage=300, stale-while-revalidate=600",
      "Access-Control-Allow-Origin": "*",
    },
  });
}
