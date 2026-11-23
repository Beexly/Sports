import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";

export const metadata: Metadata = {
  title: { absolute: "GSE Math Codex - Guided Learning Hub | Galaxy Sports Edge" },
  description:
    "Interactive Guided Learning notebooks with Nova unpacking Brier calibration, Sobol quasi-Monte Carlo, 3 and 7 key-number lattices, Rule 4 kneeldown clock collapse, copula bounds, and SHA-256 commit seals.",
  alternates: { canonical: "/codex" },
};

const EPISODES: ReadonlyArray<{
  readonly id: string;
  readonly href: string | null;
  readonly status: "LIVE NOW" | "COMING SOON";
  readonly title: string;
  readonly concept: string;
  readonly hook: string;
}> = [
  {
    id: "Codex #01",
    href: "/codex/01",
    status: "LIVE NOW",
    title: "The Bluff Tax (Brier Score)",
    concept: "Glenn W. Brier (1950) Quadratic Scoring",
    hook: "Drag sliders on settled NFL Week 11 matchups and watch why a 2-and-1 tout claiming 0.95 loses mathematically to a 0.2500 coin flip.",
  },
  {
    id: "Codex #02",
    href: "/codex/02",
    status: "LIVE NOW",
    title: "Why Randomness Clumps (Sobol RQMC)",
    concept: "Owen-Scrambled Low-Discrepancy Sequences",
    hook: "Compare clumpy pseudo-random draws against space-filling Sobol quasi-Monte Carlo projections in live 2D space.",
  },
  {
    id: "Codex #03",
    href: "/codex/03",
    status: "LIVE NOW",
    title: "Why Bells Fail on 3 & 7 (Key-Number Lattice)",
    concept: "Minimum-KL Discrete Margin Tilting",
    hook: "See how field-goal and touchdown integer clusters warp smooth bell curves across the -2.5 to -3.5 spread jump.",
  },
  {
    id: "Codex #04",
    href: "/codex/04",
    status: "LIVE NOW",
    title: "Rule 4 Kneeldown Clock Collapse",
    concept: "Terminal Timeout Absorption Time",
    hook: "How late-game timeout math collapses terminal drive variance to deterministic victory.",
  },
  {
    id: "Codex #05",
    href: "/codex/05",
    status: "LIVE NOW",
    title: "Parlay Correlation & Copula Bounds",
    concept: "Frechet-Hoeffding Dependent Legs",
    hook: "Why multiplying independent legs hides joint dependence across QB yards and WR receptions.",
  },
  {
    id: "Codex #06",
    href: "/codex/06",
    status: "LIVE NOW",
    title: "Pre-Kickoff Cryptographic Commit Seals",
    concept: "Immutable Pre-Game Timestamp Hashing",
    hook: "Inspect how altering a single kickoff probability breaks a 64-character public digest.",
  },
];

export default function CodexHubPage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          GSE Math Codex - Guided Learning with Nova
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Interactive Football Math Labs
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          No black boxes, no hype graphics. Test the exact mathematical laws inside the Galaxy
          Sports Edge engine interactively with Nova.
        </p>

        <section className="mt-10 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {EPISODES.map((ep) => (
            <article
              key={ep.id}
              className="surface-card flex flex-col justify-between border border-mineral p-6"
            >
              <div>
                <div className="flex items-center justify-between font-mono text-xs">
                  <span className="uppercase tracking-wider text-[#FF4D2E]">{ep.id}</span>
                  <span className={ep.status === "LIVE NOW" ? "text-verify" : "text-ion-2"}>
                    {ep.status}
                  </span>
                </div>
                <h2 className="mt-2 font-display text-2xl text-white">{ep.title}</h2>
                <div className="mt-1 font-mono text-[11px] text-ion-2">{ep.concept}</div>
                <p className="mt-3 text-sm leading-relaxed text-ion-1">{ep.hook}</p>
              </div>
              <div className="mt-6">
                {ep.href ? (
                  <Link href={ep.href} className="btn btn-primary w-full justify-center">
                    Launch {ep.id} Lab
                  </Link>
                ) : (
                  <span className="btn btn-ghost w-full justify-center opacity-60">
                    In Production Queue
                  </span>
                )}
              </div>
            </article>
          ))}
        </section>

        <div className="mt-10 flex flex-wrap gap-3">
          <Link href="/ev" className="btn btn-primary">
            Open Live Price-Gap Scanner
          </Link>
          <Link href="/calibration" className="btn btn-ghost">
            Calibration Proof Room
          </Link>
          <Link href="/pricing" className="btn btn-ghost">
            Founding Pro Plans
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
