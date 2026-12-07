import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { getPackageBySlug } from "@/lib/packages/catalog";
import { resolveStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import { getSingleSlateOffer, singleSlateCheckoutAvailability } from "@/lib/packages/two-door-offers";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { scrubOfferingCopy } from "@/lib/packages/copy-fence";
import {
  filterWriteupsForWindowSlot,
  getRedactedTeasersForWindowSlot,
} from "@/lib/writeups/coach-writeup-engine";
import { PaywallRevealCard } from "@/components/packages/paywall-reveal-card";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";
import { auth } from "@/lib/auth";
import { getUserEntitlements } from "@/lib/entitlements";
import { checkPurchaseLedgerAccess } from "@/lib/packages/purchase-ledger";
import type { CoachGameWriteup } from "@/lib/writeups/coach-writeup-engine";
import { loadActiveSealedSlate } from "@/lib/slate/sealed-slate-store";
import { cardFreshness } from "@/lib/week8/card-freshness";
import { SingleSlateCard } from "../_components/two-door-checkout";
import { loadVerifiedMemberSniperCardAsync } from "@/lib/packages/member-sniper-card-server";

// Live Stage-5 state must never be cached into a stale checkout snapshot.
export const dynamic = "force-dynamic";

interface PageProps {
  params: { slug: string };
  searchParams: { [key: string]: string | string[] | undefined };
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const rawPkg = getPackageBySlug(params.slug);
  if (!rawPkg) {
    return { title: { absolute: "Package Not Found | Galaxy Sports Edge" } };
  }
  const pkg = scrubOfferingCopy(resolveStorefrontPackCopy(rawPkg));
  return {
    title: `${pkg.title} | GSE Pick Packages`,
    description: pkg.description,
  };
}

const eyebrow = "font-numerals text-[11px] uppercase tracking-[0.22em]";

export default async function PackageDetailPage({ params, searchParams }: PageProps) {
  const rawPkg = getPackageBySlug(params.slug);

  if (!rawPkg) {
    return (
      <div className="min-h-screen bg-obsidian text-ion-white">
        <Nav />
        <main id="main-content" className="mx-auto max-w-3xl px-4 py-20 text-center">
          <h1 className="font-display text-3xl">Package Not Found</h1>
          <p className="mt-4 text-ion-1">The package slug &quot;{params.slug}&quot; does not exist in our catalog.</p>
          <Link href="/packages" className="mt-6 inline-block text-plasma transition-colors hover:text-plasma-glow">
            ← Back to Pick Packages
          </Link>
        </main>
        <Footer />
      </div>
    );
  }

  // ── New two-door offers: Stage-5 gated, Whop checkout (with Stripe fallback) ──
  const singleSlateOffer = getSingleSlateOffer(rawPkg.slug);
  if (singleSlateOffer) {
    const queryWhopToken = typeof searchParams.whop_token === "string" ? searchParams.whop_token : undefined;
    const querySessionId = typeof searchParams.session_id === "string" ? searchParams.session_id : undefined;
    let memberUnlocked = false;
    try {
      const session = await auth();
      const userEmail = session?.user?.email ?? null;
      const userId = session?.user?.id ?? null;
      if (userId || userEmail) {
        const [entitlements, ledger] = await Promise.all([
          userId ? getUserEntitlements(userId, userEmail) : Promise.resolve(null),
          checkPurchaseLedgerAccess({ slug: singleSlateOffer.slug, email: userEmail, userId }),
        ]);
        memberUnlocked = Boolean(
          ledger.unlocked || entitlements?.canSeePremiumPicks || entitlements?.canUseFantasyFull,
        );
      }
      if (!memberUnlocked && (queryWhopToken || querySessionId)) {
        const directCheck = await verifyPackagePurchase({
          whopToken: queryWhopToken,
          sessionId: querySessionId,
          slug: singleSlateOffer.slug,
        });
        memberUnlocked = directCheck.authorized;
      }
    } catch {
      memberUnlocked = false;
    }

    const gate = await getStage5GateStatus();
    const memberDelivery = memberUnlocked ? await loadVerifiedMemberSniperCardAsync(true) : null;
    const availability = singleSlateCheckoutAvailability().find(
      (a) => a.offerSlug === singleSlateOffer.slug,
    );
    const hasWhopCheckout = Boolean(availability?.standardConfigured || availability?.creditBackConfigured);
    const fallbackSlug =
      singleSlateOffer.slug === "sunday-full-slate-pack"
        ? "sunday-nfl-5pct-slate"
        : "sgp-correlation-basket";
    const fallbackRawPkg =
      !hasWhopCheckout && singleSlateOffer.forSale !== false
        ? getPackageBySlug(fallbackSlug)
        : undefined;
    const fallbackCleanPkg = fallbackRawPkg
      ? scrubOfferingCopy(resolveStorefrontPackCopy(fallbackRawPkg))
      : undefined;
    const fallbackTeasers = fallbackCleanPkg ? getRedactedTeasersForWindowSlot(fallbackCleanPkg.windowSlot) : [];
    return (
      <div className="min-h-screen bg-obsidian text-ion-white">
        <Nav />
        <main id="main-content" className="mx-auto w-full max-w-3xl px-4 pb-20 pt-12 sm:px-6">
          {memberUnlocked ? (
            <section
              data-testid="whop-pack-unlocked-banner"
              className="mb-6 border border-verify/50 bg-verify/10 p-5"
            >
              <p className={`${eyebrow} text-verify`}>Member Access Active</p>
              <h2 className="mt-1 font-display text-xl text-ion-white">
                Your pack or Pro entitlement is unlocked
              </h2>
              <p className="mt-1 text-sm text-ion-1">
                Go straight to the full vetted card, live edge scanner, and member desk:
              </p>
              {memberDelivery && memberDelivery.sniperPlays.length > 0 ? (
                <div data-testid="unlocked-sniper-card-plays" className="mt-4 space-y-3">
                  {memberDelivery.sniperPlays.map((play) => (
                    <div
                      key={play.pickId}
                      className="border border-verify/40 bg-obsidian p-4"
                    >
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <span className="font-display text-lg text-ion-white">
                          {play.matchup} · {play.selection} ({play.americanOdds > 0 ? `+${play.americanOdds}` : play.americanOdds})
                        </span>
                        <span className="font-numerals text-xs uppercase tracking-[0.16em] text-verify">
                          {play.confidence} · {play.units}
                        </span>
                      </div>
                      <p className="mt-1 font-numerals text-[11px] uppercase tracking-[0.14em] text-ion-2">
                        {play.market} · {play.environment === "indoor_dome" ? "Indoor Dome" : play.environment} · Kickoff {play.kickoffUtc}
                      </p>
                    </div>
                  ))}
                  {memberDelivery.merkleRoot ? (
                    <p className="font-numerals text-[11px] uppercase tracking-[0.14em] text-verify">
                      Pre-kickoff commitment receipt: {memberDelivery.merkleRoot.slice(0, 12)}
                    </p>
                  ) : null}
                </div>
              ) : null}
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  href="/picks"
                  className="bg-verify px-4 py-2 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-plasma-ink"
                >
                  Open Full Picks Card →
                </Link>
                <Link
                  href="/ev"
                  className="border border-verify/60 px-4 py-2 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-verify"
                >
                  Open Full +EV Scanner →
                </Link>
                <Link
                  href="/dashboard"
                  className="border border-mineral px-4 py-2 font-numerals text-xs uppercase tracking-[0.16em] text-ion-1"
                >
                  Manage Access
                </Link>
              </div>
            </section>
          ) : null}
          <Link href="/packages" className={`${eyebrow} text-plasma transition-colors hover:text-plasma-glow`}>
            ← All packs &amp; membership
          </Link>
          <header className="mt-6 border-b border-mineral pb-8">
            <p className={`${eyebrow} text-ion-2`}>Door 2 · Single-slate pack</p>
            <h1 className="mt-3 font-display text-4xl leading-tight text-ion-white sm:text-5xl">
              {singleSlateOffer.title}
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-ion-1">
              {singleSlateOffer.description}
            </p>
          </header>

          <div className="mt-8 space-y-6">
            {fallbackCleanPkg && (
              <div>
                <p className={`${eyebrow} mb-3 text-plasma`}>Direct Stripe Checkout Active</p>
                <PaywallRevealCard
                  pkg={fallbackCleanPkg}
                  teasers={fallbackTeasers}
                  featured
                  ctaTone="solid"
                />
              </div>
            )}
            <SingleSlateCard
              offer={singleSlateOffer}
              gate={gate}
              standardConfigured={availability?.standardConfigured ?? false}
              creditBackConfigured={availability?.creditBackConfigured ?? false}
            />
          </div>

          <section className="mt-10 border border-mineral bg-eclipse p-6">
            <p className={`${eyebrow} text-ion-2`}>The verified record</p>
            <p className="mt-2 text-sm leading-6 text-ion-1">
              We don&apos;t quote win rates here. Every graded play and every pass is sealed
              in the public record - read it before you spend a dollar.
            </p>
            <Link
              href="/record"
              className="mt-4 inline-block border border-plasma px-5 py-3 font-numerals text-sm uppercase tracking-[0.18em] text-plasma transition-colors hover:bg-plasma hover:text-plasma-ink"
            >
              See the verified record →
            </Link>
          </section>
        </main>
        <Footer />
      </div>
    );
  }

  // ── Legacy catalog / specialty packs: existing Stripe unlock flow,
  //    with record banners scrubbed from every rendered surface. ──
  const pkg = scrubOfferingCopy(resolveStorefrontPackCopy(rawPkg));
  const sessionId = typeof searchParams.session_id === "string" ? searchParams.session_id : undefined;
  const whopToken = typeof searchParams.whop_token === "string" ? searchParams.whop_token : undefined;

  let initialUnlockedWriteups: CoachGameWriteup[] | null = null;
  let initialSessionId: string | undefined = undefined;

  if (sessionId || whopToken) {
    const verification = await verifyPackagePurchase({
      sessionId,
      whopToken,
      slug: pkg.slug,
    });

    if (verification.authorized) {
      initialSessionId = sessionId;
      const {
        getActiveUpcomingWriteups,
        WEEK13_SUNDAY_COACH_WRITEUPS,
        WEEK12_SUNDAY_COACH_WRITEUPS,
      } = await import("@/lib/writeups/coach-writeup-engine");
      const pool = getActiveUpcomingWriteups();
      const filtered = filterWriteupsForWindowSlot(
        pool.length > 0 ? pool : WEEK13_SUNDAY_COACH_WRITEUPS,
        pkg.windowSlot,
      );
      const week13Fallback =
        filtered.length > 0
          ? filtered
          : filterWriteupsForWindowSlot(WEEK13_SUNDAY_COACH_WRITEUPS, pkg.windowSlot);
      initialUnlockedWriteups =
        week13Fallback.length > 0
          ? week13Fallback
          : filterWriteupsForWindowSlot(WEEK12_SUNDAY_COACH_WRITEUPS, pkg.windowSlot);
    }
  }

  const teasers = getRedactedTeasersForWindowSlot(pkg.windowSlot);
  const { board: sealedCard } = await loadActiveSealedSlate();
  const cardIsStale = cardFreshness(sealedCard.generated_at).stale;

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
        {cardIsStale ? (
          <div
            data-testid="packages-card-pending-notice"
            className="mb-6 border border-plasma/60 bg-eclipse p-5 text-sm leading-relaxed text-ion-1"
          >
            <strong className="text-plasma">Slate schedule notice:</strong> the next window card
            is currently refreshing. Your unlock covers the active sealed slate and every upcoming
            window update included in this package.
          </div>
        ) : null}
        <div className="mb-6">
          <Link href="/packages" className="text-sm font-semibold text-plasma transition-colors hover:text-plasma-glow">
            ← Back to all Pick Packages
          </Link>
        </div>

        <header className="border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <span className={`${eyebrow} border border-plasma px-2.5 py-1 text-plasma`}>
                {pkg.badge ?? "GSE Pick Package"}
              </span>
              <h1 className="mt-3 font-display text-3xl text-ion-white sm:text-4xl">{pkg.title}</h1>
              <p className="mt-2 text-base text-ion-1">{pkg.subtitle}</p>
            </div>
            <div className="text-right">
              <div className={`${eyebrow} text-ion-2`}>One-Time Unlock</div>
              <div className="font-numerals text-3xl font-semibold tabular-nums text-ion-white">${pkg.standardPriceCents / 100}</div>
            </div>
          </div>
          <p className="mt-4 text-sm leading-6 text-ion-1">{pkg.description}</p>
          <p className="mt-3 text-xs leading-5 text-ion-2">
            Every graded play is sealed in the public record.{" "}
            <Link href="/record" className="text-plasma transition-colors hover:text-plasma-glow">
              See the verified record →
            </Link>
          </p>
        </header>

        <section className="mt-8">
          <PaywallRevealCard
            pkg={pkg}
            teasers={teasers}
            initialUnlockedWriteups={initialUnlockedWriteups}
            initialSessionId={initialSessionId}
          />
        </section>

        <section className="mt-10 border border-mineral bg-eclipse p-6 text-center">
          <h2 className="font-display text-xl text-ion-white">Need help with your purchase or receipt?</h2>
          <p className="mt-2 text-sm text-ion-1">
            Email us at <a href="mailto:support@galaxysportsedge.com" className="text-plasma underline">support@galaxysportsedge.com</a> with your Stripe session ID or Whop membership token.
          </p>
        </section>
      </main>
      <Footer />
    </div>
  );
}