import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { CopulaCodexLab } from "@/components/codex/copula-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #05: Parlay Correlation & Copula Bounds | Galaxy Sports Edge" },
  description:
    "Interactive Nova lab illustrating Frechet-Hoeffding feasibility envelopes and Gaussian copula joint probabilities for same-team QB/WR stacks.",
  alternates: { canonical: "/codex/05" },
};

export default function CodexEpisodeFivePage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #05: Parlay Correlation &amp; Copula Bounds
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Naive multipliers assume every prop outcome draws from a separate universe. On the same
          passing offense, QB yardage and primary receiver yardage move together inside rigid
          Frechet-Hoeffding bounds.
        </p>
        <section className="mt-10">
          <CopulaCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
