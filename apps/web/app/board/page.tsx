import type { Metadata } from "next";
import Link from "next/link";
import { Nav } from "@/components/ui/nav";
import { Footer } from "@/components/ui/footer";
import { auth } from "@/lib/auth";
import { getUserEntitlements } from "@/lib/entitlements";
import { loadDoctrineBoard } from "@/lib/board/doctrine-loader";
import { DoctrineBoardView } from "@/components/board/doctrine-board";
import { MatchupAndToolDirectory } from "@/components/seo/MatchupAndToolDirectory";
import { ACTIVE_SLATE_META } from "@/lib/packages/current-slate-meta";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "The Board: Plays and Passes | Galaxy Sports Edge" },
  description:
    "Every game is either a PLAY with its confidence out of 100, or a transparent PASS with the reason. No error states, no hidden slate. The two doctrines share one board.",
  alternates: { canonical: "/board" },
};

export default async function BoardPage(): Promise<JSX.Element> {
  let viewerEntitlements: Awaited<ReturnType<typeof getUserEntitlements>> | undefined;
  try {
    const session = await auth();
    if (session?.user?.id) {
      viewerEntitlements = await getUserEntitlements(session.user.id, session.user.email);
    }
  } catch {
    viewerEntitlements = undefined; // anonymous doctrine, never an outage
  }

  const board = await loadDoctrineBoard(viewerEntitlements);

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-5xl px-5 py-14 sm:px-8">
        <p className="eyebrow">Two doctrines · one board</p>
        <h1 className="mt-4 font-display text-5xl uppercase tracking-tight sm:text-6xl">
          The Board
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-ion-1">
          A play earns its place by clearing every publish gate before kickoff. A pass earns its
          place by telling you exactly why nothing was published. Both are decisions, both are
          shown, and neither is ever replaced by an error message.
        </p>

        <div className="mt-10">
          <DoctrineBoardView board={board} />
        </div>

        <section className="mt-10 rounded-xl border border-mineral bg-eclipse p-5 sm:p-6">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="max-w-xl">
              <p className="font-mono text-[13px] font-semibold text-caution">
                {ACTIVE_SLATE_META.slateLabel} Live Tools &amp; Automatic Drops Open
              </p>
              <p className="mt-1 text-sm text-ion-1">
                Start Pro for instant PrizePicks &amp; Underdog price gaps plus {ACTIVE_SLATE_META.slateLabel}{" "}
                DraftKings DFS while upcoming NFL plays clear pre-kickoff checks.
              </p>
            </div>
            <div className="flex flex-wrap gap-3">
              <a
                href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg bg-plasma px-5 py-3 text-sm font-semibold text-plasma-ink transition hover:bg-plasma-glow"
              >
                Start Pro Founding ($39/mo) -&gt;
              </a>
              <Link
                href="/ev"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-obsidian px-5 py-3 text-sm font-semibold text-ion-white transition hover:border-signal"
              >
                Open Live Price Gaps (/ev)
              </Link>
              <Link
                href="/fantasy/dfs"
                className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-obsidian px-5 py-3 text-sm font-semibold text-ion-1 transition hover:border-ion-white hover:text-ion-white"
              >
                DraftKings {ACTIVE_SLATE_META.slateLabel} DFS
              </Link>
            </div>
          </div>
        </section>

        <section className="mt-8 flex flex-wrap gap-3">
          <Link href="/picks" className="btn btn-primary">
            Official picks
          </Link>
          <Link href="/record" className="btn btn-ghost">
            The sealed record
          </Link>
          <Link href="/packages" className="btn btn-ghost">
            Plans and packs
          </Link>
          <Link href="/board/gate" className="btn btn-ghost">
            How the gate decides
          </Link>
        </section>

        <MatchupAndToolDirectory />
      </main>
      <Footer />
    </div>
  );
}