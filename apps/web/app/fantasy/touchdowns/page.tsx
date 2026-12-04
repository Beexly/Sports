import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Reveal } from "@/components/motion/reveal";
import { Atmosphere } from "@/components/ui/atmosphere";
import { TdBoard } from "@/components/fantasy/td-board";
import { NflAnalyticsTabs } from "@/components/nfl/nfl-analytics-tabs";

export const revalidate = 300;

export const metadata: Metadata = {
  title: { absolute: "NFL TD Report: Red-Zone & Anytime Touchdown Board | Galaxy Sports Edge" },
  description:
    "2026 NFL Week 13 touchdown report — real play-by-play red-zone carries, targets, inside-5 snaps, Vegas implied totals, and Net Defense vs Position ranks.",
  alternates: { canonical: "/fantasy/touchdowns" },
};

export default function TouchdownsPage(): JSX.Element {
  return (
    <div className="flex min-h-screen flex-col bg-[#08090C] text-[#EDE8E0]">
      <Atmosphere />
      <Nav />
      <main id="main-content" className="flex-1">
        <section className="relative isolate overflow-hidden px-4 pb-6 pt-24 sm:px-6 lg:px-8">
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-80"
            style={{
              background:
                "radial-gradient(55% 80% at 50% 0%, rgba(255,77,46,0.10), transparent 70%)",
            }}
          />
          <div className="mx-auto max-w-6xl space-y-5">
            <Reveal>
              <p className="eyebrow inline-flex items-center gap-2 text-[#FF4D2E]">
                <span className="live-dot" /> NFL Analytics Hub - TD Report
              </p>
            </Reveal>
            <Reveal delay={80}>
              <h1
                className="max-w-3xl font-display text-balance text-[#EDE8E0]"
                style={{
                  fontSize: "clamp(2.2rem, 6vw, 4.2rem)",
                  lineHeight: 1.0,
                  letterSpacing: "-0.02em",
                }}
              >
                Who finds the{" "}
                <span className="gse-editorial" style={{ fontSize: "1.08em" }}>
                  end zone.
                </span>
              </h1>
            </Reveal>
            <Reveal delay={140}>
              <p className="max-w-3xl text-sm leading-relaxed text-[#C4BFB6]">
                Real 2026 play-by-play red-zone usage, inside-5 touches, rolling TD rates, Vegas
                implied team totals, and opponent TD defense ranks. Any unquoted market price is
                flagged transparently rather than invented.
              </p>
            </Reveal>
            <NflAnalyticsTabs activeHref="/fantasy/touchdowns" />
          </div>
        </section>

        <section className="px-4 pb-24 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-6xl space-y-8">
            <TdBoard />
            <p className="text-xs leading-relaxed text-[#8F8A82]">
              Empirical 2026 NFL touchdown modeling built from sleep-safe local snapshots. Past
              results do not predict future outcomes. See also the public{" "}
              <a href="/clv" className="font-semibold text-[#C4BFB6] hover:text-[#EDE8E0]">
                CLV report
              </a>{" "}
              and{" "}
              <a href="/performance" className="font-semibold text-[#C4BFB6] hover:text-[#EDE8E0]">
                calibration report
              </a>
              .
            </p>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
