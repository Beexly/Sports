import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Atmosphere } from "@/components/ui/atmosphere";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";
import { SnapCountsBoard } from "@/components/nfl/snap-counts-board";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "NFL Snap Counts & Per-Snap Efficiency | Galaxy Sports Edge" },
  description:
    "2026 NFL offensive snap counts across Season, Last 4, and Last Week windows with net snap share diff, fantasy points per snap, and usage per snap.",
  alternates: { canonical: "/fantasy/snaps" },
};

export default function SnapCountsPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col bg-[#08090C] text-[#EDE8E0]">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1 px-4 pb-24 pt-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-6xl space-y-6">
          <header className="space-y-4">
            <p className="eyebrow inline-flex items-center gap-2 text-[#FF4D2E]">
              <span className="live-dot" /> NFL Analytics Hub - Snap Counts
            </p>
            <h1 className="font-display text-4xl font-semibold tracking-tight text-[#EDE8E0] sm:text-5xl">
              Snap Counts &amp; Role Velocity
            </h1>
            <p className="max-w-3xl text-sm text-[#C4BFB6]">
              Track offensive workload trends across Season, L4, and Last Week splits with
              carries, targets, and fantasy points normalized per snap.
            </p>
            <NflAnalyticsTabs activeHref="/fantasy/snaps" />
          </header>

          <SnapCountsBoard />
        </div>
      </main>
      <Footer />
    </div>
  );
}
