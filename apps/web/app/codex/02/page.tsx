import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { SobolCodexLab } from "@/components/codex/sobol-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #02: Sobol Quasi-Monte Carlo | Galaxy Sports Edge" },
  description:
    "Interactive Nova lab comparing clumpy pseudo-random game simulations against space-filling Owen-scrambled Sobol sequences.",
  alternates: { canonical: "/codex/02" },
};

export default function CodexEpisodeTwoPage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #02: Why Randomness Clumps
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Standard Monte Carlo simulations overshoot crowded average scenarios while starving rare
          red-zone or wind tail states. Quasi-random Sobol sequences self-avoid clusters so every
          pocket of game probability space gets explored evenly.
        </p>
        <section className="mt-10">
          <SobolCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
