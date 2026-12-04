import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { BrierCodexLab } from "@/components/codex/brier-codex-lab";

export const metadata: Metadata = {
  title: { absolute: "Guide #01: Honest Confidence (Bluff Tax) | Galaxy Sports Edge" },
  description:
    "Plain-English interactive demo showing why a tout calling 95 percent confidence on every pick scores worse than flipping a coin when just one misses.",
  alternates: { canonical: "/codex/01" },
};

const CODEX_SERIES_MAP: ReadonlyArray<{
  readonly episode: string;
  readonly href: string;
  readonly topic: string;
  readonly hook: string;
}> = [
  {
    episode: "Codex #01",
    href: "/codex/01",
    topic: "Honest Confidence (Bluff Tax)",
    hook: "Why calling 95 confidence on every pick scores 0.3025 and loses to a coin flip (0.2500).",
  },
  {
    episode: "Codex #02",
    href: "/codex/02",
    topic: "Even Game Coverage",
    hook: "Why random guesses clump together and miss surprise upsets.",
  },
  {
    episode: "Codex #03",
    href: "/codex/03",
    topic: "Key Football Numbers (3 and 7)",
    hook: "Why NFL margins pile up on field goals (3) and touchdowns (7) instead of smooth curves.",
  },
  {
    episode: "Codex #04",
    href: "/codex/04",
    topic: "When Kneeling Ends the Game",
    hook: "How timeouts and the 40-second clock clinch a win before the final whistle.",
  },
  {
    episode: "Codex #05",
    href: "/codex/05",
    topic: "Connected Parlay Legs",
    hook: "Why quarterback yards and top receiver yards move together instead of staying separate.",
  },
  {
    episode: "Codex #06",
    href: "/codex/06",
    topic: "Tamper-Proof Receipts",
    hook: "How changing even one digit after kickoff breaks the public digital seal.",
  },
];

export default function CodexEpisodeOnePage(): JSX.Element {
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
          Plain-English Guide - #01 of 6
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Codex #01: The Bluff Tax
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          Anyone can yell "95 percent sure" on social media, go 2-1, and brag about it. In 1950,
          weatherman Glenn Brier wrote a simple fairness score so fake hype gets caught: big misses
          cost extra points, lower is better, and a blind coin flip scores{" "}
          <strong className="text-white">0.2500</strong>.
        </p>

        <section className="mt-6 grid gap-4 rounded-xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-2">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              What you are looking at
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Three real Week 11 games: two wins and one upset loss. Each slider lets you change how
              confident the pick sounded before kickoff.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              Try this first
            </p>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Click the orange &quot;Simulate 95 Max-Heat Tout&quot; button below. Watch two wins
              and one miss jump to 0.3025, which is worse than flipping a coin.
            </p>
          </div>
        </section>

        <section className="mt-8">
          <BrierCodexLab />
        </section>

        <section className="mt-12 surface-card p-6 sm:p-8">
          <h2 className="font-display text-2xl uppercase tracking-tight">
            All 6 Plain-English Guides
          </h2>
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {CODEX_SERIES_MAP.map((item) => (
              <Link
                key={item.episode}
                href={item.href}
                className="rounded-xl border border-mineral bg-eclipse/50 p-4 transition hover:border-[#FF4D2E]"
              >
                <div className="font-mono text-xs uppercase tracking-wider text-[#FF4D2E]">
                  {item.episode}
                </div>
                <div className="mt-1 font-display text-lg text-white">{item.topic}</div>
                <p className="mt-2 text-xs leading-relaxed text-ion-2">{item.hook}</p>
              </Link>
            ))}
          </div>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/record" className="btn btn-primary">
              View Public Record
            </Link>
            <Link href="/ev" className="btn btn-ghost">
              Open Live Price Gaps
            </Link>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
