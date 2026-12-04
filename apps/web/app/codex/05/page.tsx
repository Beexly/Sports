import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { CopulaCodexLab } from "@/components/codex/copula-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #05: Connected Parlay Legs | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo showing why same-team parlay legs like QB passing yards and WR receiving yards move together.",
  alternates: { canonical: "/codex/05" },
};

export default function CodexEpisodeFivePage(): JSX.Element {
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
          Plain-English Guide - #05 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #05: Parlay Correlation &amp; Copula Bounds
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Basic parlay math multiplies two picks as if they came from different games. In real life,
          when a quarterback throws for huge yards, his number-one receiver almost always eats too.
        </p>
        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              A 2-leg same-game parlay calculator comparing a simple guess against the real combined
              chance when both players are on the same offense.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Drag the connection slider from negative to positive and watch the green dot move
              higher than the simple multiplied number.
            </p>
          </div>
        </section>
        <section className="mt-8">
          <CopulaCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
