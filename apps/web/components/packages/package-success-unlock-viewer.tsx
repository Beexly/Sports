"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import type { CoachGameWriteup } from "@/lib/writeups/coach-writeup-engine";
import { sanitizePlainFootballText } from "@/lib/writeups/coach-writeup-engine";
import type { VerifiedMemberSniperDelivery } from "@/lib/packages/member-sniper-card-server";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import { capturePostHogFunnelEvent } from "@/lib/telemetry/posthog-client";

export interface PackageSuccessUnlockViewerProps {
  readonly packageSlug: string;
  readonly packageTitle: string;
  readonly sessionId: string | null;
  readonly whopToken: string | null;
  readonly initialUnlocked: boolean;
  readonly initialMemberSlate: VerifiedMemberSniperDelivery | null;
  readonly initialWriteups: readonly CoachGameWriteup[];
}

interface UnlockApiResponse {
  readonly unlocked?: boolean;
  readonly error?: string;
  readonly writeups?: readonly CoachGameWriteup[];
  readonly memberSlate?: VerifiedMemberSniperDelivery;
}

const eyebrow = "font-numerals text-[11px] uppercase tracking-[0.22em]";

function formatOdds(american: number): string {
  return american > 0 ? `+${american}` : `${american}`;
}

export function PackageSuccessUnlockViewer({
  packageSlug,
  packageTitle,
  sessionId,
  whopToken,
  initialUnlocked,
  initialMemberSlate,
  initialWriteups,
}: PackageSuccessUnlockViewerProps) {
  const [unlocked, setUnlocked] = useState<boolean>(initialUnlocked);
  const [memberSlate, setMemberSlate] = useState<VerifiedMemberSniperDelivery | null>(
    initialMemberSlate,
  );
  const [writeups, setWriteups] = useState<readonly CoachGameWriteup[]>(initialWriteups);
  const [loading, setLoading] = useState<boolean>(false);
  const [statusNote, setStatusNote] = useState<string | null>(null);
  const trackedRef = useRef(false);

  const probeUnlock = useCallback(async () => {
    setLoading(true);
    setStatusNote(null);
    try {
      const res = await fetch("/api/packages/unlock", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({
          package: packageSlug,
          ...(sessionId ? { sessionId } : {}),
          ...(whopToken ? { whopToken } : {}),
        }),
      });
      const body = (await res.json().catch(() => ({}))) as UnlockApiResponse;
      if (res.ok && body.unlocked === true) {
        setUnlocked(true);
        if (body.memberSlate) setMemberSlate(body.memberSlate);
        if (Array.isArray(body.writeups) && body.writeups.length > 0) {
          setWriteups(body.writeups);
        }
      } else if (!initialUnlocked) {
        setStatusNote(
          body.error ||
            "Payment confirmation is still syncing from Stripe or Whop. Wait a few seconds and retry verification, or sign in with your purchase email.",
        );
      }
    } catch {
      if (!initialUnlocked) {
        setStatusNote(
          "Could not reach the verification endpoint right now. Please retry in a moment.",
        );
      }
    } finally {
      setLoading(false);
    }
  }, [initialUnlocked, packageSlug, sessionId, whopToken]);

  useEffect(() => {
    // Sync unlock cookie and hydrate latest pack delivery when payment params or cookies exist.
    if (sessionId || whopToken || initialUnlocked) {
      void probeUnlock();
    }
  }, [initialUnlocked, probeUnlock, sessionId, whopToken]);

  useEffect(() => {
    if (unlocked && !trackedRef.current) {
      trackedRef.current = true;
      capturePostHogFunnelEvent("checkout_completed", {
        path: "/packages/success",
        packageSlug,
        package_slug: packageSlug,
        package_name: packageTitle,
      });
    }
  }, [packageSlug, packageTitle, unlocked]);

  if (!unlocked) {
    const hasPaymentParam = Boolean(sessionId || whopToken);
    return (
      <section
        data-testid="package-success-pending"
        className="mt-8 border border-mineral bg-eclipse p-6 sm:p-8"
      >
        <p className={`${eyebrow} text-plasma`}>
          {hasPaymentParam ? "Payment Verification Pending" : "Verification Token Needed"}
        </p>
        <h2 className="mt-2 font-display text-2xl text-ion-white sm:text-3xl">
          {hasPaymentParam
            ? `Confirming access for ${packageTitle}`
            : "Complete or verify your pack purchase"}
        </h2>
        <p className="mt-3 max-w-2xl text-sm leading-6 text-ion-1">
          {statusNote ||
            (hasPaymentParam
              ? "Your checkout return arrived and we are verifying the paid session receipt."
              : "No active Stripe session_id or Whop membership token was attached to this URL. If you already completed checkout, sign in with your purchase email or open your pack from the storefront.")}
        </p>

        <div className="mt-6 flex flex-wrap gap-3">
          <button
            type="button"
            onClick={() => void probeUnlock()}
            disabled={loading}
            className="bg-plasma px-5 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.18em] text-plasma-ink transition-opacity disabled:opacity-60"
          >
            {loading ? "Checking Receipt..." : "Retry Verification"}
          </button>
          <Link
            href="/picks"
            className="border border-mineral bg-carbon px-5 py-2.5 font-numerals text-xs uppercase tracking-[0.18em] text-ion-white transition-colors hover:border-plasma"
          >
            View Picks Desk -&gt;
          </Link>
          <Link
            href="/packages"
            className="border border-mineral bg-carbon px-5 py-2.5 font-numerals text-xs uppercase tracking-[0.18em] text-ion-white transition-colors hover:border-plasma"
          >
            All Pick Packages -&gt;
          </Link>
          <Link
            href="/record"
            className="border border-mineral bg-carbon px-5 py-2.5 font-numerals text-xs uppercase tracking-[0.18em] text-ion-1 transition-colors hover:border-plasma"
          >
            Verified Record -&gt;
          </Link>
        </div>
      </section>
    );
  }

  const sniperPlays = memberSlate?.sniperPlays ?? [];
  const sgpConstructions = memberSlate?.sgpConstructions ?? [];
  const crossGameParlays = memberSlate?.crossGameParlays ?? [];
  const props360 = memberSlate?.props360Summary ?? null;
  const activeSlateLabel = getActiveSlateMeta().slateLabel;

  return (
    <div data-testid="package-success-unlocked" className="mt-8 space-y-8">
      {/* Order Confirmation Banner */}
      <section className="border border-verify/50 bg-verify/10 p-6 sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className={`${eyebrow} text-verify`}>Order Confirmed - Instant Member Access</p>
            <h2 className="mt-2 font-display text-2xl text-ion-white sm:text-3xl">
              {packageTitle} Unlocked
            </h2>
          </div>
          {memberSlate?.merkleRoot ? (
            <span className="border border-verify/40 bg-obsidian px-3 py-1.5 font-numerals text-xs uppercase tracking-[0.14em] text-verify">
              Receipt {memberSlate.merkleRoot.slice(0, 12)}
            </span>
          ) : null}
        </div>
        <p className="mt-3 max-w-3xl text-sm leading-6 text-ion-1">
          Your device unlock cookie is saved and your {activeSlateLabel} member card, 360 prop
          projections, correlated parlay constructions, and game-by-game coach writeups are open
          below.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link
            href="/picks"
            className="bg-verify px-4 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-plasma-ink"
          >
            Open Full Picks Card -&gt;
          </Link>
          <Link
            href="/ev"
            className="border border-verify/60 bg-obsidian px-4 py-2.5 font-numerals text-xs font-semibold uppercase tracking-[0.16em] text-verify"
          >
            Open Live +EV Scanner -&gt;
          </Link>
          <Link
            href="/fantasy/dfs"
            className="border border-mineral bg-carbon px-4 py-2.5 font-numerals text-xs uppercase tracking-[0.16em] text-ion-white"
          >
            Open DFS Lineups -&gt;
          </Link>
          <Link
            href="/record"
            className="border border-mineral bg-carbon px-4 py-2.5 font-numerals text-xs uppercase tracking-[0.16em] text-ion-1"
          >
            Verified Record -&gt;
          </Link>
        </div>
      </section>

      {/* Section 1: Official Member Sniper Plays */}
      <section className="border border-mineral bg-eclipse p-6 sm:p-8">
        <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-4">
          <div>
            <p className={`${eyebrow} text-plasma`}>Official Member Play Card</p>
            <h3 className="mt-1 font-display text-2xl text-ion-white">
              Verified {activeSlateLabel} Member Releases ({sniperPlays.length})
            </h3>
          </div>
          <span className="font-numerals text-xs uppercase tracking-[0.14em] text-ion-2">
            Strict &lt;= 1 Play Per Game
          </span>
        </div>

        {sniperPlays.length > 0 ? (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {sniperPlays.map((play) => (
              <div key={play.pickId} className="border border-mineral bg-carbon p-5">
                <div className="flex items-center justify-between gap-2 font-numerals text-xs uppercase tracking-[0.14em]">
                  <span className="text-plasma">{play.matchup}</span>
                  <span className="text-verify">
                    Conviction {play.confidence} - {play.units}
                  </span>
                </div>
                <p className="mt-2 font-display text-xl text-ion-white">
                  {play.selection} ({formatOdds(play.americanOdds)})
                </p>
                <p className="mt-2 font-numerals text-[11px] uppercase tracking-[0.14em] text-ion-2">
                  {play.market} -{" "}
                  {play.environment === "indoor_dome"
                    ? "Indoor Dome"
                    : play.environment === "outdoor"
                      ? "Outdoor"
                      : play.environment}{" "}
                  - Kickoff{" "}
                  {play.kickoffUtc || "Scheduled"}
                </p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-4 text-sm text-ion-1">
            No additional single-slate plays are pending right now; passing preserves bankroll when
            prices move past our playable thresholds.
          </p>
        )}
      </section>

      {/* Section 2: 360-Degree Player Prop Projections */}
      {props360 && props360.highlights.length > 0 ? (
        <section className="border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-4">
            <div>
              <p className={`${eyebrow} text-plasma`}>360-Degree Prop Board</p>
              <h3 className="mt-1 font-display text-2xl text-ion-white">
                Player Prop Median &amp; Range Projections ({props360.totalProjections} Tracked)
              </h3>
            </div>
            <span className="font-numerals text-xs uppercase tracking-[0.14em] text-ion-2">
              {props360.gamesCovered} Matchups Covered
            </span>
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            {props360.highlights.map((prop, idx) => (
              <div
                key={`${prop.player}_${prop.market}_${idx}`}
                className="border border-mineral/80 bg-carbon p-4"
              >
                <div className="flex items-center justify-between gap-2 font-numerals text-xs uppercase tracking-[0.14em]">
                  <span className="text-ion-2">
                    {prop.matchup} - {prop.team} {prop.position}
                  </span>
                  <span className="text-plasma">{prop.confidence}</span>
                </div>
                <p className="mt-1.5 font-semibold text-ion-white">
                  {prop.player} - {prop.market}
                </p>
                <p className="mt-1 font-numerals text-xs text-verify">
                  Median {prop.medianProjection} (25th-75th range: {prop.rangeLow} to{" "}
                  {prop.rangeHigh})
                </p>
                <p className="mt-1 text-xs text-ion-1">{prop.matchupRead}</p>
              </div>
            ))}
          </div>
        </section>
      ) : null}

      {/* Section 3: Correlated SGP & Cross-Game Parlay Constructions */}
      <section className="border border-mineral bg-eclipse p-6 sm:p-8">
        <div className="border-b border-mineral pb-4">
          <p className={`${eyebrow} text-plasma`}>Correlated Multi-Leg Desk</p>
          <h3 className="mt-1 font-display text-2xl text-ion-white">
            Same-Game &amp; Cross-Game Parlay Constructions
          </h3>
        </div>
        {sgpConstructions.length > 0 || crossGameParlays.length > 0 ? (
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            {[...sgpConstructions, ...crossGameParlays].map((ticket) => (
              <div key={ticket.id} className="border border-mineral bg-carbon p-5">
                <div className="flex items-center justify-between gap-2 font-numerals text-xs uppercase tracking-[0.14em]">
                  <span className="text-plasma">{ticket.matchup}</span>
                  <span className="text-verify">
                    {ticket.marketOdds} - {ticket.confidence}
                  </span>
                </div>
                <p className="mt-2 font-display text-lg text-ion-white">{ticket.title}</p>
                <ul className="mt-3 space-y-1.5 text-xs text-ion-1">
                  {ticket.legs.map((leg, lIdx) => (
                    <li key={`${ticket.id}_leg_${lIdx}`}>
                      - {leg.selection} ({leg.confidence})
                    </li>
                  ))}
                </ul>
                <p className="mt-3 text-xs leading-5 text-ion-2">{ticket.rationale}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-4 text-sm leading-6 text-ion-1">
            Official single-leg member releases carry the highest standalone edge on today&apos;s
            board; multi-leg parlay tickets are withheld whenever sportsbook same-game pricing
            applies heavy correlation vig. Check the Live +EV Scanner at /ev for correlated two-leg
            pick&apos;em slips.
          </p>
        )}
      </section>

      {/* Section 4: Active Slate Coach Writeups */}
      {writeups.length > 0 ? (
        <section className="border border-mineral bg-eclipse p-6 sm:p-8">
          <div className="border-b border-mineral pb-4">
            <p className={`${eyebrow} text-plasma`}>Game-by-Game Film &amp; Trench Dossiers</p>
            <h3 className="mt-1 font-display text-2xl text-ion-white">
              Active Slate Coach Writeups ({writeups.length} Games)
            </h3>
          </div>
          <div className="mt-5 space-y-4">
            {writeups.map((w) => (
              <article key={w.id} className="border border-mineral/80 bg-carbon p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h4 className="font-display text-xl text-ion-white">{w.matchup}</h4>
                  <span className="font-numerals text-xs uppercase tracking-[0.14em] text-ion-2">
                    Side {w.sideTotalCall.sideConfidence} - Total {w.sideTotalCall.totalConfidence}
                  </span>
                </div>
                <p className="mt-2 text-xs leading-5 text-ion-1">
                  {sanitizePlainFootballText(w.schemeMatchup.coverageShell)}
                </p>
                <p className="mt-1.5 text-xs leading-5 text-ion-1">
                  {sanitizePlainFootballText(w.schemeMatchup.personnelTendencies)}
                </p>
                <p className="mt-2 font-numerals text-[11px] text-ion-2">
                  {sanitizePlainFootballText(w.schemeMatchup.notes)}
                </p>
              </article>
            ))}
          </div>
        </section>
      ) : null}
    </div>
  );
}
