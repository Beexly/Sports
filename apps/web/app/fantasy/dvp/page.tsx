import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Atmosphere } from "@/components/ui/atmosphere";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { NetDvpBoard } from "@/components/nfl/net-dvp-board";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "NFL Net DvP: Opponent-Adjusted Defense vs Position Depth | Galaxy Sports Edge" },
  description:
    "2026 NFL opponent-adjusted Net DvP and Raw DvP rankings across QB, RB1, RB2, WR1, WR2, WR3, and TE1 depth roles.",
  alternates: { canonical: "/fantasy/dvp" },
};

export default function NetDvpPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col bg-[#08090C] text-[#EDE8E0]">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1 px-4 pb-24 pt-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-6xl space-y-6">
          <header className="space-y-4">
            <p className="eyebrow inline-flex items-center gap-2 text-[#FF4D2E]">
              <span className="live-dot" /> NFL Analytics Hub - Net DvP
            </p>
            <h1 className="font-display text-4xl font-semibold tracking-tight text-[#EDE8E0] sm:text-5xl">
              Defense vs. Position Depth
            </h1>
            <p className="max-w-3xl text-sm text-[#C4BFB6]">
              Separate schedule luck from genuine defensive strength by measuring fantasy points
              allowed relative to each opponent role&apos;s season baseline.
            </p>
            <NflAnalyticsTabs activeHref="/fantasy/dvp" />
          </header>

          <NetDvpBoard />
        </div>
      </main>
      <Footer />
    </div>
  );
}
