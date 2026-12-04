import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";

export const metadata: Metadata = {
  title: { absolute: "GSE Plain-English Guides - 6 Interactive Demos | Galaxy Sports Edge" },
  description:
    "Six 1-minute interactive football demos in plain English showing how we score confidence, check upsets, weigh 3 and 7 spreads, time kneeldowns, price same-game parlays, and seal pre-game receipts.",
  alternates: { canonical: "/codex" },
};

const EPISODES: ReadonlyArray<{
  readonly id: string;
  readonly href: string | null;
  readonly status: "LIVE NOW";
  readonly title: string;
  readonly concept: string;
  readonly hook: string;
}> = [
  {
    id: "Codex #01",
    href: "/codex/01",
    status: "LIVE NOW",
    title: "Why Loud '95' Picks Lose to a Coin Flip",
    concept: "Lesson: Honest Confidence",
    hook: "Click one button on 3 real NFL games to see why calling 95 confidence on every pick scores worse than flipping a coin when just one misses.",
  },
  {
    id: "Codex #02",
    href: "/codex/02",
    status: "LIVE NOW",
    title: "Why Simple Testing Misses Big Upsets",
    concept: "Lesson: Even Game Coverage",
    hook: "Move one slider to compare clumpy random guesses against an even grid that checks every part of a game.",
  },
  {
    id: "Codex #03",
    href: "/codex/03",
    status: "LIVE NOW",
    title: "Why 3 and 7 Matter Most in NFL Spreads",
    concept: "Lesson: Key Football Scores",
    hook: "Football scores jump by field goals (3) and touchdowns (7). Slide the spread across -2.5 and -3.5 to see why half a point changes everything.",
  },
  {
    id: "Codex #04",
    href: "/codex/04",
    status: "LIVE NOW",
    title: "When Taking a Knee Ends the Game",
    concept: "Lesson: Late-Game Clock Math",
    hook: "Adjust timeouts and seconds left to see the exact moment a leading team can kneel out the clock with zero risk.",
  },
  {
    id: "Codex #05",
    href: "/codex/05",
    status: "LIVE NOW",
    title: "Why Same-Game Parlay Legs Move Together",
    concept: "Lesson: Connected Player Stats",
    hook: "When a quarterback throws for big yards, his top receiver usually does too. Move one slider to see how connected legs change real odds.",
  },
  {
    id: "Codex #06",
    href: "/codex/06",
    status: "LIVE NOW",
    title: "How We Prove Picks Are Never Edited Later",
    concept: "Lesson: Tamper-Proof Receipts",
    hook: "Click one button to change a single digit on a pre-game ticket and watch the digital seal break right away.",
  },
];

export default function CodexHubPage(): JSX.Element {
  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl px-5 py-14 sm:px-8">
        <p className="eyebrow uppercase tracking-[0.22em]">
          Plain-English Guides - 6 Quick Interactive Demos
        </p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          Interactive Football Math Labs
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          No math degree needed. Pick any 1-minute demo below, drag a slider or click a button, and
          see in plain English how we keep our picks honest.
        </p>

        <section
          aria-label="New Here Start Guide"
          className="mt-8 grid gap-4 rounded-2xl border border-mineral-hi bg-eclipse/80 p-5 sm:grid-cols-3"
        >
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              1. What you are looking at
            </p>
            <p className="mt-1.5 text-sm leading-relaxed text-ion-1">
              Six quick hands-on demos showing the simple rules behind our picks.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              2. How to try one
            </p>
            <p className="mt-1.5 text-sm leading-relaxed text-ion-1">
              Open any card, move one slider or click one button, and watch the answer update right away.
            </p>
          </div>
          <div>
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-[#FF4D2E]">
              3. Want to skip straight to picks?
            </p>
            <p className="mt-1.5 text-sm leading-relaxed text-ion-1">
              You do not need to read these to use the site. Jump straight to{" "}
              <Link href="/ev" className="text-white underline underline-offset-4 hover:text-[#FF4D2E]">
                Live Price Gaps
              </Link>{" "}
              or{" "}
              <Link href="/matchups" className="text-white underline underline-offset-4 hover:text-[#FF4D2E]">
                Matchups
              </Link>
              .
            </p>
          </div>
        </section>

        <section className="mt-8 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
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
                    Try 1-Min Demo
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
            Open Live Price Gaps
          </Link>
          <Link href="/matchups" className="btn btn-ghost">
            See Week 13 Matchups
          </Link>
          <Link href="/record" className="btn btn-ghost">
            Public Record
          </Link>
          <Link href="/pricing" className="btn btn-ghost">
            Plans and Packs
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
