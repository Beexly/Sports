import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Reveal } from "@/components/motion/reveal";
import { Atmosphere } from "@/components/ui/atmosphere";
import { GeneratedPlate } from "@/components/immersive/generated-plate";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { BRAND_COLORS } from "@/lib/brand";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: "Today's Game Day Hub",
  description:
    "Every live Galaxy Sports Edge tool in one simple place: live price gaps, official picks, NFL DFS lineups, NBA projections, stadium weather, and the public record.",
  alternates: { canonical: "/today" },
};

const QUICK_DOORS = [
  {
    href: "/ev",
    badge: "FREE · LIVE EVERY 12 MIN",
    title: "Live Price Gaps",
    summary:
      "Compare PrizePicks and Underdog lines against sharp sportsbook prices across NFL, NBA, NHL, and college sports.",
    cta: "Open Price Gaps",
    accent: true,
  },
  {
    href: "/picks",
    badge: "DISCIPLINED CARD",
    title: "Tonight's Picks",
    summary:
      "See what cleared our final injury, weather, and price gates today, or an honest PASS if nothing clears.",
    cta: "View Picks Board",
    accent: false,
  },
  {
    href: "/fantasy/dfs",
    badge: "NFL SLATE",
    title: "DraftKings DFS",
    summary:
      "Plain-English matchup notes, injury swaps, and cash or tournament lineup cores for the active NFL slate.",
    cta: "Open NFL DFS",
    accent: false,
  },
  {
    href: "/fantasy/nba",
    badge: "DAILY NBA SLATE",
    title: "NBA Daily Board",
    summary:
      "Full-game NBA pace, foul-trouble, and blowout-adjusted projections updated daily for tonight's matchups.",
    cta: "Open NBA Board",
    accent: false,
  },
  {
    href: "/weather",
    badge: "LIVE STADIUM DATA",
    title: "Stadium Weather",
    summary:
      "Real-time wind speed, gusts, rain, and temperature for every outdoor matchup before kickoff.",
    cta: "Check Stadium Weather",
    accent: false,
  },
  {
    href: "/record",
    badge: "PUBLIC PROOF",
    title: "Public Record",
    summary:
      "Every graded result tracked openly with timestamped receipts. No hidden losses and zero edited history.",
    cta: "Inspect Track Record",
    accent: false,
  },
] as const;

export default function TodayPage() {
  const activeSlate = getActiveSlateMeta();

  return (
    <div className="flex min-h-screen flex-col bg-obsidian">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="relative isolate overflow-hidden px-4 pb-10 pt-24 sm:px-6 lg:px-8">
          <GeneratedPlate assetId="today-mission" className="-z-20 opacity-60" />
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-80"
            style={{
              background: `radial-gradient(60% 80% at 50% 0%, ${BRAND_COLORS.orbitalCyan}18, transparent 70%), radial-gradient(40% 60% at 76% 6%, ${BRAND_COLORS.ionMagenta}10, transparent 70%)`,
            }}
          />
          <div className="mx-auto max-w-6xl">
            <Reveal>
              <p className="eyebrow inline-flex items-center gap-2 text-orbital-cyan">
                <span className="live-dot" /> {activeSlate.slateLabel} · Game-Day Hub
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1
                className="mt-5 max-w-3xl font-display text-balance text-ion-white"
                style={{
                  fontSize: "clamp(2.4rem, 7vw, 4.75rem)",
                  lineHeight: 0.98,
                  letterSpacing: "-0.02em",
                }}
              >
                Everything you need <span className="gse-editorial" style={{ fontSize: "1.08em" }}>today</span>.
              </h1>
            </Reveal>
            <Reveal delay={140}>
              <p className="mt-5 max-w-2xl text-lg text-ion-1">
                Active slate: <strong className="text-ion-white">{activeSlate.matchupsSummary}</strong>. Pick where you
                want to go in one tap below. No clutter, no guesswork.
              </p>
            </Reveal>
          </div>
        </section>

        <section className="px-4 pb-12 sm:px-6 lg:px-8">
          <div className="mx-auto grid max-w-6xl gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {QUICK_DOORS.map((door) => (
              <Link
                key={door.href}
                href={door.href}
                className={`group flex flex-col justify-between rounded-2xl border p-6 transition-colors ${
                  door.accent
                    ? "border-plasma/60 bg-carbon hover:border-plasma"
                    : "border-mineral bg-carbon/90 hover:border-orbital-cyan/70"
                }`}
              >
                <div>
                  <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-orbital-cyan">
                    {door.badge}
                  </p>
                  <h2 className="mt-3 font-display text-2xl font-bold uppercase tracking-tight text-ion-white">
                    {door.title}
                  </h2>
                  <p className="mt-2.5 text-sm leading-6 text-ion-1">{door.summary}</p>
                </div>
                <span className="mt-6 inline-flex min-h-[44px] items-center text-sm font-semibold text-plasma group-hover:underline">
                  {door.cta} -&gt;
                </span>
              </Link>
            ))}
          </div>
        </section>

        <section className="px-4 pb-24 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-6xl rounded-2xl border border-mineral bg-carbon/80 p-6 sm:p-8">
            <h2 className="font-display text-2xl font-bold uppercase tracking-tight text-ion-white">
              How to use this in 30 seconds
            </h2>
            <div className="mt-5 grid gap-5 sm:grid-cols-3">
              <div>
                <p className="font-mono text-xs font-bold uppercase tracking-wider text-plasma">Step 1 · Shop Prices</p>
                <p className="mt-1.5 text-sm leading-6 text-ion-1">
                  Start on <Link href="/ev" className="text-ion-white underline underline-offset-4">Live Price Gaps</Link> to see
                  where PrizePicks or Underdog sit off sharp sportsbook numbers right now.
                </p>
              </div>
              <div>
                <p className="font-mono text-xs font-bold uppercase tracking-wider text-plasma">Step 2 · Check Conditions</p>
                <p className="mt-1.5 text-sm leading-6 text-ion-1">
                  Verify <Link href="/weather" className="text-ion-white underline underline-offset-4">Stadium Weather</Link> and
                  final inactive lists inside <Link href="/fantasy/dfs" className="text-ion-white underline underline-offset-4">NFL DFS</Link> or the{" "}
                  <Link href="/fantasy/nba" className="text-ion-white underline underline-offset-4">NBA Board</Link>.
                </p>
              </div>
              <div>
                <p className="font-mono text-xs font-bold uppercase tracking-wider text-plasma">Step 3 · Unlock or Pass</p>
                <p className="mt-1.5 text-sm leading-6 text-ion-1">
                  Check <Link href="/picks" className="text-ion-white underline underline-offset-4">Tonight&apos;s Picks</Link> or
                  review the <Link href="/record" className="text-ion-white underline underline-offset-4">Public Record</Link> before
                  choosing a <Link href="/pricing" className="text-ion-white underline underline-offset-4">plan</Link>.
                </p>
              </div>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
