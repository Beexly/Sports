import type { Metadata } from "next";
import Link from "next/link";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import { FantasyShell } from "@/components/fantasy/fantasy-shell";
import {
  DfsCommandCenter,
  type GameOddsMeta,
  type SlateMeta,
} from "@/components/fantasy/dfs-command-center";
import type { DfsCommandPlayer } from "@/components/fantasy/dfs-pool-grid";
import {
  selectDfsMidTierPreview,
  type DfsPreviewCandidate,
  type DfsPreviewEntry,
} from "@/lib/fantasy/dfs-preview";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { getViewerEntitlements } from "@/lib/pricing/tier-access";
import { LIVE_PACKAGE_CATALOG, getPackageBySlug } from "@/lib/packages/catalog";
import { applyStorefrontPackCopy } from "@/lib/packages/slate-aware-copy";
import {
  formatWindowSlotLabel,
  getActiveUpcomingWriteups,
  getRedactedTeasersForWindowSlot,
  sanitizePlainFootballText,
} from "@/lib/writeups/coach-writeup-engine";
import { upcomingOnly } from "@/components/packages/storefront-order";
import { PaywallRevealCard } from "@/components/packages/paywall-reveal-card";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "DFS Command Center & Sim Lineup Builder | Galaxy Sports Edge" },
  description:
    "Live NFL DraftKings player pool, game-script simulation optimizer, lineup repair doctor, and tournament stack blueprints.",
  alternates: { canonical: "/fantasy/dfs" },
  robots: { index: false, follow: true },
  openGraph: {
    title: "DFS Command Center & Sim Lineup Builder | Galaxy Sports Edge",
    description:
      "Live NFL DraftKings player pool, game-script simulation optimizer, lineup repair doctor, and tournament stack blueprints.",
    url: "https://www.galaxysportsedge.com/fantasy/dfs",
    siteName: "Galaxy Sports Edge",
    type: "website",
  },
};

export default async function DfsSuitePage() {
  const viewer = await getViewerEntitlements().catch(() => ({
    canUseFantasyFull: false,
  }));

  const week = activeDkPoolData.week ?? 13;
  const season = activeDkPoolData.season ?? 2026;
  const mainSlate = activeDkPoolData.slates.find((s) => s.draftGroupId === 157298);
  const slateGamesCount = mainSlate?.gameCount ?? activeDkPoolData.games.length;
  const allPoolPlayers = activeDkPoolData.players as unknown as readonly DfsCommandPlayer[];
  const activePoolCount = allPoolPlayers.filter(
    (p) => p.salary > 0 && ["S", "Q"].includes(p.status),
  ).length;
  const mainClassicCandidates: DfsPreviewCandidate[] = allPoolPlayers
    .filter((p) => p.slateIds.includes(157298))
    .map((p) => ({
      id: p.id,
      name: p.name,
      pos: p.pos,
      team: p.team,
      opp: p.opp,
      salary: p.draftableByDg?.["157298"]?.salary ?? p.salary,
      proj: p.proj,
      status: p.status,
      floor: p.floor,
      ceiling: p.ceiling,
      projOwn: p.projOwn,
    }));
  const midTierPreview: DfsPreviewEntry<DfsPreviewCandidate>[] = selectDfsMidTierPreview(
    mainClassicCandidates,
    4,
  );
  const slatesForViewer = viewer.canUseFantasyFull
    ? (activeDkPoolData.slates as unknown as readonly SlateMeta[])
    : [];
  const gamesForViewer = viewer.canUseFantasyFull
    ? (activeDkPoolData.games as unknown as readonly GameOddsMeta[])
    : [];
  const fullPoolForViewer = viewer.canUseFantasyFull ? allPoolPlayers : [];

  const slateLabel = `NFL Week ${week} | ${slateGamesCount} Main Classic games | ${activeDkPoolData.slates.length} DraftKings slates`;
  const note = `${slateLabel}. DraftKings (Live) salaries and Custom CSV Import run from bundled Week ${week} snapshots with zero overnight database wakeups. Modeled field ownership uses calibrated salary/value bands.`;

  const upcomingPreviews = upcomingOnly(getActiveUpcomingWriteups()).filter(
    (w) => w.windowSlot !== "TNF" && !/^\s*JAX\s*@\s*BAL\s*$/i.test(w.matchup),
  );

  const dfsPackage =
    applyStorefrontPackCopy([
      getPackageBySlug("week8-all-access") ?? LIVE_PACKAGE_CATALOG[4]!,
    ])[0]!;
  const standaloneDfsPackage = applyStorefrontPackCopy([
    LIVE_PACKAGE_CATALOG.find((p) => p.slug === "redzone-dfs-pro-pack") ??
      getPackageBySlug("sgp-correlation-basket") ??
      LIVE_PACKAGE_CATALOG[2]!,
  ])[0]!;
  const expandedSunMonDfsPackageRaw = getPackageBySlug("week8-sun-mon-dfs-expanded-pack");
  const expandedSunMonDfsPackage = expandedSunMonDfsPackageRaw
    ? applyStorefrontPackCopy([expandedSunMonDfsPackageRaw])[0]!
    : null;

  return (
    <FantasyShell
      eyebrow="Galaxy Sports Edge - DraftKings DFS Command Center"
      accent="plasma"
      projectionsBadge={false}
      title={
        <>
          DraftKings DFS{" "}
          <span className="gse-editorial" style={{ fontSize: "1.08em" }}>
            Sim Workbench &amp; Pool.
          </span>
        </>
      }
      intro="Live Week 13 DraftKings Classic and Showdown slates, correlated multi-lineup simulation, formula-safe CSV export, and instant pre-kickoff lineup repair."
      note={note}
      wide
    >
      <div className="mb-6">
        <NflAnalyticsTabs activeHref="/fantasy/dfs" />
      </div>
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
            Member Slate Packs · {activePoolCount} Active Priced Players
          </p>
          <p className="mt-1 text-sm font-semibold text-ion-white">
            Ready for the full Week {week} member card and 150-lineup sim portfolios?
          </p>
        </div>
        <TrackedCheckoutLink
          href="/packages?utm_source=site-dfs&utm_medium=internal&utm_campaign=sticky-upsell"
          surface="dfs_sticky_banner"
          packageSlug="sunday-full-slate-pack"
          packageName="Sunday Credit-Back Slate"
          plan="credit-back"
          price={39}
          ctaLabel="dfs_sticky_packages_cta"
          className="inline-flex min-h-11 items-center justify-center bg-plasma px-5 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-plasma-ink transition-opacity hover:opacity-90"
        >
          Explore Member Packs -&gt;
        </TrackedCheckoutLink>
      </div>

      {/* -- PRIMARY SURFACE: INTERACTIVE DFS COMMAND CENTER & SIM WORKBENCH -- */}
      <DfsCommandCenter
        canUseFullPortfolio={viewer.canUseFantasyFull}
        season={season}
        week={week}
        generatedUtc={activeDkPoolData.generatedUtc}
        slates={slatesForViewer}
        games={gamesForViewer}
        midTierPreview={midTierPreview}
        fullPoolPlayers={fullPoolForViewer}
      />

      {/* -- SECTION 1: HOW WE BUILD DFS LINEUPS -- */}
      <section
        id="dfs-methodology-writeup"
        data-testid="dfs-writeup-dossier"
        className="surface-card mb-8 border border-mineral bg-eclipse p-6 sm:p-8"
      >
        <div className="border-b border-mineral pb-5">
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            How We Build Rosters | Film &amp; Trench Matchups -&gt; Target Roles -&gt; Salary Cap Last
          </p>
          <h2 className="mt-2 font-display text-2xl font-semibold text-ion-white sm:text-3xl">
            How We Break Down the Slate for Cash Games &amp; Tournaments
          </h2>
          <p className="mt-2 max-w-4xl text-sm leading-6 text-ion-1">
            Every week we grade how coordinators called the previous game, how injuries change the offensive line and target tree, and which matchups set up for back-and-forth scoring before comparing against DraftKings salaries.
          </p>
        </div>

        <div className="mt-6 grid gap-5 md:grid-cols-2 lg:grid-cols-4">
          <div className="border border-mineral/70 bg-carbon p-5">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-plasma">STEP 01</span>
              <span className="text-ion-2">TRENCHES &amp; COVERAGE</span>
            </div>
            <h3 className="mt-2 font-semibold text-ion-white">
              Offensive Line Protection &amp; Secondary Matchups
            </h3>
            <p className="mt-2 text-xs leading-5 text-ion-1">
              Before looking at a single salary, we look at which quarterbacks will have a clean pocket and which secondaries are missing starters on the outside or over the middle.
            </p>
          </div>

          <div className="border border-mineral/70 bg-carbon p-5">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-plasma">STEP 02</span>
              <span className="text-ion-2">PACE &amp; TARGET ROLES</span>
            </div>
            <h3 className="mt-2 font-semibold text-ion-white">
              Tempo, Injury Replacements &amp; Red-Zone Usage
            </h3>
            <p className="mt-2 text-xs leading-5 text-ion-1">
              When a starting receiver, tight end, or lineman is ruled out, targets and carries condense fast. We track who stays on the field in two-minute drills and inside the ten-yard line.
            </p>
          </div>

          <div className="border border-mineral/70 bg-carbon p-5">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-plasma">STEP 03</span>
              <span className="text-ion-2">GAME ENVIRONMENTS</span>
            </div>
            <h3 className="mt-2 font-semibold text-ion-white">
              Stacking Games That Push the Pace
            </h3>
            <p className="mt-2 text-xs leading-5 text-ion-1">
              Tournament-winning lineups come from games where both offenses push each other to keep throwing in the fourth quarter, lifting the quarterback, his top two pass-catchers, and an opposing bring-back.
            </p>
          </div>

          <div className="border border-mineral/70 bg-carbon p-5">
            <div className="flex items-center justify-between font-mono text-xs">
              <span className="text-plasma">STEP 04</span>
              <span className="text-ion-2">SALARY &amp; OWNERSHIP LAST</span>
            </div>
            <h3 className="mt-2 font-semibold text-ion-white">
              Cash Cores, Showdown Captains &amp; Tournament Stacks
            </h3>
            <p className="mt-2 text-xs leading-5 text-ion-1">
              Only at the end do we compare our football reads against the salary cap to build steady cash-game cores, Showdown Captain picks, and tournament stacks.
            </p>
          </div>
        </div>
      </section>

      {/* -- SECTION 2: GAME-BY-GAME DFS ENVIRONMENT PREVIEWS (FREE STORYLINES ONLY) -- */}
      <section className="surface-card mb-8 border border-mineral bg-eclipse p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-mineral pb-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
              Game-by-Game Matchup &amp; Pace Preview (Free)
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-ion-white">
              {upcomingPreviews.length > 0
                ? "Every Slate Game Previewed: Tempo, Trench Notes & Stack Setup"
                : "Slate Previews Publish After the Availability Check"}
            </h2>
          </div>
          <span className="border border-plasma/40 bg-plasma/10 px-3 py-1 font-mono text-xs text-plasma">
            Official Picks &amp; Full Lineups Locked in Packs Below
          </span>
        </div>

        <div className="mt-6 space-y-6">
          {upcomingPreviews.length === 0 && (
            <div className="border border-mineral/70 bg-carbon p-5 sm:p-6">
              <p className="font-mono text-[10px] uppercase tracking-wider text-plasma">
                No upcoming slate previews rendered
              </p>
              <p className="mt-2 text-sm leading-6 text-ion-1">
                Every fixture on the last published preview board has kicked off, so
                those boards are retired instead of being shown as current. The next
                game-by-game preview publishes once the upcoming card clears the
                pre-kickoff injury and availability check.
              </p>
              <p className="mt-3 text-sm leading-6 text-ion-1">
                The live schedule and the recorded finals are always public on{" "}
                <Link href="/matchups" className="text-plasma underline decoration-plasma/40 underline-offset-2 hover:text-ion-white">
                  /matchups
                </Link>
                .
              </p>
            </div>
          )}
          {upcomingPreviews.map((w) => (
            <div key={w.id} className="border border-mineral/70 bg-carbon p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-mineral/50 pb-3">
                <div>
                  <span className="font-mono text-[10px] uppercase tracking-wider text-plasma">
                    {formatWindowSlotLabel(w.windowSlot, w.matchup, w.kickoff)}
                  </span>
                  <h3 className="mt-0.5 font-display text-xl font-semibold text-ion-white">
                    {w.matchup}
                  </h3>
                </div>
                <div className="flex flex-wrap items-center gap-2 font-mono text-xs">
                  <span className="border border-mineral bg-eclipse px-2.5 py-1 text-ion-1">
                    Pace: <strong className="text-ion-white">{w.paceOfPlay.neutralSecPerSnap}s / snap</strong>
                  </span>
                  <span className="border border-plasma/40 bg-plasma/10 px-2.5 py-1 text-plasma">
                    [LOCKED] Official Spread, Total &amp; DFS Stack Locked
                  </span>
                </div>
              </div>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
                    Pace &amp; Clock Control
                  </div>
                  <p className="mt-1 text-xs leading-5 text-ion-1">
                    {sanitizePlainFootballText(w.paceOfPlay.notes)}
                  </p>
                </div>
                <div>
                  <div className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
                    Line of Scrimmage &amp; Matchup Storyline
                  </div>
                  <p className="mt-1 text-xs leading-5 text-ion-1">
                    {sanitizePlainFootballText(w.schemeMatchup.coverageShell)}
                  </p>
                </div>
              </div>
              <div className="mt-4 border-t border-mineral/40 pt-3 font-mono text-xs text-plasma">
                [LOCKED] Showdown Captain Picks, Cash Core, Tournament Stack &amp; Official Game Calls Unlock Below
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* -- SECTION 3: IN-PLACE PAYWALL REVEAL CARDS FOR DFS & ALL-ACCESS PACKS -- */}
      <section className="mb-8">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
              Instant On-Screen Unlock | Cash Cores, Showdown Captains &amp; Tournament Stacks
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-ion-white">
              Unlock Full DFS Lineup Cores &amp; Official Game Picks
            </h2>
          </div>
          <Link href="/packages" className="font-mono text-xs text-orbital-cyan underline">
            View All Football Packs -&gt;
          </Link>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          <PaywallRevealCard
            pkg={dfsPackage}
            teasers={getRedactedTeasersForWindowSlot(dfsPackage.windowSlot)}
          />
          <PaywallRevealCard
            pkg={standaloneDfsPackage}
            teasers={getRedactedTeasersForWindowSlot(standaloneDfsPackage.windowSlot)}
          />
          {expandedSunMonDfsPackage && (
            <div className="lg:col-span-2">
              <PaywallRevealCard
                pkg={expandedSunMonDfsPackage}
                teasers={getRedactedTeasersForWindowSlot(expandedSunMonDfsPackage.windowSlot)}
              />
            </div>
          )}
        </div>
      </section>
    </FantasyShell>
  );
}
