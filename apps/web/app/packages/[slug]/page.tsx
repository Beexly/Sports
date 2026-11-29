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
  LIVE_SLATE_COACH_WRITEUPS,
  filterWriteupsForWindowSlot,
  formatWindowSlotLabel,
  getActiveUpcomingWriteups,
  getRedactedTeasersForWindowSlot,
  sanitizePlainFootballText,
  type CoachGameWriteup,
} from "@/lib/writeups/coach-writeup-engine";
import { PaywallRevealCard } from "@/components/packages/paywall-reveal-card";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";
import { auth } from "@/lib/auth";
import { getUserEntitlements } from "@/lib/entitlements";
import { checkPurchaseLedgerAccess } from "@/lib/packages/purchase-ledger";
import { loadActiveSealedSlate } from "@/lib/slate/sealed-slate-store";
import { cardFreshness } from "@/lib/week8/card-freshness";
import { SingleSlateCard } from "../_components/two-door-checkout";
import {
  loadVerifiedMemberSniperCard,
  type VerifiedMemberSniperDelivery,
} from "@/lib/packages/member-sniper-card-server";
import { loadMember360Bundle, type Member360Bundle } from "@/lib/engine/engine-live-bridge";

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

function formatConfidenceDisplay(val: unknown): string {
  if (typeof val === "number" && Number.isFinite(val)) {
    const score = val <= 1 ? Math.round(val * 100) : Math.round(val);
    return `${Math.max(1, Math.min(99, score))}/100`;
  }
  const raw = String(val ?? "").replace(/%/g, "").trim();
  if (!raw) return "65/100";
  return raw.endsWith("/100") ? raw : `${raw}/100`;
}

function resolveUnlockedWriteups(windowSlot: string, forSale: boolean): CoachGameWriteup[] {
  const activePool = getActiveUpcomingWriteups();
  const filteredActive = filterWriteupsForWindowSlot(activePool, windowSlot);
  if (filteredActive.length > 0) return filteredActive;
  if (!forSale) return filterWriteupsForWindowSlot(LIVE_SLATE_COACH_WRITEUPS, windowSlot);
  return [];
}

function renderRecordTitle(rec: Record<string, unknown>, fallback: string): string {
  const parts = [
    rec.player ?? rec.playerName ?? rec.matchup ?? rec.title ?? rec.name ?? rec.label,
    rec.side ?? rec.selection ?? rec.direction,
    rec.line,
    rec.market ?? rec.propType,
  ]
    .filter((v) => v !== undefined && v !== null && String(v).trim() !== "")
    .map((v) => sanitizePlainFootballText(String(v)));
  return parts.length > 0 ? parts.join(" | ") : fallback;
}

function renderRecordSubline(rec: Record<string, unknown>): string {
  const bits: string[] = [];
  if (rec.matchup && rec.player) bits.push(String(rec.matchup));
  if (rec.american_odds !== undefined || rec.odds !== undefined || rec.market_odds !== undefined) {
    bits.push(`Odds ${String(rec.american_odds ?? rec.odds ?? rec.market_odds)}`);
  }
  if (rec.play_to !== undefined || rec.playTo !== undefined) {
    bits.push(`Play-To ${String(rec.play_to ?? rec.playTo)}`);
  }
  if (rec.confidence !== undefined || rec.conf !== undefined) {
    bits.push(`Confidence ${formatConfidenceDisplay(rec.confidence ?? rec.conf)}`);
  }
  if (rec.rationale || rec.notes || rec.note) {
    bits.push(sanitizePlainFootballText(String(rec.rationale ?? rec.notes ?? rec.note)));
  }
  return bits.join(" | ");
}

function UnlockedMemberDeliverables({
  memberDelivery,
  member360Bundle,
  writeups,
}: {
  memberDelivery: VerifiedMemberSniperDelivery | null;
  member360Bundle: Member360Bundle | null;
  writeups: readonly CoachGameWriteup[];
}): JSX.Element {
  const familyEntries = member360Bundle
    ? Object.entries(member360Bundle.propsByMarketFamily).filter(([, list]) => list.length > 0)
    : [];

  return (
    <div data-testid="unlocked-member-360-delivery" className="mt-5 space-y-6">
      {memberDelivery && memberDelivery.sniperPlays.length > 0 ? (
        <div data-testid="unlocked-sniper-card-plays" className="space-y-3">
          <p className={`${eyebrow} text-verify`}>Official Stage-5 Sniper Card</p>
          {memberDelivery.sniperPlays.map((play) => (
            <div
              key={play.pickId}
              className="border border-verify/40 bg-obsidian p-4"
            >
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <span className="font-display text-lg text-ion-white">
                  {play.matchup} | {play.selection} ({play.americanOdds > 0 ? `+${play.americanOdds}` : play.americanOdds})
                </span>
                <span className="font-numerals text-xs uppercase tracking-[0.16em] text-verify">
                  {play.confidence} | {play.units}
                </span>
              </div>
              <p className="mt-1 font-numerals text-[11px] uppercase tracking-[0.14em] text-ion-2">
                {play.market} | {play.environment === "indoor_dome" ? "Indoor Dome" : play.environment} | Kickoff {play.kickoffUtc}
              </p>
            </div>
          ))}
          {memberDelivery.merkleRoot ? (
            <p className="font-numerals text-[11px] uppercase tracking-[0.14em] text-verify">
              Pre-kickoff commitment receipt: {memberDelivery.merkleRoot.slice(0, 12)}
            </p>
          ) : null}
        </div>
      ) : memberDelivery ? (
        <div className="border border-mineral bg-obsidian p-4 text-xs leading-6 text-ion-1">
          <strong className="text-verify">Stage-5 Main-Line Sniper Status:</strong> Honest PASS
          mode active on main game lines (zero forced action). Full 360 props, correlated SGPs,
          cross-game parlays, and DraftKings DFS lineups are unlocked below.
          {memberDelivery.merkleRoot
            ? ` Receipt: ${memberDelivery.merkleRoot.slice(0, 12)}`
            : ""}
        </div>
      ) : null}

      {member360Bundle ? (
        <div className="space-y-6">
          {(member360Bundle.summary || member360Bundle.confidenceRankedSummary.length > 0) && (
            <section className="border border-mineral bg-obsidian p-5">
              <p className={`${eyebrow} text-plasma`}>Confidence-Ranked Card Summary</p>
              {member360Bundle.summary ? (
                <div className="mt-2 grid gap-2 text-xs text-ion-1 sm:grid-cols-2">
                  {Object.entries(member360Bundle.summary)
                    .filter(([, v]) => typeof v === "string" || typeof v === "number" || typeof v === "boolean")
                    .slice(0, 8)
                    .map(([k, v]) => (
                      <div key={k} className="border border-mineral/50 bg-eclipse px-3 py-2">
                        <span className="font-mono uppercase text-ion-2">{k.replace(/_/g, " ")}: </span>
                        <span className="text-ion-white">{sanitizePlainFootballText(String(v))}</span>
                      </div>
                    ))}
                </div>
              ) : null}
              {member360Bundle.confidenceRankedSummary.length > 0 ? (
                <ol className="mt-3 space-y-2 text-xs text-ion-1">
                  {member360Bundle.confidenceRankedSummary.slice(0, 10).map((item, idx) => (
                    <li key={idx} className="border-b border-mineral/50 pb-2">
                      <div className="font-semibold text-ion-white">
                        {idx + 1}. {renderRecordTitle(item, `Ranked Play #${idx + 1}`)}
                      </div>
                      <div className="mt-0.5 text-ion-2">{renderRecordSubline(item)}</div>
                    </li>
                  ))}
                </ol>
              ) : null}
            </section>
          )}

          {(familyEntries.length > 0 || member360Bundle.propsHighlights.length > 0) && (
            <section className="border border-mineral bg-obsidian p-5">
              <p className={`${eyebrow} text-plasma`}>
                360 Player Props Board ({familyEntries.length || 1} Market Families)
              </p>
              {familyEntries.length > 0 ? (
                <div className="mt-3 grid gap-4 md:grid-cols-2">
                  {familyEntries.map(([family, items]) => (
                    <div key={family} className="border border-mineral/60 bg-eclipse p-4">
                      <h3 className="font-numerals text-xs uppercase tracking-[0.16em] text-ion-white">
                        {family.replace(/_/g, " ")} ({items.length})
                      </h3>
                      <ul className="mt-2 space-y-2 text-xs text-ion-1">
                        {items.slice(0, 8).map((prop, pIdx) => (
                          <li key={pIdx} className="border-t border-mineral/40 pt-1.5">
                            <div className="font-semibold text-ion-white">
                              {renderRecordTitle(prop, "Prop Pick")}
                            </div>
                            <div className="text-ion-2">{renderRecordSubline(prop)}</div>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              ) : (
                <ul className="mt-3 space-y-2 text-xs text-ion-1">
                  {member360Bundle.propsHighlights.slice(0, 14).map((prop, pIdx) => (
                    <li key={pIdx} className="border-b border-mineral/50 pb-2">
                      <div className="font-semibold text-ion-white">
                        {renderRecordTitle(prop, "Prop Highlight")}
                      </div>
                      <div className="text-ion-2">{renderRecordSubline(prop)}</div>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          )}

          {(member360Bundle.correlatedSgps.length > 0 || member360Bundle.crossGameParlays.length > 0) && (
            <section className="border border-mineral bg-obsidian p-5">
              <p className={`${eyebrow} text-plasma`}>Correlated SGPs &amp; Cross-Game Parlays</p>
              <div className="mt-3 grid gap-4 md:grid-cols-2">
                {member360Bundle.correlatedSgps.slice(0, 6).map((sgp, idx) => (
                  <div key={`sgp-${idx}`} className="border border-mineral/60 bg-eclipse p-4 text-xs">
                    <div className="font-semibold text-ion-white">
                      {renderRecordTitle(sgp, `Correlated SGP #${idx + 1}`)}
                    </div>
                    <div className="mt-1 text-ion-2">{renderRecordSubline(sgp)}</div>
                    {Array.isArray(sgp.legs) ? (
                      <ul className="mt-2 space-y-1 text-ion-1">
                        {(sgp.legs as unknown[]).slice(0, 6).map((leg, lIdx) => (
                          <li key={lIdx}>
                            -{" "}
                            {typeof leg === "string"
                              ? sanitizePlainFootballText(leg)
                              : renderRecordTitle((leg as Record<string, unknown>) ?? {}, `Leg ${lIdx + 1}`)}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                ))}
                {member360Bundle.crossGameParlays.slice(0, 6).map((parlay, idx) => (
                  <div key={`parlay-${idx}`} className="border border-mineral/60 bg-eclipse p-4 text-xs">
                    <div className="font-semibold text-ion-white">
                      {renderRecordTitle(parlay, `Cross-Game Parlay #${idx + 1}`)}
                    </div>
                    <div className="mt-1 text-ion-2">{renderRecordSubline(parlay)}</div>
                    {Array.isArray(parlay.legs) ? (
                      <ul className="mt-2 space-y-1 text-ion-1">
                        {(parlay.legs as unknown[]).slice(0, 6).map((leg, lIdx) => (
                          <li key={lIdx}>
                            -{" "}
                            {typeof leg === "string"
                              ? sanitizePlainFootballText(leg)
                              : renderRecordTitle((leg as Record<string, unknown>) ?? {}, `Leg ${lIdx + 1}`)}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                ))}
              </div>
            </section>
          )}

          {member360Bundle.dfsLineups.length > 0 ? (
            <section className="border border-mineral bg-obsidian p-5">
              <p className={`${eyebrow} text-plasma`}>Live DraftKings DFS Lineups</p>
              <div className="mt-3 grid gap-4 md:grid-cols-2">
                {member360Bundle.dfsLineups.slice(0, 6).map((lu, idx) => (
                  <div key={`dfs-${idx}`} className="border border-mineral/60 bg-eclipse p-4 text-xs">
                    <div className="font-semibold text-ion-white">
                      {renderRecordTitle(lu, `DK Lineup #${idx + 1}`)}
                    </div>
                    <div className="mt-1 text-ion-2">{renderRecordSubline(lu)}</div>
                    {Array.isArray(lu.roster ?? lu.players ?? lu.slots) ? (
                      <ul className="mt-2 space-y-1 text-ion-1">
                        {((lu.roster ?? lu.players ?? lu.slots) as unknown[]).slice(0, 9).map((slot, sIdx) => (
                          <li key={sIdx}>
                            -{" "}
                            {typeof slot === "string"
                              ? slot
                              : renderRecordTitle((slot as Record<string, unknown>) ?? {}, `Slot ${sIdx + 1}`)}
                          </li>
                        ))}
                      </ul>
                    ) : null}
                  </div>
                ))}
              </div>
            </section>
          ) : null}
        </div>
      ) : null}

      {writeups.length > 0 ? (
        <section className="border border-mineral bg-obsidian p-5">
          <p className={`${eyebrow} text-verify`}>
            Active Slate Matchup Dossiers ({writeups.length} Games)
          </p>
          <div className="mt-3 space-y-3">
            {writeups.map((w) => (
              <div key={w.id} className="border border-mineral/60 bg-eclipse p-4 text-xs">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <strong className="text-sm text-ion-white">{w.matchup}</strong>
                  <span className="font-numerals text-[11px] uppercase tracking-[0.12em] text-ion-2">
                    {formatWindowSlotLabel(w.windowSlot, w.matchup, w.kickoff)}
                  </span>
                </div>
                <div className="mt-2 grid gap-2 sm:grid-cols-2">
                  <div className="text-ion-1">
                    <strong>Side:</strong> {w.sideTotalCall.sideDecision === "PASS" ? "PASS" : w.sideTotalCall.sideSelection} ({w.sideTotalCall.sideConfidence})
                  </div>
                  <div className="text-ion-1">
                    <strong>Total:</strong> {w.sideTotalCall.totalDecision === "PASS" ? "PASS" : w.sideTotalCall.totalSelection} ({w.sideTotalCall.totalConfidence})
                  </div>
                </div>
                <p className="mt-1.5 text-ion-2">
                  {sanitizePlainFootballText(w.schemeMatchup.coverageShell)}
                </p>
              </div>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}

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
            &lt;- Back to Pick Packages
          </Link>
        </main>
        <Footer />
      </div>
    );
  }

  // New two-door offers: Stage-5 gated, Whop checkout (with Stripe fallback)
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
    const memberDelivery = memberUnlocked ? loadVerifiedMemberSniperCard(true) : null;
    const member360Bundle = memberUnlocked ? loadMember360Bundle(true) : null;
    const unlockedWriteups = memberUnlocked
      ? resolveUnlockedWriteups(singleSlateOffer.windowSlot, singleSlateOffer.forSale !== false)
      : [];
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
                Go straight to the full vetted card, 360 props board, correlated SGPs, and DK DFS lineups below:
              </p>
              <UnlockedMemberDeliverables
                memberDelivery={memberDelivery}
                member360Bundle={member360Bundle}
                writeups={unlockedWriteups}
              />
              <div className="mt-4 flex flex-wrap gap-3">
                <Link
                  href="/picks"
                  className="bg-verify px-4 py-2 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-plasma-ink"
                >
                  Open Full Picks Card -&gt;
                </Link>
                <Link
                  href="/ev"
                  className="border border-verify/60 px-4 py-2 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-verify"
                >
                  Open Full +EV Scanner -&gt;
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
            &lt;- All packs &amp; membership
          </Link>
          <header className="mt-6 border-b border-mineral pb-8">
            <p className={`${eyebrow} text-ion-2`}>Door 2 | Single-slate pack</p>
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
              See the verified record -&gt;
            </Link>
          </section>
        </main>
        <Footer />
      </div>
    );
  }

  // Legacy catalog / specialty packs: Stripe/Whop/session unlock flow
  const pkg = scrubOfferingCopy(resolveStorefrontPackCopy(rawPkg));
  const sessionId = typeof searchParams.session_id === "string" ? searchParams.session_id : undefined;
  const whopToken = typeof searchParams.whop_token === "string" ? searchParams.whop_token : undefined;

  let initialUnlockedWriteups: CoachGameWriteup[] | null = null;
  let initialSessionId: string | undefined = undefined;
  let memberUnlocked = false;

  try {
    const session = await auth();
    const userEmail = session?.user?.email ?? null;
    const userId = session?.user?.id ?? null;
    if (userId || userEmail) {
      const [entitlements, ledger] = await Promise.all([
        userId ? getUserEntitlements(userId, userEmail) : Promise.resolve(null),
        checkPurchaseLedgerAccess({ slug: pkg.slug, email: userEmail, userId }),
      ]);
      memberUnlocked = Boolean(
        ledger.unlocked || entitlements?.canSeePremiumPicks || entitlements?.canUseFantasyFull,
      );
    }
    if (!memberUnlocked && (sessionId || whopToken)) {
      const verification = await verifyPackagePurchase({
        sessionId,
        whopToken,
        slug: pkg.slug,
      });
      memberUnlocked = verification.authorized;
    }
  } catch {
    memberUnlocked = false;
  }

  if (memberUnlocked) {
    initialSessionId = sessionId;
    initialUnlockedWriteups = resolveUnlockedWriteups(pkg.windowSlot, pkg.forSale !== false);
  }

  const memberDelivery = memberUnlocked ? loadVerifiedMemberSniperCard(true) : null;
  const member360Bundle = memberUnlocked ? loadMember360Bundle(true) : null;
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
            &lt;- Back to all Pick Packages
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
              See the verified record -&gt;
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

        {memberUnlocked ? (
          <section className="mt-8 border border-verify/50 bg-verify/10 p-6">
            <p className={`${eyebrow} text-verify`}>Unlocked 360 Member Card &amp; DFS Portfolio</p>
            <UnlockedMemberDeliverables
              memberDelivery={memberDelivery}
              member360Bundle={member360Bundle}
              writeups={initialUnlockedWriteups ?? []}
            />
          </section>
        ) : null}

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
