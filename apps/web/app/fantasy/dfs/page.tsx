import type { Metadata } from "next";
import Link from "next/link";
import { FantasyShell } from "@/components/fantasy/fantasy-shell";
import { loadDfsSalaries } from "@/lib/dfs/salaries";
import { loadCurrentDfsSlate } from "@/lib/fantasy/dfs-current-slate";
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
import { LineupDoctorPanel } from "@/components/fantasy/lineup-doctor-panel";
import { TrackedCheckoutLink } from "@/components/analytics/tracked-checkout-link";

export const metadata: Metadata = {
  title: { absolute: "DFS Slate Breakdown & Lineup Builder | Galaxy Sports Edge" },
  description:
    "Plain-English NFL DFS game-environment breakdowns, target volume notes, cash cores, and tournament stack blueprints.",
  alternates: { canonical: "/fantasy/dfs" },
  robots: { index: false, follow: true },
  openGraph: {
    title: "DFS Slate Breakdown & Lineup Builder | Galaxy Sports Edge",
    description:
      "Plain-English NFL DFS game-environment breakdowns, target volume notes, cash cores, and tournament stack blueprints.",
    url: "https://www.galaxysportsedge.com/fantasy/dfs",
    siteName: "Galaxy Sports Edge",
    type: "website",
  },
};

export default async function DfsSuitePage() {
  const [dfs, viewer, slate] = await Promise.all([
    loadDfsSalaries().catch(() => null),
    getViewerEntitlements(),
    loadCurrentDfsSlate().catch(() => null),
  ]);
  const feedConnected = dfs !== null && dfs.status === "live" && dfs.rows.length > 0;
  const salaryIsReal = feedConnected && viewer.canUseFantasyFull;
  const feedDown = dfs === null || dfs.status !== "live" || dfs.rows.length === 0;

  const engineRows = slate?.players ?? [];
  const topRows = salaryIsReal && dfs
    ? dfs.rows.slice(0, 24).map((r) => ({
        name: r.name,
        team: r.team,
        position: r.position,
        salary: r.salary as number | null,
      }))
    : engineRows.slice(0, 24).map((p) => ({
        name: p.name,
        team: p.team || "n/a",
        position: p.pos,
        salary: p.salary > 0 ? p.salary : null,
      }));

  const boardCount = salaryIsReal && dfs ? dfs.rows.length : engineRows.length;
  const slateLabel = slate
    ? `NFL | ${slate.slateGames} game${slate.slateGames === 1 ? "" : "s"} in the window | measured through Week ${slate.measuredThroughWeek}`
    : "Weekly NFL DFS Slate Active";
  const measuredCopy = slate && engineRows.length > 0
    ? `${slateLabel}. Lineup builds start with offensive and defensive line matchups, injury reports, and target roles before comparing against salaries last.`
    : "Our plain-English game-environment breakdowns and DFS lineup packs below cover every game on the slate.";
  const note = salaryIsReal
    ? `Licensed DFS salaries are live. ${measuredCopy}`
    : feedDown
      ? `No licensed salary feed is connected. Role shares and slate projections are active below with availability verified ahead of kickoff. ${measuredCopy}`
      : `DFS salary board pricing is gated to active Fantasy, Pro, and DFS Pack members. ${measuredCopy}`;

  // Staleness law: fixtures that have already kicked off never render as a live
  // preview. Exclude only the historical JAX @ BAL TNF fixture while keeping
  // active Week 12 games like TEN @ JAX and BAL @ HOU.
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
  // Sibling-lane fix (2026-11-28): the two cards above went through
  // applyStorefrontPackCopy and this one did not, so on a Saturday afternoon
  // /fantasy/dfs still sold "RedZone Expanded Week 12 DFS Pack (Black Friday
  // Showdown + Sunday Optimal)" - a DEN @ PIT deliverable for a game that
  // finished Friday - while the card directly above it said Black Friday "has
  // kicked off and is no longer covered". One resolver, three cards.
  const expandedSunMonDfsPackageRaw = getPackageBySlug("week8-sun-mon-dfs-expanded-pack");
  const expandedSunMonDfsPackage = expandedSunMonDfsPackageRaw
    ? applyStorefrontPackCopy([expandedSunMonDfsPackageRaw])[0]!
    : null;

  return (
    <FantasyShell
      eyebrow="Daily Fantasy Football | DraftKings Lineups"
      accent="cyan"
      projectionsBadge={false}
      title={
        <>
          NFL DFS Slate Portfolio:{" "}
          <span className="gse-editorial" style={{ fontSize: "1.08em" }}>
            DraftKings ($50K) Cash &amp; GPP Lineups.
          </span>
        </>
      }
      intro="Built from film study, offensive and defensive line matchups, verified active rosters, and how each game script actually plays out on the field before comparing against DraftKings salaries."
      note={note}
      wide
    >
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4 border border-mineral bg-eclipse px-5 py-4">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
            Member Slate Packs
          </p>
          <p className="mt-1 text-sm font-semibold text-ion-white">
            Ready for the full Week 13 member card?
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

      <LineupDoctorPanel canSeeRepairs={viewer.canUseFantasyFull} />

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

      {/* -- SECTION 2B: TOURNAMENT PORTFOLIO BUILDER (PLAIN-ENGLISH SUMMARY) -- */}
      <section className="surface-card mb-8 border border-mineral bg-eclipse p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-mineral pb-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
              Multi-Lineup Construction &amp; Overlap Control
            </p>
            <h2 className="mt-1 font-display text-2xl font-semibold text-ion-white">
              Tournament Portfolio Builder
            </h2>
            <p className="mt-1 text-sm text-ion-2">
              Build balanced sets of distinct rosters with quarterback-receiver pairings, automatic inactive filtering, and lower field overlap for multi-entry contests.
            </p>
          </div>
          <span className="border border-orbital-cyan/40 bg-orbital-cyan/10 px-3 py-1 font-mono text-xs text-orbital-cyan">
            {viewer.canUseFantasyFull ? "Member Portfolio Active" : "Member Preview"}
          </span>
        </div>

        <div className="mt-6 grid gap-4 md:grid-cols-3">
          <div className="border border-mineral/70 bg-carbon p-4">
            <div className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
              Automatic Slate Hygiene
            </div>
            <p className="mt-1.5 text-xs leading-5 text-ion-1">
              Byes, inactive starters, and wrong-window kickoffs are removed before a single roster slot is filled so dead salary never sneaks into your entries.
            </p>
          </div>
          <div className="border border-mineral/70 bg-carbon p-4">
            <div className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
              Unique Lineup Cores
            </div>
            <p className="mt-1.5 text-xs leading-5 text-ion-1">
              Each extra roster enforces an overlap ceiling and favors under-rostered bring-back pairings so your tournament entries do not split payouts with the crowd.
            </p>
          </div>
          <div className="border border-mineral/70 bg-carbon p-4">
            <div className="font-mono text-[10px] uppercase tracking-wider text-orbital-cyan">
              Full Roster Access
            </div>
            <p className="mt-1.5 text-xs leading-5 text-ion-1">
              {viewer.canUseFantasyFull
                ? "Your active member pass unlocks multi-lineup Classic and Showdown exports through /api/fantasy/dfs-v2 and the Lineup Doctor above."
                : "Unlock a Fantasy / DFS Pass below to reveal complete 9-player Classic stacks, Showdown Captain cores, and portfolio exports."}
            </p>
          </div>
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

      {/* -- SECTION 4: ENTITLEMENT-GATED SALARY & PLAYER POOL LEDGER -- */}
      <section id="salary-board" className="surface-card p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="font-display text-xl font-semibold text-ion-white">
            Player Pool &amp; Salary Board Status
          </h2>
          <span className="font-mono text-[10px] uppercase tracking-widest text-orbital-cyan">
            {salaryIsReal
              ? `Licensed DFS feed | ${boardCount} priced rows`
              : `${boardCount} active players | salaries gated`}
          </span>
        </div>

        <p className="mt-1 text-sm text-ion-1">
          {salaryIsReal
            ? "Salaries come from the connected licensed DFS feed."
            : "Unlock the All-Access Pass above to reveal our full DFS cash cores, Showdown Captain picks, and tournament stacks."}
        </p>
        {feedConnected && !viewer.canUseFantasyFull && (
          <p className="mt-2 text-sm text-ion-1">
            The licensed salary feed is live. Full pricing unlocks with a{" "}
            <a href="/packages" className="text-orbital-cyan underline">pack purchase</a>.{" "}
            <a href="/pricing" className="text-orbital-cyan underline">See plans and pricing</a>.
          </p>
        )}
        {slate && (
          <p className="mt-1 font-mono text-[10px] uppercase tracking-widest text-ion-2">{slateLabel}</p>
        )}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[560px] text-left text-sm">
            <thead>
              <tr className="font-mono text-[10px] uppercase tracking-widest text-ion-2">
                <th scope="col" className="py-1.5 pr-4 font-medium">Player</th>
                <th scope="col" className="py-1.5 pr-4 font-medium">Team</th>
                <th scope="col" className="py-1.5 pr-4 font-medium">Pos</th>
                <th scope="col" className="py-1.5 font-medium">Salary</th>
              </tr>
            </thead>
            <tbody className="text-ion-1">
              {topRows.map((r) => (
                <tr key={`${r.name}-${r.team}`} className="border-t border-mineral/60">
                  <td className="py-1.5 pr-4 text-ion-white">{r.name}</td>
                  <td className="py-1.5 pr-4">{r.team}</td>
                  <td className="py-1.5 pr-4 font-mono text-xs">{r.position}</td>
                  <td className="py-1.5 font-mono">{r.salary !== null ? `$${r.salary.toLocaleString()}` : "n/a"}</td>
                </tr>
              ))}
              {topRows.length === 0 && (
                <tr className="border-t border-mineral/60">
                  <td className="py-3 text-ion-2" colSpan={4}>
                    Unlock a DFS-enabled pack above to reveal our Showdown Captains, cash cores, and tournament stacks.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </section>
    </FantasyShell>
  );
}
