import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { KeyNumberCodexLab } from "@/components/codex/key-number-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #03: Why 3 and 7 Matter Most in NFL Spreads | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo showing why NFL games end by 3 and 7 points far more often than simple smooth charts expect.",
  alternates: { canonical: "/codex/03" },
};

export default function CodexEpisodeThreePage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <Link
          href="/codex"
          className="inline-flex items-center font-mono text-xs uppercase tracking-[0.14em] text-ion-2 hover:text-white"
        >
          &lt;- Back to All 6 Guides
        </Link>
        <p className="mt-5 eyebrow uppercase tracking-[0.22em]">
          Plain-English Guide - #03 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #03: Why Bells Fail on 3 &amp; 7
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Football teams do not score 4.3 points on a drive. Because games end on field goals (3)
          and touchdowns (7), simple smooth bell curves misprice spreads sitting right near -3 or -7.
        </p>
        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              A chart of final NFL winning margins. Orange bars highlight the big spikes at 3 and 7
              points.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Move the spread slider between -2.5 and -3.5 and watch how much the real cover chance
              changes compared to a flat bell curve.
            </p>
          </div>
        </section>
        <section className="mt-8">
          <KeyNumberCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
