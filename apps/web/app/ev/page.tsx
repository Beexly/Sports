import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { SharpHoldComparisonPanel } from "@/components/intel/SharpHoldComparisonPanel";
import { PropsHitRateBoard } from "@/components/ev/props-hit-rate-board";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";
import { OfferEmailCaptureBar } from "@/components/conversion/offer-email-capture-bar";
import { loadEvBoard } from "@/app/api/ev/route";
import { getStage5GateStatus } from "@/lib/packages/stage5-gate";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import { getSportBadgeClass, getSportDotClass, getSportTabClass } from "@/lib/ui/sport-colors";
import rawPropsSnapshot from "@/lib/nfl-analytics/props-hit-rates-snapshot.json";
import {
  FREE_PROPS_PREVIEW_LIMIT,
  buildPropsHitRateSnapshotForViewer,
  selectUniquePlayerProps,
} from "@/lib/nfl-analytics/props-preview";
import type { PropsHitRatesSnapshot } from "@/lib/nfl-analytics/types";

export const dynamic = "force-dynamic";
export const revalidate = 0;

export const metadata: Metadata = {
  title: { absolute: "Live Price Gaps | Galaxy Sports Edge" },
  description:
    "Compare live PrizePicks and Underdog lines across NFL, NBA, NHL, and CFB against sharper sportsbooks to spot real price gaps fast.",
  alternates: { canonical: "/ev" },
  openGraph: {
    title: "Live Price Gaps | Galaxy Sports Edge",
    description:
      "Top 3 live PrizePicks vs Underdog price gaps always open free across NFL, NBA, NHL, and CFB.",
    url: "https://www.galaxysportsedge.com/ev",
    siteName: "Galaxy Sports Edge",
    type: "website",
    images: [
      {
        url: "https://www.galaxysportsedge.com/api/og?page=ev&v=20261203-w13",
        width: 1200,
        height: 630,
        alt: "Galaxy Sports Edge Live Price Gaps",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Live Price Gaps | Galaxy Sports Edge",
    description:
      "Spot live PrizePicks vs Underdog half-point gaps free in the top 3 preview on /ev.",
    images: ["https://www.galaxysportsedge.com/api/og?page=ev&v=20261203-w13"],
  },
};

export default async function EvScannerPage({
  searchParams,
}: {
  searchParams: { sport?: string; book?: string };
}): Promise<JSX.Element> {
  const [board, viewer, gate] = await Promise.all([
    loadEvBoard(),
    getViewerEntitlements(),
    getStage5GateStatus(),
  ]);
  const isPro = Boolean(viewer.canSeePremiumPicks || viewer.canUseFantasyFull);

  const sportFilter = (searchParams.sport || "ALL").toUpperCase();
  const bookFilter = (searchParams.book || "ALL").toLowerCase();

  const matching = board.edges.filter((e) => {
    const okSport = sportFilter === "ALL" || e.sport.toUpperCase() === sportFilter;
    const okBook = bookFilter === "all" || e.book.toLowerCase() === bookFilter;
    return okSport && okBook;
  });

  const matchingSlips = board.correlated_slips.filter((s) => {
    const okSport = sportFilter === "ALL" || s.sport.toUpperCase() === sportFilter;
    const okBook = bookFilter === "all" || s.book.toLowerCase() === bookFilter;
    return okSport && okBook;
  });

  const visibleEdges = isPro
    ? matching
    : selectUniquePlayerProps(matching, (e) => e.player_name, FREE_PROPS_PREVIEW_LIMIT);
  const hiddenCount = Math.max(0, matching.length - visibleEdges.length);
  const propsBoardView = buildPropsHitRateSnapshotForViewer(
    rawPropsSnapshot as PropsHitRatesSnapshot,
    isPro,
  );

  return (
    <div className="min-h-screen bg-[#08090C] text-[#EDE8E0]">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-8">
        <header className="border-b border-[#252833] pb-6">
          <p className="font-mono text-[13px] uppercase tracking-[0.18em] text-[#FF4D2E]">
            Galaxy Sports Edge - Live Price Gaps
          </p>
          <h1 className="mt-3 font-display text-4xl uppercase tracking-tight text-white sm:text-5xl">
            Live Price Gaps
          </h1>
          <p className="mt-3 max-w-3xl text-sm leading-6 text-[#C4BFB6]">
            We compare PrizePicks and Underdog player lines against sharper sportsbooks across NFL,
            NBA, NHL, and CFB so you can see where a number is still soft. The top 3 gaps are
            always open free; Pro unlocks all{" "}
            <strong className="text-white">{board.counts?.total_edges ?? matching.length}</strong>{" "}
            live gaps and connected 2-pick pairings.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-2 font-mono text-[13px]">
            {(["ALL", "NFL", "NBA", "NHL", "CFB"] as const).map((sp) => {
              const isActive = sportFilter === sp;
              return (
                <Link
                  key={sp}
                  href={sp === "ALL" ? "/ev" : `/ev?sport=${sp}`}
                  className={`inline-flex min-h-[44px] items-center gap-2 rounded-md border px-4 text-[13px] font-semibold uppercase tracking-wider transition-[background-color,border-color,color] duration-150 ${getSportTabClass(sp, isActive)}`}
                >
                  <span
                    aria-hidden="true"
                    className={`h-2 w-2 rounded-full ${getSportDotClass(sp, isActive)}`}
                  />
                  <span>
                    {sp}{" "}
                    {sp !== "ALL"
                      ? `(${board.counts?.by_sport?.[sp] ?? 0})`
                      : `(${board.counts?.total_edges ?? matching.length})`}
                  </span>
                </Link>
              );
            })}
          </div>
          <div className="mt-5">
            <NflAnalyticsTabs activeHref="/ev" />
          </div>
        </header>

        <section className="mt-8">
          {visibleEdges.length === 0 ? (
            <div className="border border-[#252833] bg-[#0E1015] p-8 text-center text-sm text-[#C4BFB6]">
              No live soft-book discrepancies cleared the minimum threshold for {sportFilter} right now. Check back ahead of kickoff/tipoff.
            </div>
          ) : (
            <div className="overflow-x-auto border border-[#252833] bg-[#0E1015]">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-[#252833] bg-[#12141C] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
                  <tr>
                    <th className="px-4 py-3">Sport</th>
                    <th className="px-4 py-3">Player</th>
                    <th className="px-4 py-3">Market</th>
                    <th className="px-4 py-3">Play On</th>
                    <th className="px-4 py-3">Line vs Market</th>
                    <th className="px-4 py-3">Score</th>
                    <th className="px-4 py-3">Edge</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#252833]">
                  {visibleEdges.map((row) => {
                    const ev5 = Number(row.ev_5flex_pct ?? 0);
                    return (
                      <tr key={row.id} className="hover:bg-[#12141C]/60">
                        <td className="px-4 py-3">
                          <span
                            className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wider ${getSportBadgeClass(row.sport)}`}
                          >
                            {row.sport}
                          </span>
                        </td>
                        <td className="px-4 py-3">
                          <div className="font-semibold text-white">{row.player_name}</div>
                          <div className="text-[11px] text-[#8F8A82]">{row.team || "-"}</div>
                        </td>
                        <td className="px-4 py-3 text-[#C4BFB6]">{row.stat_display}</td>
                        <td className="px-4 py-3">
                          <span className="inline-block border border-[#FF4D2E]/50 bg-[#FF4D2E]/10 px-2 py-0.5 font-mono font-semibold text-white">
                            {row.book} | {row.direction} {row.soft_line}
                          </span>
                        </td>
                        <td className="px-4 py-3 font-mono text-[#C4BFB6]">
                          {row.soft_line} vs {row.sharp_line}{" "}
                          <span className="text-[#8F8A82]">({row.compare_book || "Sharp"})</span>
                        </td>
                        <td className="px-4 py-3 font-mono font-semibold text-white">
                          {row.conviction_score}/100
                        </td>
                        <td
                          className={`px-4 py-3 font-mono font-semibold ${
                            ev5 >= 0 ? "text-verify" : "text-[#C4BFB6]"
                          }`}
                        >
                          {ev5 >= 0 ? "+" : ""}
                          {ev5.toFixed(1)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}

          {!isPro && hiddenCount > 0 && (
            <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border border-[#FF4D2E]/60 bg-[#12141C] p-6">
              <div>
                <p className="font-mono text-[13px] uppercase tracking-[0.16em] text-[#FF4D2E]">
                  {hiddenCount} more live +EV edges waiting
                </p>
                <h2 className="mt-1 font-display text-2xl text-white">
                  Unlock the full real-time Multi-Sport +EV Board &amp; Pick&apos;em Slip Builder
                </h2>
                <p className="mt-1 text-[13px] text-[#C4BFB6]">
                  Included with GSE Pro ($39/mo) alongside Galaxy Picks and DraftKings DFS. Code
                  SHARP20 takes 20% off Pro ($31.20/mo).
                </p>
              </div>
              <div className="flex w-full flex-wrap gap-2 sm:w-auto">
                <a
                  href="https://whop.com/checkout/plan_vrJX4trKVp9Qs"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-[#252833] px-4 text-[13px] font-semibold uppercase tracking-wider text-[#C4BFB6] transition-colors hover:border-[#FF4D2E] hover:text-white sm:w-auto"
                >
                  Start Free - $0 War Room
                </a>
                {gate.checkoutEnabled ? (
                  <Link
                    href="/packages"
                    className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-[#FF4D2E] px-4 text-[13px] font-bold uppercase tracking-wider text-white transition-colors hover:bg-[#FF4D2E]/20 sm:w-auto"
                  >
                    Try Weekend - Slate Packs $29-$39
                  </Link>
                ) : (
                  <>
                    <TrackedCheckoutLink
                      href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
                      surface="ev_scanner"
                      packageSlug="season-membership"
                      packageName="GSE Pro Rest-of-Season Pass"
                      plan="rest-of-season"
                      price={149}
                      ctaLabel="ev_rest_of_season_149"
                      className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-[#FF4D2E] px-4 text-[13px] font-bold uppercase tracking-wider text-white transition-colors hover:bg-[#FF4D2E]/20 sm:w-auto"
                    >
                      Rest-of-Season Pass - $149
                    </TrackedCheckoutLink>
                    <Link
                      href="/pricing"
                      className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-[#252833] px-4 text-[13px] font-semibold uppercase tracking-wider text-[#C4BFB6] transition-colors hover:border-[#FF4D2E] hover:text-white sm:w-auto"
                    >
                      Compare Plans
                    </Link>
                  </>
                )}
                <TrackedCheckoutLink
                  href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                  surface="ev_scanner"
                  packageSlug="season-membership"
                  packageName="GSE Pro Founding Monthly"
                  plan="founding-monthly"
                  price={39}
                  ctaLabel="ev_pro_monthly_39"
                  className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md bg-[#FF4D2E] px-5 text-[13px] font-bold uppercase tracking-wider text-[#1A0703] transition-colors hover:bg-[#FF7A5C] sm:w-auto"
                >
                  Unlock All {matching.length} Live Edges - GSE Pro $39/mo -&gt;
                </TrackedCheckoutLink>
              </div>
            </div>
          )}

          {!isPro && <OfferEmailCaptureBar surface="ev_scanner" className="mt-6" />}
        </section>

        <section className="mt-10 border-t border-[#252833] pt-8">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="font-mono text-[13px] uppercase tracking-[0.16em] text-[#FF4D2E]">
                Same-Game Stack Pairings | Positive Line Synergy
              </p>
              <h2 className="mt-2 font-display text-3xl uppercase tracking-tight text-white">
                Same-Team Correlated Pick&apos;em Stacks
              </h2>
            </div>
            <Link
              href="/codex/05"
              className="inline-flex min-h-[44px] items-center font-mono text-[13px] uppercase tracking-wider text-[#C4BFB6] hover:text-white"
            >
              How Stack Pairing Works -&gt;
            </Link>
          </div>

          {isPro ? (
            matchingSlips.length === 0 ? (
              <div className="mt-5 border border-[#252833] bg-[#0E1015] p-6 text-sm text-[#C4BFB6]">
                No qualifying same-team correlated stacks passed the {sportFilter} threshold right now.
              </div>
            ) : (
              <div className="mt-5 grid gap-4 md:grid-cols-2">
                {matchingSlips.map((slip) => (
                  <article
                    key={`${slip.sport}-${slip.team}-${slip.book}-${slip.legs.join("|")}`}
                    className="border border-[#252833] bg-[#0E1015] p-5"
                  >
                    <div className="flex items-center justify-between font-mono text-xs">
                      <span className="inline-flex items-center gap-2 font-semibold text-ion-white">
                        <span
                          className={`inline-flex items-center rounded border px-2 py-0.5 text-[11px] uppercase tracking-wider ${getSportBadgeClass(slip.sport)}`}
                        >
                          {slip.sport}
                        </span>
                        <span>
                          {slip.team} | {slip.book}
                        </span>
                      </span>
                      <span className="text-verify">
                        Synergy +{slip.correlation_rho.toFixed(2)} | Score {slip.combined_ev_score.toFixed(2)}
                      </span>
                    </div>
                    <ul className="mt-3 space-y-1.5 font-mono text-xs text-white">
                      {slip.legs.map((leg) => (
                        <li key={leg} className="border-l-2 border-[#FF4D2E] pl-3">
                          {leg}
                        </li>
                      ))}
                    </ul>
                  </article>
                ))}
              </div>
            )
          ) : (
            <div className="mt-5 flex flex-wrap items-center justify-between gap-4 border border-[#252833] bg-[#12141C] p-6">
              <div>
                <p className="font-mono text-[13px] uppercase tracking-[0.16em] text-verify">
                  {matchingSlips.length} live same-team correlated stacks detected
                </p>
                <p className="mt-1 max-w-2xl text-[13px] text-[#C4BFB6]">
                  Positive same-team prop pairings (QB passing + WR receiving yards/receptions, NBA points + assists) are sealed for Pro members.
                </p>
              </div>
              <div className="flex w-full flex-wrap gap-3 sm:w-auto">
                <Link
                  href="/codex/05"
                  className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md border border-[#252833] px-4 text-[13px] font-semibold uppercase tracking-wider text-[#EDE8E0] transition-colors hover:border-[#FF4D2E] sm:w-auto"
                >
                  How Stack Pairing Works
                </Link>
                <Link
                  href="/pricing"
                  className="inline-flex min-h-[48px] w-full items-center justify-center rounded-md bg-[#FF4D2E] px-5 text-[13px] font-bold uppercase tracking-wider text-[#1A0703] transition-colors hover:bg-[#FF7A5C] sm:w-auto"
                >
                  Unlock Pro Stacks - $39/mo -&gt;
                </Link>
              </div>
            </div>
          )}
        </section>

        <PropsHitRateBoard
          snapshot={propsBoardView.snapshot}
          isPaidMember={propsBoardView.isPaidMember}
          totalPropCount={propsBoardView.totalPropCount}
          hiddenPropCount={propsBoardView.hiddenPropCount}
        />

        <SharpHoldComparisonPanel sport={sportFilter} />
      </main>
      <Footer />
    </div>
  );
}
