import type { Metadata } from "next";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { Sha256CodexLab } from "@/components/codex/sha256-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #06: Pre-Kickoff Cryptographic Commit Seals | Galaxy Sports Edge" },
  description:
    "Interactive Nova lab testing SHA-256 avalanche tamper detection on timestamped pre-kickoff probability records.",
  alternates: { canonical: "/codex/06" },
};

export default function CodexEpisodeSixPage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #06: Pre-Kickoff Commit Seals
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Transparent sports analytics should be auditable down to the byte. Hashing every card
          payload with SHA-256 prior to kickoff guarantees that changing even one digit destroys
          the published seal.
        </p>
        <section className="mt-10">
          <Sha256CodexLab />
        </section>
      </main>
      <Footer />
    </div>
  );
}
