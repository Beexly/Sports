import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { KeyNumberCodexLab } from "@/components/codex/key-number-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #03: Key-Number 3 & 7 Lattice | Galaxy Sports Edge" },
  description:
    "Interactive Nova lab illustrating why NFL scoring clusters around 3 and 7 margins break naive Gaussian bell curves.",
  alternates: { canonical: "/codex/03" },
};

export default function CodexEpisodeThreePage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #03: Why Bells Fail on 3 &amp; 7
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Football teams do not score 4.3 points on a drive. Because outcomes land on touchdowns and
          field goals, Gaussian normal curves misprice spreads around key margins like 3 and 7.
        </p>
        <section className="mt-10">
          <KeyNumberCodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
