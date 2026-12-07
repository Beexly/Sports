/**
 * Two-doctrines board renderer - shared by /, /board and /picks.
 * Server component (no client hooks): the doctrine is composed server-side.
 *
 * Zone 1 = PLAY rows with integer confidence XX/100.
 * Zone 2 = PASS rows with plain-language reasons.
 * PASS-only is a proud, fully-rendered state - never an error or "n/a".
 */

import Link from "next/link";
import { TrackedCtaLink } from "@/components/analytics/tracked-cta-link";
import { STALENESS_LAW, type DoctrineBoard } from "@/lib/board/staleness-law";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";

export function DoctrineBoardView({
  board,
  compact = false,
}: {
  board: DoctrineBoard;
  compact?: boolean;
}): JSX.Element {
  return (
    <div data-testid="doctrine-board" data-posture={board.posture}>
      {/* Posture header */}
      <div className="surface-card p-6 sm:p-8">
        <div className="flex flex-wrap items-center gap-3">
          <span
            className={`inline-flex rounded-md border px-2.5 py-1 font-mono text-[10px] font-bold uppercase tracking-[0.16em] ${
              board.posture === "PLAYS"
                ? "border-verify/40 bg-verify/10 text-verify"
                : "border-mineral bg-eclipse text-ion-1"
            }`}
            data-testid="doctrine-posture"
          >
            {board.posture === "PLAYS" ? "Galaxy Picks - Plays live" : "Galaxy Picks - Pass log"}
          </span>
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            {board.zone1.length} plays · {board.zone2.length} passes
          </span>
        </div>
        <h2 className="mt-4 font-display text-3xl uppercase tracking-tight text-ion-white sm:text-4xl">
          {board.headline}
        </h2>
        <p className="mt-3 max-w-3xl text-sm leading-relaxed text-ion-1">{board.subline}</p>
        {board.zone1.length === 0 ? (
          <div className="mt-5 flex flex-wrap gap-3">
            <TrackedCtaLink
              href="/ev"
              surface="doctrine_board"
              ctaId="open_live_price_gaps"
              variant="primary"
              className="inline-flex min-h-[42px] items-center rounded bg-plasma px-5 py-2 text-xs font-bold uppercase tracking-[0.12em] text-plasma-ink transition hover:bg-plasma-glow"
            >
              Open Live Price Gaps -&gt;
            </TrackedCtaLink>
            <TrackedCtaLink
              href="/matchups"
              surface="doctrine_board"
              ctaId="matchup_xray"
              variant="secondary"
              className="inline-flex min-h-[42px] items-center rounded border border-mineral-hi bg-carbon px-4 py-2 text-xs font-semibold uppercase tracking-[0.12em] text-ion-white transition hover:border-plasma"
            >
              {getActiveSlateMeta().slateLabel} Matchup X-Ray -&gt;
            </TrackedCtaLink>
            <TrackedCtaLink
              href="/packages"
              surface="doctrine_board"
              ctaId="view_active_packs"
              variant="secondary"
              className="inline-flex min-h-[42px] items-center rounded border border-mineral bg-carbon px-4 py-2 text-xs font-semibold uppercase tracking-[0.12em] text-ion-1 transition hover:border-plasma hover:text-ion-white"
            >
              View Active Packs &amp; Pro -&gt;
            </TrackedCtaLink>
          </div>
        ) : null}
      </div>

      {/* Zone 1 - plays */}
      {board.zone1.length > 0 ? (
        <section className="mt-6" data-testid="zone-1-plays">
          <h3 className="font-mono text-[11px] uppercase tracking-[0.18em] text-verify">
            Galaxy Picks - Official plays
          </h3>
          <div className="mt-3 grid gap-3">
            {board.zone1.map((row) => (
              <div
                key={`${row.gameId}-${row.market}`}
                className="surface-card flex flex-wrap items-center justify-between gap-3 p-4"
                data-testid="play-row"
              >
                <div>
                  <div className="font-semibold text-ion-white">{row.matchup}</div>
                  <div className="mt-0.5 font-mono text-xs text-ion-2">
                    {row.selection ?? "Members see the side and line"}
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                    Confidence
                  </div>
                  <div className="font-display text-2xl text-verify" data-testid="play-confidence">
                    {row.confidenceLabel}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {/* Zone 2 - passes */}
      {board.zone2.length > 0 ? (
        <section className="mt-6" data-testid="zone-2-passes">
          <h3 className="font-mono text-[11px] uppercase tracking-[0.18em] text-ion-1">
            Galaxy Picks - Transparent passes
          </h3>
          <div className="mt-3 grid gap-2">
            {/* C-178: the header above prints zone2.length, so the full board
                must render zone2.length rows. It used to hard-cap the list at
                24 while still printing 33 passes (production 2026-11-29), and
                the compact "See all N passes" link pointed here to a page that
                silently dropped nine reasons. A count a viewer can disprove by
                counting rows is the same misattribution C-177 fixed. Compact
                keeps its 6-row teaser; the link only promises what this page
                actually shows. */}
            {board.zone2.slice(0, compact ? 6 : board.zone2.length).map((row) => (
              <div
                key={row.gameId}
                className="flex flex-wrap items-baseline justify-between gap-2 rounded-xl border border-mineral bg-eclipse/50 px-4 py-3"
                data-testid="pass-row"
              >
                <span className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                  {row.sport ? (
                    <span className="rounded border border-mineral px-1.5 py-0.5 font-mono text-[9px] uppercase tracking-[0.14em] text-ion-2">
                      {row.sport}
                    </span>
                  ) : null}
                  <span className="text-sm font-semibold text-ion-white">{row.matchup}</span>
                </span>
                <span className="text-xs leading-relaxed text-ion-2">{row.reason}</span>
              </div>
            ))}
          </div>
          {compact && board.zone2.length > 6 ? (
            <Link href="/board" className="mt-3 inline-block font-mono text-xs text-verify">
              See all {board.zone2.length} passes on the board
            </Link>
          ) : null}
        </section>
      ) : null}

      {/* The law itself */}
      {!compact ? (
        <section className="mt-8 surface-card p-6" data-testid="staleness-law">
          <h3 className="font-mono text-[11px] uppercase tracking-[0.18em] text-ion-1">
            The staleness law
          </h3>
          <ul className="mt-3 list-disc space-y-1.5 pl-5 text-xs leading-relaxed text-ion-2">
            {STALENESS_LAW.map((rule) => (
              <li key={rule}>{rule}</li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}