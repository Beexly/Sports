import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { BrierCodexLab } from "@/components/codex/brier-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Codex #01: The Bluff Tax (Brier Score) | Galaxy Sports Edge" },
  description:
    "Interactive Nova Guided Learning lab unpacking Glenn W. Brier's 1950 scoring rule: why a 2-and-1 '95 Max-Heat' capper loses mathematically to a coin flip (0.3025 vs 0.2500).",
  alternates: { canonical: "/codex/01" },
};

const CODEX_SERIES_MAP: ReadonlyArray<{
  readonly episode: string;
  readonly topic: string;
  readonly hook: string;
}> = [
  {
    episode: "Codex #01",
    topic: "Brier Score & Calibration",
    hook: "Why a 2-and-1 '95 Max-Heat' capper scores 0.3025 and loses to a quarter (0.2500).",
  },
  {
    episode: "Codex #02",
    topic: "Owen-Scrambled Sobol Quasi-Random Sequences",
    hook: "Why pseudo-random game simulations clump and leave blind spots.",
  },
  {
    episode: "Codex #03",
    topic: "Key-Number Lattice Tilting (3 and 7)",
    hook: "Why football margins spike on field goals and touchdowns instead of smooth bell curves.",
  },
  {
    episode: "Codex #04",
    topic: "Rule 4 Kneeldown Clock Collapse",
    hook: "The exact second a late-game timeout math sequence snaps win probability to 1.0.",
  },
  {
    episode: "Codex #05",
    topic: "Parlay Correlation & Copula Bounds",
    hook: "Why multiplying independent legs misprices QB-WR passing stacks.",
  },
  {
    episode: "Codex #06",
    topic: "Pre-Kickoff Cryptographic Commit Hashing",
    hook: "Why altering one digit after kickoff shatters the public digital wax seal.",
  },
];

export default function CodexEpisodeOnePage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #01: The Bluff Tax
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          In 1950, meteorologist Glenn Brier wrote one equation to catch weather forecasters who faked
          certainty. Strip away the symbols and it scores every forecast by{" "}
          <strong className="text-white">(Claimed Confidence - Outcome)^2</strong>. Lower is better,
          and a coin flip sits at <strong className="text-white">0.2500</strong> forever.
        </p>

        <section className="mt-10">
          <BrierCodexLab />
        </section>

        <section className="mt-12 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">
            Season 1 Codex Architecture
          </h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {CODEX_SERIES_MAP.map((item) => (
              <div
                key={item.episode}
                className="rounded-xl border border-mineral bg-eclipse/50 p-4"
              >
                <div className="font-mono text-xs uppercase tracking-wider text-[#FF4D2E]">
                  {item.episode}
                </div>
                <div className="mt-1 font-display text-lg text-white">{item.topic}</div>
                <p className="mt-2 text-xs leading-relaxed text-ion-2">{item.hook}</p>
              </div>
            ))}
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/record" className="btn btn-primary">
              View Public Record
            </Link>
            <Link href="/calibration" className="btn btn-ghost">
              Calibration Proof Room
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
