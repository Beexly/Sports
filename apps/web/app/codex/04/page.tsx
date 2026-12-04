import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { KneeldownCodexLab } from "@/components/codex/kneeldown-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #04: When Taking a Knee Ends the Game | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo showing how late-game timeouts and the 40-second play clock seal a kneeldown win.",
  alternates: { canonical: "/codex/04" },
};

export default function CodexEpisodeFourPage(): JSX.Element {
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
          Plain-English Guide - #04 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #04: Rule 4 Kneeldown Clock Collapse
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Simple live win charts pretend random points can still happen down to the last second. In
          real football, once the leading team can burn the whole clock by taking a knee, the game is
          already decided.
        </p>
        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              A live clock calculator comparing how many seconds the offense can legally kneel off
              against how much time is left on the scoreboard.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Slide &quot;Clock Remaining&quot; past 86 seconds or add a defense timeout, and watch
              the green kneeldown badge flip back to an open game.
            </p>
          </div>
        </section>
        <section className="mt-8">
          <KneeldownCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
