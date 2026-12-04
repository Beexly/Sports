import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Atmosphere } from "@/components/ui/atmosphere";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { StartingLineupsBoard } from "@/components/nfl/starting-lineups-board";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "NFL Starting Lineups, Vegas Lines & Implied Totals | Galaxy Sports Edge" },
  description:
    "2026 NFL Week 13 offensive starting lineups with confirmed and expected depth badges, Spread, Total, Moneyline, and implied team totals.",
  alternates: { canonical: "/fantasy/lineups" },
};

export default function StartingLineupsPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col bg-[#08090C] text-[#EDE8E0]">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1 px-4 pb-24 pt-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-6xl space-y-6">
          <header className="space-y-4">
            <p className="eyebrow inline-flex items-center gap-2 text-[#FF4D2E]">
              <span className="live-dot" /> NFL Analytics Hub - Starting Lineups
            </p>
            <h1 className="font-display text-4xl font-semibold tracking-tight text-[#EDE8E0] sm:text-5xl">
              Starting Lineups &amp; Vegas Matchups
            </h1>
            <p className="max-w-3xl text-sm text-[#C4BFB6]">
              Side-by-side offensive depth starters with DraftKings salaries, projections,
              confirmed and expected status badges, Spread, Total, and Moneyline context.
            </p>
            <NflAnalyticsTabs activeHref="/fantasy/lineups" />
          </header>

          <StartingLineupsBoard />
        </div>
      </main>
      <Footer />
    </div>
  );
}
