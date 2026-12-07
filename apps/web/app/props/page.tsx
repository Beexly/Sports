import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { SealedTable } from "@/components/week8/sealed-table";
import { CardStaleNotice } from "@/components/week8/card-stale-notice";
import { cardFreshness } from "@/lib/week8/card-freshness";
import { loadActiveSealedSlate, type LoadedSealedSlate } from "@/lib/slate/sealed-slate-store";
import { PUBLIC_RECORD_COUNTS, PUBLIC_RECORD_LINE } from "@/lib/ledger/public-record";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import { PropsSportTabs } from "@/components/props/NbaPropCheatsheet";
import {
  buildNbaPropsPayload,
  redactNbaPropsPayloadForFreeViewer,
} from "@/app/api/props/nba/route";

export const dynamic = "force-dynamic";

const BOUNDED_CACHE_MAX_ENTRIES = 8;
const PROPS_CACHE_TTL_MS = 60_000;
const boundedPropsSlateCache = new Map<
  string,
  { expiresAt: number; payload: LoadedSealedSlate }
>();

async function loadPropsSlateCached(): Promise<LoadedSealedSlate> {
  const now = Date.now();
  const cached = boundedPropsSlateCache.get("active");
  if (cached && cached.expiresAt > now) {
    return cached.payload;
  }

  const [freshPayload] = await Promise.all([loadActiveSealedSlate()]);
  if (boundedPropsSlateCache.size >= BOUNDED_CACHE_MAX_ENTRIES) {
    const oldestKey = boundedPropsSlateCache.keys().next().value;
    if (oldestKey !== undefined) {
      boundedPropsSlateCache.delete(oldestKey);
    }
  }
  boundedPropsSlateCache.set("active", {
    expiresAt: now + PROPS_CACHE_TTL_MS,
    payload: freshPayload,
  });
  return freshPayload;
}

export const metadata: Metadata = {
  title: { absolute: "Player Props | Galaxy Sports Edge" },
  description: `Official settled record ${PUBLIC_RECORD_COUNTS}. Live NFL player props, hit rates, and matchup edges.`,
  alternates: {
    canonical: "/props",
  },
};

export default async function PropsPage(): Promise<JSX.Element> {
  const [{ board: card }, nbaInitialData, entitlements] = await Promise.all([
    loadPropsSlateCached(),
    Promise.resolve(buildNbaPropsPayload()),
    getViewerEntitlements(),
  ]);
  const isUnlockedViewer =
    entitlements.canSeePremiumPicks ||
    entitlements.tier === "PRO" ||
    entitlements.tier === "ELITE";
  const props = card.props.filter((row) => row.publishAllowed && row.decision === "PUBLISH");
  const watch = [
    ...(card.watch?.one_q ?? []),
    ...(card.watch?.kicking ?? []),
    ...(card.watch?.idp ?? []),
    ...(card.watch?.atd ?? []),
  ].filter((row) => row.decision === "ABSTAIN" && row.publishAllowed === false);
  const fresh = cardFreshness(card.generated_at);

  const nflContent = fresh.stale ? (
    <div>
      <p className="text-xs uppercase tracking-[0.16em] text-[#FF4D2E]">Sealed props</p>
      <h1 className="mt-3 font-display text-5xl uppercase sm:text-7xl">Props withheld</h1>
      <div className="mt-10">
        <CardStaleNotice ageDays={fresh.ageDays} generatedAt={fresh.generatedAt} />
      </div>
    </div>
  ) : (
    <div>
      <p className="text-xs uppercase tracking-[0.16em] text-[#FF4D2E]">{PUBLIC_RECORD_LINE}</p>
      <h1 className="mt-3 font-display text-5xl uppercase sm:text-7xl">Sealed props</h1>
      <div className="mt-10">
        {props.length > 0 ? (
          <SealedTable rows={props} freeLimit={isUnlockedViewer ? undefined : 3} />
        ) : (
          <div className="space-y-4 border-y border-[#31353F] py-6">
            <p className="text-sm text-[#C4BFB6]">
              No standalone player prop cleared our public release gate for the active primetime
              window. Pass discipline holds bankroll; Pro members get live PrizePicks &amp;
              Underdog price gaps right now while watchlist triggers and passed markets stay open
              below.
            </p>
            <div className="flex flex-wrap gap-3">
              <a
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg bg-plasma px-5 py-3 text-sm font-semibold text-plasma-ink transition hover:bg-plasma-glow"
              >
                Start Pro Founding ($39/mo) -&gt;
              </a>
              <a
                href="/ev"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-eclipse px-5 py-3 text-sm font-semibold text-ion-white transition hover:border-signal"
              >
                Open Live Price Gaps (/ev)
              </a>
              <a
                href="/pricing"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-obsidian px-5 py-3 text-sm font-semibold text-ion-1 transition hover:border-ion-white hover:text-ion-white"
              >
                View All Plans (/pricing)
              </a>
            </div>
          </div>
        )}
      </div>
      <h2 className="mt-16 font-display text-4xl uppercase">360-degree watchlist</h2>
      <p className="mt-3 max-w-2xl text-[#C4BFB6]">
        Bet only at or better than the trigger. These are monitored watchlist candidates, not released official plays.
      </p>
      <div className="mt-6">
        <SealedTable rows={watch} watch />
      </div>
      <h2 className="mt-16 font-display text-4xl uppercase">Pass - do not bet</h2>
      <div className="mt-6">
        <SealedTable rows={card.passes} />
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-[#08090C] text-[#EDE8E0]">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-16 sm:px-8">
        <PropsSportTabs
          nflContent={nflContent}
          nbaInitialData={
            isUnlockedViewer
              ? nbaInitialData
              : redactNbaPropsPayloadForFreeViewer(nbaInitialData)
          }
        />
      </main>
      <Footer />
    </div>
  );
}
