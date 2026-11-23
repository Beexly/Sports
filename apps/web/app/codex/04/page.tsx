import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { KneeldownCodexLab } from "@/components/codex/kneeldown-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #04: Rule 4 Kneeldown Clock Collapse | Galaxy Sports Edge" },
  description:
    "Interactive Nova lab showing how late-game timeouts and the 40-second play clock collapse live win probability to deterministic victory formation.",
  alternates: { canonical: "/codex/04" },
};

export default function CodexEpisodeFourPage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #04: Rule 4 Kneeldown Clock Collapse
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Continuous score-diffusion curves assume scoring noise stays active down to zero seconds.
          Under NFL play-clock rules, once drainable kneeldown snaps exceed opponent timeouts and
          clock remaining, outcome variance drops cleanly to zero.
        </p>
        <section className="mt-10">
          <KneeldownCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
