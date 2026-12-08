import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { auth } from "@/lib/auth";
import { getUserEntitlements } from "@/lib/entitlements";
import { loadDoctrineBoard } from "@/lib/board/doctrine-loader";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { getActiveSlateMeta, isPackWindowOpen } from "@/lib/packages/current-slate-meta";
import { loadActiveSealedSlate } from "@/lib/slate/sealed-slate-store";
import {
  formatUnits,
  formatWlp,
  verifiedLedger,
} from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import { loadVerifiedWeek12SovereignSlate } from "@/lib/slate/sovereign-week12-loader";
import {
  sealedPacketInProgressCopy,
  sealedPacketState,
  slateHasLaterWindows,
} from "@/lib/slate/sealed-pack-freshness";
import { checkPurchaseLedgerAccess } from "@/lib/packages/purchase-ledger";
import { loadVerifiedMemberSniperCardAsync } from "@/lib/packages/member-sniper-card-server";
import {
  ACTIVE_PRE_KICKOFF_PROMO_CODE,
  FREE_WAR_ROOM_WHOP_URL,
} from "@/lib/conversion/week12-primetime-config";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "NFL Picks | Galaxy Sports Edge" },
  description:
    "Official plays scored out of 100, transparent passes with reasons, and our time-stamped member record.",
  alternates: { canonical: "/picks" },
  openGraph: {
    title: "NFL Picks | Galaxy Sports Edge",
    description:
      "Official plays scored out of 100, transparent passes with reasons, and a verified public record.",
    url: "https://www.galaxysportsedge.com/picks",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=picks&v=20261203-w13",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge NFL Picks",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "NFL Picks | Galaxy Sports Edge",
    description:
      "Official plays scored out of 100, transparent passes with reasons, and a verified public record.",
    images: ["https://www.galaxysportsedge.com/api/og?page=picks&v=20261203-w13"],
  },
};

export default async function PicksPage(): Promise<JSX.Element> {
  let viewerEntitlements: Awaited<ReturnType<typeof getUserEntitlements>> | undefined;
  let ledgerUnlocked = false;
  try {
    const session = await auth();
    const userId = session?.user?.id ?? null;
    const userEmail = session?.user?.email ?? null;
    if (userId || userEmail) {
      const [entitlements, primetimeLedger, tgLedger, sunLedger] = await Promise.all([
        userId ? getUserEntitlements(userId, userEmail) : Promise.resolve(undefined),
        checkPurchaseLedgerAccess({
          slug: "primetime-showdown-pack",
          email: userEmail,
          userId,
        }),
        checkPurchaseLedgerAccess({
          slug: "thanksgiving-5game-pack",
          email: userEmail,
          userId,
        }),
        checkPurchaseLedgerAccess({
          slug: "sunday-full-slate-pack",
          email: userEmail,
          userId,
        }),
      ]);
      viewerEntitlements = entitlements;
      ledgerUnlocked =
        primetimeLedger.unlocked || tgLedger.unlocked || sunLedger.unlocked;
    }
  } catch {
    viewerEntitlements = undefined;
    ledgerUnlocked = false;
  }

  const memberUnlocked = Boolean(
    viewerEntitlements?.canSeePremiumPicks ||
      viewerEntitlements?.canUseFantasyFull ||
      ledgerUnlocked,
  );
  const memberDelivery = memberUnlocked ? await loadVerifiedMemberSniperCardAsync(true) : null;

  const [board, gateStatus, sealedSlate] = await Promise.all([
    loadDoctrineBoard(viewerEntitlements),
    getStage5GateStatus(),
    loadActiveSealedSlate(),
  ]);
  const blackFridayOpen = isPackWindowOpen("THANKSGIVING_SLATE") && gateStatus.checkoutEnabled;
  const week12Sovereign = (() => {
    try {
      return loadVerifiedWeek12SovereignSlate();
    } catch {
      return null;
    }
  })();

  const activeSlate = getActiveSlateMeta();
  const isArchivedPriorWeek = Boolean(
    week12Sovereign && (week12Sovereign.week ?? 12) < activeSlate.week,
  );
  const sealedSlatePlaysCount = isArchivedPriorWeek
    ? gateStatus.officialPlayCount
    : week12Sovereign
      ? week12Sovereign.counts.sealed_member_plays
      : sealedSlate.board.main.length +
        sealedSlate.board.props.length +
        (sealedSlate.board.watch?.one_q?.length ?? 0) +
        (sealedSlate.board.watch?.kicking?.length ?? 0) +
        (sealedSlate.board.watch?.idp?.length ?? 0) +
        (sealedSlate.board.watch?.atd?.length ?? 0);
  const evaluatedMarketsCount = isArchivedPriorWeek
    ? board.zone1.length + board.zone2.length
    : week12Sovereign
      ? week12Sovereign.counts.evaluated
      : sealedSlate.board.counts.evaluated;

  const sealedPacket =
    !isArchivedPriorWeek && week12Sovereign
      ? sealedPacketState(week12Sovereign.execution_receipt.primary_matchup)
      : null;
  const sealedPacketKickedOff = sealedPacket === "KICKED_OFF";
  const laterWindowsAhead = slateHasLaterWindows();
  const sealedWeek = sealedSlate.board.week ?? 0;
  const displaySlateTitle = isArchivedPriorWeek
    ? `${activeSlate.season} ${activeSlate.slateLabel}`
    : week12Sovereign
      ? week12Sovereign.window_label.replace(/^Sealed Member Slate \(|\)$/g, "") || activeSlate.slateLabel
      : sealedWeek < activeSlate.week
        ? `${activeSlate.season} ${activeSlate.slateLabel}`
        : `${sealedSlate.board.season ?? activeSlate.season} Week ${sealedWeek}`;

  const ledger = verifiedLedger;
  const gate = ledger.official.gate;

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow">Galaxy Picks - Plays, passes, and public record</p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          The Picks
        </h1>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-ion-1">
          Every pick we post and every game we sit out, in one place.
        </p>
        <p
          data-testid="picks-last-updated"
          className="mt-3 font-mono text-xs uppercase tracking-wider text-ion-2"
        >
          Last updated:{" "}
          {board.generatedAt.length >= 16
            ? `${board.generatedAt.slice(0, 16).replace("T", " ")} UTC`
            : "Verified pre-kickoff"}
        </p>

        {/* Verified record strip - every number from the recomputed artifact */}
        <section className="mt-8 surface-card p-6" data-testid="verified-record-strip">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="font-mono text-[13px] uppercase tracking-[0.14em] text-ion-2">
                Official Member Record
              </div>
              <div className="mt-1 font-display text-3xl text-verify">
                {formatWlp(ledger.official.wlp)}{" "}
                <span className="text-xl text-ion-1">
                  {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u
                </span>{" "}
                <span className="text-sm text-ion-2">
                  ({formatUnits(ledger.official.units.total)} weighted)
                </span>
              </div>
            </div>
            <div className="text-left sm:text-right">
              <div className="font-mono text-[13px] uppercase tracking-[0.14em] text-ion-2">
                Pre-Kickoff Receipts Locked
              </div>
              <div className="mt-1 font-display text-3xl text-ion-white">
                {new Intl.NumberFormat("en-US").format(ledger.commitments.fullyVerified)}
              </div>
              <div className="mt-0.5 font-mono text-[13px] text-ion-2">
                {gate.clvBackedSettled}/{gate.target} toward 200-play milestone
              </div>
            </div>
          </div>
          <p className="mt-3 text-[13px] leading-relaxed text-ion-2">
            Every official pick is digitally time-stamped and locked before kickoff so nothing can
            ever be edited or deleted after a game starts. See the full ledger at /record.
          </p>
          <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:flex-wrap">
            <TrackedCheckoutLink
              href="/packages?utm_source=site-picks&utm_medium=internal&utm_campaign=sticky-upsell"
              surface="picks_sticky_strip"
              packageSlug="sunday-full-slate-pack"
              packageName="Sunday Credit-Back Slate"
              plan="credit-back"
              price={39}
              ctaLabel="picks_sticky_packages_cta"
              className="inline-flex min-h-11 w-full items-center justify-center rounded-md bg-plasma px-5 py-3 font-numerals text-[13px] font-semibold uppercase tracking-[0.14em] text-plasma-ink transition-opacity hover:opacity-90 sm:w-auto"
            >
              Unlock Member Packs -&gt;
            </TrackedCheckoutLink>
            <Link href="/record" className="btn btn-ghost min-h-11 w-full justify-center py-3 text-[13px] sm:w-auto">
              Verify the record
            </Link>
            <Link href="/calibration" className="btn btn-ghost min-h-11 w-full justify-center py-3 text-[13px] sm:w-auto">
              Confidence &amp; Grading
            </Link>
          </div>
        </section>

        {/* Two-surface honesty split: Free Public Pass Log vs Sealed Member Slate */}
        <section className="mt-8 grid gap-4 sm:grid-cols-2" data-testid="picks-surface-split">
          <div className="surface-card p-5">
            <div className="font-mono text-[13px] uppercase tracking-[0.14em] text-ion-2">
              Free Public Pass Log
            </div>
            <div className="mt-1 font-display text-2xl text-ion-white">
              {board.zone1.length} public plays - {board.zone2.length} documented passes
            </div>
            <p className="mt-2 text-[13px] leading-relaxed text-ion-2">
              {gateStatus.checkoutEnabled
                ? `Pre-game check: ${gateStatus.officialPlayCount} ${
                    gateStatus.officialPlayCount === 1 ? "play" : "plays"
                  } cleared for the member slate (${gateStatus.databaseOfficialPlayCount} live-database, ${gateStatus.sealedMemberCardOfficialPlayCount} sealed-card).`
                : gateStatus.reason}
            </p>
          </div>
          <div className="surface-card p-5">
            <div className="font-mono text-[13px] uppercase tracking-[0.14em] text-plasma">
              Sealed Member Slate ({displaySlateTitle})
            </div>
            <div className="mt-1 font-display text-2xl text-ion-white">
              {sealedSlatePlaysCount} member markets sealed ({evaluatedMarketsCount} evaluated)
            </div>
            {isArchivedPriorWeek ? (
              <>
                <p className="mt-2 text-[13px] leading-relaxed text-ion-2">
                  {activeSlate.slateLabel} member cards seal pre-kickoff once 90-minute official
                  inactive lists and line-steam checks clear. Prior settled slates are archived on
                  /record and active packs live on /packages.
                </p>
                {week12Sovereign && (
                  <p className="mt-2 font-mono text-[13px] uppercase tracking-[0.12em] text-ion-1">
                    Week 12 archived results live on /record.
                  </p>
                )}
              </>
            ) : sealedPacketKickedOff && laterWindowsAhead ? (
              <>
                <p className="mt-2 text-[13px] leading-relaxed text-ion-2">
                  {sealedPacketInProgressCopy()} Open packs on /packages and graded results on
                  /record.
                </p>
                {week12Sovereign && (
                  <p className="mt-2 font-mono text-[13px] uppercase tracking-[0.12em] text-verify">
                    Pre-kickoff time-stamp verified - 5/5 pre-game checks passed
                  </p>
                )}
              </>
            ) : sealedPacketKickedOff ? (
              <>
                <p className="mt-2 text-[13px] leading-relaxed text-ion-2">
                  This packet is complete. Its window has kicked off, so the card is archived rather than
                  repriced: nothing here is a live ticket any more. Inspect completed results on /record or active packs on /packages.
                </p>
                <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.14em] text-ion-1">
                  Archived packet - time-stamped pre-kickoff with 5/5 pre-game checks passed
                </p>
              </>
            ) : (
              <>
                <p className="mt-2 text-xs leading-relaxed text-ion-2">
                  Member packs on /packages open the full pre-kickoff packet (game lines, player
                  props, plus-money pairings, and DraftKings cores) verified against active injury
                  rulings.
                </p>
                {week12Sovereign && (
                  <p className="mt-2 font-mono text-[10px] uppercase tracking-[0.14em] text-verify">
                    Pre-kickoff time-stamp verified - 5/5 pre-game checks passed
                  </p>
                )}
              </>
            )}
          </div>
        </section>

        {memberUnlocked && memberDelivery && memberDelivery.sniperPlays.length > 0 ? (
          <section
            data-testid="member-sniper-card-unlocked"
            className="mt-10 border border-verify/50 bg-verify/10 p-6"
          >
            <div className="flex flex-wrap items-baseline justify-between gap-2">
              <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-verify">
                Unlocked Galaxy Picks Card - {activeSlate.slateLabel}
              </p>
              {memberDelivery.merkleRoot ? (
                <span className="font-mono text-[10px] uppercase tracking-[0.14em] text-verify">
                  Receipt {memberDelivery.merkleRoot.slice(0, 12)}
                </span>
              ) : null}
            </div>
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              {memberDelivery.sniperPlays.map((play) => (
                <div
                  key={play.pickId}
                  className="border border-mineral bg-obsidian p-4"
                >
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <span className="font-display text-xl text-ion-white">
                      {play.matchup} - {play.selection} ({play.americanOdds > 0 ? `+${play.americanOdds}` : play.americanOdds})
                    </span>
                    <span className="font-numerals text-xs uppercase tracking-[0.16em] text-verify">
                      {play.confidence} - {play.units}
                    </span>
                  </div>
                  <p className="mt-1 font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    {play.market} - {play.environment === "indoor_dome" ? "Indoor Dome" : play.environment} - Kickoff {play.kickoffUtc}
                  </p>
                </div>
              ))}
            </div>
          </section>
        ) : null}

        {/* Today's two-doctrines board */}
        <div className="mt-10">
          <DoctrineBoardView board={board} />
        </div>

        <section className="mt-10 flex flex-wrap gap-3">
          {blackFridayOpen ? (
            <TrackedCheckoutLink
              href="/api/packages/checkout?packageSlug=thanksgiving-5game-pack"
              surface="picks_bottom_bar"
              packageSlug="thanksgiving-5game-pack"
              packageName="Holiday & Primetime Pack"
              plan="single-slate"
              price={14}
              ctaLabel="picks_bottom_holiday_14"
              className="btn btn-primary min-h-11"
            >
              Holiday &amp; Primetime Pack - $14
            </TrackedCheckoutLink>
          ) : null}
          <TrackedCheckoutLink
            href="/packages"
            surface="picks_bottom_bar"
            packageSlug="sunday-full-slate-pack"
            ctaLabel="picks_bottom_packages"
            className="btn btn-primary min-h-11"
          >
            Sunday Slate &amp; Packs ({ACTIVE_PRE_KICKOFF_PROMO_CODE})
          </TrackedCheckoutLink>
          <a
            href={FREE_WAR_ROOM_WHOP_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-ghost min-h-11"
          >
            $0 Free Whop War Room
          </a>
          <Link href="/props" className="btn btn-ghost min-h-11">
            Props and watchlist
          </Link>
          <Link href="/board" className="btn btn-ghost min-h-11">
            The full board
          </Link>
        </section>
      </main>
      <Footer />
    </div>
  );
}