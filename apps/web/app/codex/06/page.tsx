import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Sha256CodexLab } from "@/components/codex/sha256-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #06: Tamper-Proof Pick Receipts | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo showing how changing even one tiny number after kickoff breaks our locked pre-game digital seal.",
  alternates: { canonical: "/codex/06" },
};

export default function CodexEpisodeSixPage(): JSX.Element {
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
          Plain-English Guide - #06 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #06: Pre-Kickoff Commit Seals
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Anyone can fake a screenshot after a game ends. We seal every pick into a 64-character
          digital stamp before kickoff so changing even one digit afterward sticks out right away.
        </p>
        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              A saved pre-game ticket and its locked digital seal. Think of it like a wax stamp that
              shatters if someone edits the page.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Click the orange &quot;Tamper +0.01 Probability&quot; button and watch almost the
              entire bottom code turn red right away.
            </p>
          </div>
        </section>
        <section className="mt-8">
          <Sha256CodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
