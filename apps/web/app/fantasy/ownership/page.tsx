import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Atmosphere } from "@/components/ui/atmosphere";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { OwnershipBoard } from "@/components/nfl/ownership-board";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "NFL DFS Projected Ownership & Leverage | Galaxy Sports Edge" },
  description:
    "2026 NFL Week 13 projected ownership across Classic and Showdown DraftKings slates with value-per-dollar and leverage scores.",
  alternates: { canonical: "/fantasy/ownership" },
};

export default function OwnershipPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col bg-[#08090C] text-[#EDE8E0]">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1 px-4 pb-24 pt-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-6xl space-y-6">
          <header className="space-y-4">
            <p className="eyebrow inline-flex items-center gap-2 text-[#FF4D2E]">
              <span className="live-dot" /> NFL Analytics Hub - Projected Ownership
            </p>
            <h1 className="font-display text-4xl font-semibold tracking-tight text-[#EDE8E0] sm:text-5xl">
              DFS Chalk &amp; Leverage Matrix
            </h1>
            <p className="max-w-3xl text-sm text-[#C4BFB6]">
              Explore projected roster percentages and leverage across Main Classic and Showdown
              slates before kickoff.
            </p>
            <NflAnalyticsTabs activeHref="/fantasy/ownership" />
          </header>

          <OwnershipBoard />
        </div>
      </main>
      <Footer />
    </div>
  );
}
