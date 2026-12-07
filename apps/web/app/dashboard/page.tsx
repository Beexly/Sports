import Link from "next/link";
import { auth } from "@/lib/auth";
import { db, isStubMode, isDemoPicksEnabled } from "@sports/db";
import { resolveEffectivePerformanceGate } from "@/lib/ops/effective-performance-gate";
import { getReadinessGates } from "@sports/prediction-engine";
import { evaluatePublicPerformancePolicy } from "@/lib/performance/public-performance-policy";
import { loadPublicClvPolicy } from "@/lib/performance/public-clv-policy";
import { publicRateOrNull } from "@/lib/ledger/display-guard";

import { RiskDisclosure } from "@/components/ui/risk-disclosure";
import { BillingNoticeBanner } from "@/components/ui/billing-notice-banner";
import { ManageSubscriptionButton } from "@/components/ui/manage-subscription-button";
import { SignOutButton } from "@/components/auth/sign-out-button";
import { getBillingNotice } from "@/lib/billing/notice";
import { getUserEntitlements } from "@/lib/entitlements";
import { reconcileUserEntitlement } from "@/lib/billing/reconcile-entitlements";
import { BRAND_NAME } from "@/lib/brand";
import { getCurrentPricingPhase } from "@/lib/pricing/pricing-phases";
import { NUMERIC_TEXT_CLASS } from "@/lib/format/stat";
import { subDays, format, startOfDay, endOfDay } from "date-fns";
import { comparePicksByRanking } from "@/lib/ranking/sort-key";
import { PICK_GRADE_LABELS, RISK_LEVEL_LABELS, type PickGrade, type RiskLevel } from "@sports/types";
import {
  isBookmakerConsensusClaim,
} from "@/lib/claims/public-consensus-claim";
import {
  consensusSliceFromResolved,
  loadPublishTimeConsensusByPickId,
  type PublishTimeConsensusResolved,
} from "@/lib/claims/load-publish-time-consensus";
import { projectPublicConsensusReasoning } from "@/lib/claims/project-public-consensus-reasoning";

export const dynamic = "force-dynamic";

type TodayPick = {
  id: string;
  gameId: string;
  pickType: "SPREAD" | "MONEYLINE" | "TOTAL" | string;
  selection: string;
  line: number;
  confidence: number;
  edgeScore: number;
  pickGrade: PickGrade;
  riskLevel: RiskLevel;
  reasoningShort: string;
  isFeatured: boolean;
  result: string;
  generatedAt: Date;
  factorBreakdown?: unknown;
  consensusPct?: number | null;
  bookmakerCount?: number;
  dataFreshnessAt?: Date | string | null;
  ingestionRunId?: string | null;
  signalSnapshot?: { bookmakerCount: number } | null;
  /** Mint-time book-set evidence resolved for the fail-closed binder. */
  consensusResolved?: PublishTimeConsensusResolved | null;
  /** Projected short reasoning after binder (null when unbound consensus). */
  publicReasoningShort?: string | null;
  consensusEvidence?: string | null;
  game: {
    homeTeamName: string;
    awayTeamName: string;
    commenceTime: Date;
    sport: { name: string };
  };
};

export default async function DashboardPage({
  searchParams,
}: {
  searchParams?: { upgraded?: string };
}) {
  const session = await auth();

  if (!session?.user?.id) {
    return (
      // <main id="main-content"> — the signed-in branch below already renders
      // one, but this gate branch (what an expired session actually lands on)
      // did not, leaving the root layout's "Skip to content" link pointing at
      // nothing (WCAG 2.4.1). Semantics only; no visual delta.
      <main
        id="main-content"
        className="flex min-h-screen items-center justify-center bg-obsidian text-ion-1"
      >
        <div className="rounded-2xl border border-mineral bg-carbon/60 p-8 text-center">
          <h1 className="text-2xl font-black tracking-tight text-ion-white">Sign in required</h1>
          <p className="mt-2 text-sm text-ion-1">
            The customer dashboard requires an authenticated session.
          </p>
          <Link
            href="/auth/signin?callbackUrl=/dashboard"
            className="mt-5 inline-block rounded-xl bg-plasma px-5 py-2 text-sm font-semibold text-plasma-ink transition-colors hover:bg-plasma-glow"
          >
            Continue to sign in
          </Link>
        </div>
      </main>
    );
  }

  const user = session.user;
  const gates = getReadinessGates();
  const effectivePerf = await resolveEffectivePerformanceGate();
  const recentSince = subDays(new Date(), 14);
  const stubMode = isStubMode();
  const demoActive = isDemoPicksEnabled() && stubMode;

  // Production seed-row exclusion (defense-in-depth), mirroring
  // lib/dashboard/load-performance.ts. The dev seed tags rows with
  // modelVersion="v5.0.0-seed"; in production there should be zero, but these
  // inline counts feed the member-facing Today's Picks list and the canonical
  // settled/win/loss/push totals, so a stray seed row must not leak into them.
  // Empty spread in dev/test → behavior unchanged.
  const excludeSeedInProd =
    process.env.NODE_ENV === "production"
      ? { NOT: { modelVersion: "v5.0.0-seed" } }
      : {};

  // Self-healing backstop for a slow/failed billing webhook. When the member has
  // just returned from Stripe checkout (?upgraded=true), positively confirm their
  // live Stripe subscription and grant the paid tier NOW, before we read
  // entitlements below — so access is immediate even if the webhook never landed.
  // Strictly confirm-or-grant: it never revokes on this surface and never throws.
  if (searchParams?.upgraded === "true") {
    await reconcileUserEntitlement(user.id);
  }

  // Server-side tier gate (rule #3): FREE members see their 1 daily FREE
  // pick without confidence; PRO+ sees the full slate with confidence.
  const entitlements = await getUserEntitlements(user.id, user.email);
  const phaseName = getCurrentPricingPhase().name;

  const [
    todayPicks,
    todayPicksCount,
    canonicalSettledCount,
    canonicalWins,
    canonicalLosses,
    canonicalPushes,
    canonicalVoids,
    canonicalPendingCount,
    bootstrapSettledCount,
    recentTotalCount,
    recentBootstrapCount,
    billingNotice,
  ] = await Promise.all([
    db.pick
      .findMany({
        where: {
          isPublished: true,
          isBootstrap: false,
          ...excludeSeedInProd,
          generatedAt: { gte: startOfDay(new Date()), lte: endOfDay(new Date()) },
          ...(entitlements.canSeePremiumPicks ? {} : { tier: "FREE" }),
        },
        include: {
          game: { include: { sport: { select: { name: true } } } },
          signalSnapshot: { select: { bookmakerCount: true } },
        },
        orderBy: [{ generatedAt: "desc" }],
        take: entitlements.canSeePremiumPicks ? 24 : (entitlements.dailyPickLimit ?? 1),
      })
      .then(async (rows) => {
        const limited = [...rows]
          .sort(comparePicksByRanking)
          .slice(0, entitlements.canSeePremiumPicks ? 6 : (entitlements.dailyPickLimit ?? 1)) as TodayPick[];
        const resolved = await loadPublishTimeConsensusByPickId(
          limited.map((pick) => ({
            id: pick.id,
            gameId: pick.gameId,
            pickType: (pick.pickType as "SPREAD" | "MONEYLINE" | "TOTAL"),
            generatedAt: pick.generatedAt,
            bookmakerCount:
              pick.signalSnapshot?.bookmakerCount ?? pick.bookmakerCount ?? 0,
            ingestionRunId: pick.ingestionRunId ?? null,
          })),
        );
        return limited.map((pick) => {
          const mint = resolved.get(pick.id) ?? null;
          const bookmakerCount =
            pick.signalSnapshot?.bookmakerCount ?? pick.bookmakerCount ?? 0;
          const projected = projectPublicConsensusReasoning(
            pick.reasoningShort,
            consensusSliceFromResolved(mint, {
              consensusPct: pick.consensusPct,
              bookmakerCount,
              dataFreshnessAt: pick.dataFreshnessAt,
            }),
            {
              scrubConfidence: true,
              canSeeConfidence: entitlements.canSeeConfidence,
            },
          );
          return {
            ...pick,
            consensusResolved: mint,
            publicReasoningShort: projected.text,
            consensusEvidence: projected.consensusEvidence,
          };
        });
      })
      .catch(() => [] as unknown[]) as Promise<TodayPick[]>,
    db.pick
      .count({
        where: {
          isPublished: true,
          ...excludeSeedInProd,
          generatedAt: { gte: startOfDay(new Date()), lte: endOfDay(new Date()) },
        },
      })
      .catch(() => 0),
    db.pick
      .count({
        where: {
          result: { in: ["WIN", "LOSS", "PUSH"] },
          isPublished: true,
          isBootstrap: false,
          ...excludeSeedInProd,
        },
      })
      .catch(() => 0),
    db.pick.count({ where: { result: "WIN", isPublished: true, isBootstrap: false, ...excludeSeedInProd } }).catch(() => 0),
    db.pick.count({ where: { result: "LOSS", isPublished: true, isBootstrap: false, ...excludeSeedInProd } }).catch(() => 0),
    db.pick.count({ where: { result: "PUSH", isPublished: true, isBootstrap: false, ...excludeSeedInProd } }).catch(() => 0),
    db.pick.count({ where: { result: "VOID", isPublished: true, isBootstrap: false, ...excludeSeedInProd } }).catch(() => 0),
    db.pick.count({ where: { result: "PENDING", isPublished: true, isBootstrap: false, ...excludeSeedInProd } }).catch(() => 0),
    db.pick
      .count({
        where: {
          result: { in: ["WIN", "LOSS", "PUSH"] },
          isPublished: true,
          isBootstrap: true,
        },
      })
      .catch(() => 0),
    db.pick.count({ where: { generatedAt: { gte: recentSince } } }).catch(() => 0),
    db.pick.count({ where: { generatedAt: { gte: recentSince }, isBootstrap: true } }).catch(() => 0),
    getBillingNotice(user.id),
  ]);

  // Loaded independently, not folded into the Promise.all array above: that
  // array's correctness already depends on strict positional ordering
  // (documented failure mode — see dashboard-load-performance.test.ts), and
  // the CLV policy has its own dedicated loader. Fail OPEN to the same
  // gated/NOT_READY shape on a DB error rather than losing the whole page.
  const clvPolicy = await loadPublicClvPolicy(db, {
    canExposePerformanceStats: effectivePerf.canExposePerformanceStats,
    minGradedForPublic: gates.minSettledPicksForLearning,
  }).catch(() => null);

  const performancePolicy = evaluatePublicPerformancePolicy({
    canExposePerformanceStats: effectivePerf.canExposePerformanceStats,
    minSettledPicksForLearning: gates.minSettledPicksForLearning,
    canonicalSettledCount,
    bootstrapCount: bootstrapSettledCount,
    pendingCount: canonicalPendingCount,
    canonicalWins,
    canonicalLosses,
    canonicalPushes,
    canonicalVoids,
    recentTotalCount,
    recentBootstrapCount,
    clv: clvPolicy,
  });

  const performanceVisible = performancePolicy.canExposePerformanceStats;
  const headline = performancePolicy.headlineMetric;
  // Neither number renders unless coverage, a bound, CLV, and walk-forward
  // lineage are all present. This page does not have the last two, so both
  // stay withheld. The policy still computes them for operators.
  const guardedWinRate = publicRateOrNull({
    label: "win rate",
    valuePct: performanceVisible ? performancePolicy.publicWinRate : null,
    fired: performancePolicy.canonicalWins,
    eligible: performancePolicy.eligibleForRateCount,
    lowerBound:
      performancePolicy.publicWinRateCiLowPct == null
        ? null
        : {
            method: "clopper-pearson",
            value: performancePolicy.publicWinRateCiLowPct / 100,
          },
    clv: null,
    provenance: null,
  });
  const recordDisplay = performanceVisible ? performancePolicy.publicRecord : "Collecting…";
  const winRateDisplay = guardedWinRate !== null ? `${guardedWinRate}%` : "—";
  const winRateHighlight = guardedWinRate !== null && guardedWinRate >= 55;
  const winRateSubtext = guardedWinRate !== null ? performancePolicy.publicWinRateCiLabel : null;
  const guardedHeadline = publicRateOrNull({
    label: "beat the close",
    valuePct: headline.kind === "CLV_BEAT_CLOSE" ? headline.beatCloseRatePct : null,
    fired: headline.gradedSampleSize,
    eligible: headline.gradedSampleSize,
    lowerBound:
      headline.beatCloseCiLowPct == null
        ? null
        : { method: "wilson", value: headline.beatCloseCiLowPct / 100 },
    clv: null,
    provenance: null,
  });
  const headlineText =
    guardedHeadline !== null
      ? headline.label
      : "Closing-line performance is still accruing. No headline number is shown before it can be honestly backed.";

  return (
    <div className="flex min-h-screen flex-col bg-obsidian">
      <header className="border-b border-mineral/60 bg-obsidian/80 backdrop-blur-sm">
        <div className="mx-auto flex h-14 max-w-5xl items-center justify-between px-4 sm:px-6">
          <Link href="/" className="text-sm font-semibold text-ion-white">
            {BRAND_NAME}
          </Link>
          <nav className="flex flex-wrap items-center justify-end gap-x-4 gap-y-1 text-xs text-ion-2">
            {user.role === "ADMIN" && (
              <Link
                href="/cockpit"
                className="inline-flex min-h-11 items-center py-2 font-semibold text-orbital-cyan hover:text-ion-white"
              >
                Founder Cockpit
              </Link>
            )}
            <Link href="/picks" className="inline-flex min-h-11 items-center py-2 hover:text-ion-white">Picks</Link>
            <Link href="/performance" className="inline-flex min-h-11 items-center py-2 hover:text-ion-white">Performance</Link>
            <Link href="/pricing" className="inline-flex min-h-11 items-center py-2 hover:text-ion-white">Pricing</Link>
            <span aria-hidden="true" className="hidden text-mineral-hi sm:inline">|</span>
            <span className="max-w-[45vw] truncate text-ion-2">{user.email}</span>
            <SignOutButton />
          </nav>
        </div>
      </header>

      <main id="main-content" className="flex-1 px-4 py-10 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-5xl">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="font-mono text-xs uppercase tracking-[0.22em] text-orbital-cyan">
                Member dashboard
              </p>
              <h1 className="mt-2 text-2xl font-black tracking-tight text-ion-white">
                {user.name ? `Welcome back, ${user.name.split(" ")[0]}` : "Dashboard"}
              </h1>
              <p className="mt-1 text-sm text-ion-2">{user.email}</p>
            </div>
            <div className="flex items-center gap-2">
              {demoActive && (
                <span
                  data-testid="dashboard-sample-mode"
                  aria-label="Sample mode: picks are deterministic samples, not live data"
                  className="rounded-md bg-caution/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-caution"
                  title="Stub mode + demo samples: picks shown are deterministic samples, not live model output."
                >
                  Sample mode
                </span>
              )}
              <span className="rounded-full bg-titanium px-3 py-1 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-ion-1">
                {user.role === "ADMIN" ? "Admin" : "Member"}
              </span>
            </div>
          </div>

          {demoActive && <SampleDataBanner />}

          {/* Purchase-success moment: Stripe checkout returns to
              /dashboard?upgraded=true. One-time (URL-param-driven) banner that
              confirms the locked founding rate and points at what just unlocked.
              First-session activation is the strongest churn lever. */}
          {/* The success banner is gated on the RESOLVED entitlement, not the URL
              param: a buyer whose webhook is still retrying (or who typed the URL)
              must never be told access is live when the board will show the free
              tier. The pending state below is what they see instead. */}
          {searchParams?.upgraded === "true" && entitlements.tier === "FREE" && (
            <div
              data-testid="upgrade-pending-banner"
              className="mb-6 rounded-xl border border-ion-2/50 bg-ion-2/10 p-5"
            >
              <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-ion-1">
                Payment received. Activating your plan.
              </p>
              <p className="mt-2 text-sm font-semibold text-ion-white">
                Your access is being confirmed with the payment processor.
              </p>
              <p className="mt-1 text-xs leading-relaxed text-ion-1">
                This usually completes within a minute. Refresh this page; if it still shows
                the free tier after a few minutes, reply to your receipt email or use the
                contact page and we will confirm it by hand.
              </p>
            </div>
          )}
          {searchParams?.upgraded === "true" && entitlements.tier !== "FREE" && (
            <div
              data-testid="upgrade-success-banner"
              className="mb-6 rounded-xl border border-verify/50 bg-verify/10 p-5"
            >
              <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-verify">
                Subscription active
              </p>
              <p className="mt-2 text-sm font-semibold text-ion-white">
                You&apos;re in, at the {phaseName} rate, locked for the life of your
                subscription.
              </p>
              <p className="mt-1 text-xs leading-relaxed text-ion-1">
                {entitlements.tier === "FANTASY"
                  ? "The fantasy suite is now live on your account."
                  : "Confidence scores, the full factor trail, and line movement are now live on every pick."}
                {entitlements.tier === "ELITE"
                  ? " Email and push alerts on your followed picks, delivered when they grade, are included with Elite."
                  : ""}
              </p>
              <Link
                href="/picks"
                className="mt-3 inline-flex rounded-lg bg-verify px-4 py-2 text-xs font-semibold text-obsidian transition-colors hover:bg-verify/80"
              >
                See today&apos;s board →
              </Link>
            </div>
          )}

          {billingNotice && <BillingNoticeBanner notice={billingNotice} />}

          {entitlements.tier !== "FREE" && (
            <div
              data-testid="billing-management-section"
              className="mb-6 rounded-2xl border border-mineral-hi bg-carbon/80 p-6"
            >
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                  Billing
                </h2>
              </div>
              <p className="mb-4 text-sm text-ion-2">
                Update your card, change your plan, or cancel your subscription
                anytime via the Stripe customer portal.
              </p>
              <div className="w-full max-w-xs">
                <ManageSubscriptionButton />
              </div>
            </div>
          )}

          {performanceVisible && (
            <div
              data-testid="performance-headline"
              className="mb-4 rounded-xl border border-mineral bg-carbon/60 p-4"
            >
              <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-ion-2">
                Headline
              </p>
              <p className={`mt-1.5 text-sm text-ion-white ${NUMERIC_TEXT_CLASS}`}>{headlineText}</p>
            </div>
          )}

          <div className="mb-2 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <StatCard label="Today's Picks" value={todayPicksCount.toString()} />
            <StatCard label="Verified Record" value={recordDisplay} />
            <StatCard label="Win Rate" value={winRateDisplay} highlight={winRateHighlight} subtext={winRateSubtext} />
            <StatCard
              label="Tier"
              value={
                user.role === "ADMIN"
                  ? "Admin"
                  : entitlements.tier.charAt(0) + entitlements.tier.slice(1).toLowerCase()
              }
            />
          </div>

          {!performanceVisible && (
            <p
              data-testid="dashboard-performance-collecting"
              className="mb-6 rounded-lg border border-mineral bg-carbon/40 px-4 py-3 text-xs leading-relaxed text-ion-2"
            >
              {performancePolicy.publicMessage}
            </p>
          )}
          {performanceVisible && (
            <p className="mb-6 text-xs text-ion-2">
              Only fully-settled verified picks are counted. Pushes are
              reported separately. Pending and early-period picks are
              excluded.
            </p>
          )}

          {/* Today's picks list, the focal region: what matters now. */}
          <section className="mb-6 rounded-2xl border border-mineral-hi bg-carbon/80 p-6">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Today's picks
              </h2>
              <Link
                href="/picks"
                className="font-mono text-[11px] uppercase tracking-[0.14em] text-orbital-cyan transition-colors hover:text-orbital-cyan-glow"
              >
                View all →
              </Link>
            </div>
            {todayPicks.length === 0 ? (
              <p className="py-6 text-center text-sm text-ion-2">
                No picks published yet today. The board fills in as games clear
                the model. Check back closer to game time.
              </p>
            ) : (
              <ul className="divide-y divide-mineral/60">
                {todayPicks.map((p) => (
                  <PickRow key={p.id} pick={p} showConfidence={entitlements.canSeeConfidence} />
                ))}
              </ul>
            )}
          </section>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-2xl border border-mineral bg-carbon/60 p-6">
              <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Quick links
              </h2>
              <nav className="flex flex-col gap-1">
                {[
                  { href: "/picks", label: "Today's Picks" },
                  { href: "/performance", label: "Performance" },
                  { href: "/pricing", label: "View Plans" },
                  { href: "/blog", label: "Analysis Blog" },
                ].map(({ href, label }) => (
                  <Link
                    key={href}
                    href={href}
                    className="flex items-center justify-between rounded-lg px-3 py-2 text-sm text-ion-1 transition-colors hover:bg-titanium hover:text-ion-white"
                  >
                    {label}
                    <span aria-hidden="true" className="text-ion-2">{`→`}</span>
                  </Link>
                ))}
              </nav>
            </section>

            <section className="rounded-2xl border border-mineral bg-carbon/60 p-6">
              <h2 className="mb-3 font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Where we are
              </h2>
              <p className="text-sm leading-relaxed text-ion-1">{performancePolicy.publicMessage}</p>
              <p className="mt-3 text-xs leading-relaxed text-ion-2">
                Pick generation, ingestion, and settlement are running.
                Your verified record will populate as canonical picks
                settle. We do not publish a win rate until we have a
                meaningful sample.
              </p>
              <p
                data-testid="dashboard-last-sync"
                className="mt-3 font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2"
              >
                As of {format(new Date(), "MMM d, yyyy · h:mm a")}
              </p>
            </section>
          </div>

          <div className="mt-8">
            <RiskDisclosure variant="card" includePastPerformance />
          </div>
        </div>
      </main>
    </div>
  );
}

function SampleDataBanner() {
  return (
    <div
      data-testid="sample-data-banner"
      role="status"
      aria-live="polite"
      className="mb-4 flex items-start gap-3 rounded-xl border border-caution/40 bg-caution/10 p-3 text-xs"
    >
      <span className="mt-0.5 rounded-md bg-caution/15 px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-caution">
        Sample data
      </span>
      <p className="flex-1 text-caution/90 leading-relaxed">
        These picks are deterministic samples shown while live ingestion is
        being wired up. They never settle, they never count toward a
        verified record, and no win-rate claim is published from them.
      </p>
    </div>
  );
}

/**
 * Confidence ladder (DESIGN.md): 80–100 plasma · 65–79 orbital cyan ·
 * 50–64 ultraviolet · <50 silver. Presentation-only mapping — the number
 * itself is always rendered beside the bar (color is never the sole encoding).
 */
function confidenceBarClass(confidence: number): string {
  if (confidence >= 80) return "bg-plasma/70";
  if (confidence >= 65) return "bg-plasma/40";
  if (confidence >= 50) return "bg-ion-1/50";
  return "bg-ion-3/50";
}

function PickRow({ pick, showConfidence }: { pick: TodayPick; showConfidence: boolean }) {
  const homeAway = `${pick.game.awayTeamName} @ ${pick.game.homeTeamName}`;
  // Fail-closed: consensus claims only surface when mint-time book-set binds
  // (same path as /api/picks). Confidence bars stay either way (SOLVE).
  const short =
    pick.publicReasoningShort !== undefined
      ? pick.publicReasoningShort
      : isBookmakerConsensusClaim(pick.reasoningShort)
        ? null
        : pick.reasoningShort;
  const evidence = pick.consensusEvidence ?? null;
  return (
    <li className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
      <div className="min-w-0 flex-1">
        <p className="truncate text-sm font-medium text-ion-white">
          <span
            data-testid="dashboard-sport-pill"
            className="mr-2 rounded bg-titanium px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-ion-2"
          >
            {pick.game.sport.name}
          </span>
          {pick.selection}
          {pick.isFeatured && (
            <span className="ml-2 rounded bg-plasma/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-plasma-glow">
              Featured
            </span>
          )}
        </p>
        <p className="truncate text-xs text-ion-2">
          {homeAway} ·{" "}
          <span className={NUMERIC_TEXT_CLASS}>
            {format(pick.game.commenceTime, "h:mm a")}
          </span>
        </p>
        {short ? (
          <p className="truncate text-xs text-ion-2" data-testid="dashboard-reasoning-short">
            {short}
          </p>
        ) : null}
        {evidence ? (
          <p
            data-testid="dashboard-consensus-evidence"
            className="truncate font-mono text-[10px] uppercase tracking-[0.14em] text-ion-2"
          >
            {evidence}
          </p>
        ) : null}
        {showConfidence && (
          <div
            data-testid="confidence-bar"
            aria-label={`Model confidence ${pick.confidence} out of 100 (selection score, not a win probability)`}
            className="mt-1 h-1 w-full overflow-hidden rounded-full bg-titanium"
          >
            <div
              className={`h-full ${confidenceBarClass(pick.confidence)}`}
              style={{ width: `${Math.max(0, Math.min(100, pick.confidence))}%` }}
            />
          </div>
        )}
      </div>
      <div className="flex shrink-0 flex-col items-end gap-1 text-right">
        <GradeBadge grade={pick.pickGrade} />
        {/* A score out of 100, never a percent: "%" reads as a win probability,
            which this heuristic is not (the >= 80 tail is measured inverted).
            Same rule as components/picks/pick-card.tsx. */}
        {showConfidence ? (
          <span className={`text-xs text-ion-2 ${NUMERIC_TEXT_CLASS}`}>
            {pick.confidence}/100
          </span>
        ) : (
          <Link
            href="/pricing"
            className="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-ultraviolet-glow underline-offset-4 hover:underline"
          >
            Conf · Pro
          </Link>
        )}
        {showConfidence && pick.edgeScore > 0 && (
          <span
            data-testid="edge-score"
            aria-label={`Edge score ${pick.edgeScore.toFixed(1)}`}
            className={`rounded bg-verify/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-verify ${NUMERIC_TEXT_CLASS}`}
          >
            +{pick.edgeScore.toFixed(1)} edge
          </span>
        )}
        <span className={`font-mono text-[10px] uppercase tracking-[0.14em] ${RISK_LEVEL_LABELS[pick.riskLevel].color}`}>
          {RISK_LEVEL_LABELS[pick.riskLevel].label}
        </span>
      </div>
    </li>
  );
}

function GradeBadge({ grade }: { grade: PickGrade }) {
  const info = PICK_GRADE_LABELS[grade];
  return (
    <span
      className={["rounded-full px-2 py-0.5 text-xs font-bold", info.color, info.bgColor].join(" ")}
    >
      {info.label}
    </span>
  );
}

function StatCard({
  label,
  value,
  highlight,
  subtext,
}: {
  label: string;
  value: string;
  highlight?: boolean;
  subtext?: string | null;
}) {
  return (
    <div className="rounded-xl border border-mineral bg-carbon/60 p-4">
      <p className="font-mono text-[11px] font-semibold uppercase tracking-[0.16em] text-ion-2">{label}</p>
      <p className={`mt-1.5 text-2xl font-bold ${NUMERIC_TEXT_CLASS} ${highlight ? "text-orbital-cyan" : "text-ion-white"}`}>{value}</p>
      {subtext && <p className={`mt-1 text-[11px] text-ion-2 ${NUMERIC_TEXT_CLASS}`}>{subtext}</p>}
    </div>
  );
}
