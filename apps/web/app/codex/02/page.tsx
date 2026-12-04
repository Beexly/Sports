import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { SobolCodexLab } from "@/components/codex/sobol-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #02: Why Simple Testing Misses Upsets | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo comparing clumpy random guesses against an even test grid that checks every pocket of a football game.",
  alternates: { canonical: "/codex/02" },
};

export default function CodexEpisodeTwoPage(): JSX.Element {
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
          Plain-English Guide - #02 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #02: Why Randomness Clumps
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Standard computer tests roll random dice over and over, which piles guesses in the middle
          while leaving surprise injury or weather scenarios blank. An even grid spreads every check
          out cleanly so hidden upset paths never get skipped.
        </p>
        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Two boxes split into 16 squares. Red dots show normal random draws; green dots show an
              even space-filling grid.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Slide the dot count left and right. Notice how random guesses still leave blank
              squares while the even grid covers all 16.
            </p>
          </div>
        </section>
        <section className="mt-8">
          <SobolCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
