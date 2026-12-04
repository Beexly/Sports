import { NextResponse } from "next/server";
import { PUBLIC_RECORD_LINE } from "@/lib/ledger/public-record";
import { verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import {
  computeThalerHedonicBundleFraming,
  buildSahniPersonalizedEmailDispatch,
  computeXLearnerPromoUpliftScore,
} from "../../../../lib/marketing/marketing-science-conversion-engine";

/**
 * Storefront framing probe (historically the "Thursday conversion pack").
 *
 * This endpoint is NOT a picks surface and must never read like one. The prior
 * version shipped a hardcoded matchup ("KC @ BUF") plus invented market prices
 * -- modelProb 0.59 / 0.70 against a 0.50 "de-vigged" probability, 9% and 20%
 * edges, `publishAllowed: true` -- on a public, unauthenticated URL days after
 * that game had been played. AGENTS.md bans all three: zero fake data on public
 * surfaces, no claimed edge above the 12% quarantine band, and no hardcoded
 * Week strings when ACTIVE_SLATE_META resolves the slate.
 *
 * It now derives the window from the live slate calendar, returns no market
 * probabilities or edges at all, and marks every row `publishAllowed: false`.
 * The only math it computes is the marketing-science framing, which is a
 * deterministic function of the labels below and carries no sports claim.
 */
export const dynamic = "force-dynamic";

export async function GET() {
  const slate = getActiveSlateMeta();
  const slateLabel = slate.slateLabel;

  const rawHedonicFraming = computeThalerHedonicBundleFraming(
    [
      { label: `${slateLabel} ${slate.tnfMatchup} Primetime Showdown ($19)`, standaloneValueUsd: 19 },
      { label: `${slateLabel} Sunday Full-Slate Pack ($29)`, standaloneValueUsd: 29 },
      { label: "GSE Pro Founding Membership ($39/mo)", standaloneValueUsd: 39 },
      { label: "Rest-of-Season All-Access Upgrade Credit ($149 Pass)", standaloneValueUsd: 49 },
    ],
    29.0,
    49.0,
  );

  const hedonicFraming = {
    ...rawHedonicFraming,
    prospectTheoryLossAvoidanceHeadline: `Stage-5 Pass Discipline on ${slate.matchupsSummary}: skip divergence traps and inactive-roster mispricing ahead of kickoff.`,
  };

  const upliftDefault = computeXLearnerPromoUpliftScore({
    priorFreeViews: 3,
    clickedPicksTab: true,
    daysSinceSignup: 1,
    priceSensitivityScore: 0.62,
  });

  const rawEmailDispatch = buildSahniPersonalizedEmailDispatch(
    "Member",
    slate.matchupsSummary,
    PUBLIC_RECORD_LINE,
    `${slateLabel} free game-environment read + sealed member board`,
  );

  const emailDispatch = {
    ...rawEmailDispatch,
    subjectLine: `Member, ${slateLabel} active board: why our ${PUBLIC_RECORD_LINE} ledger stays selective on ${slate.matchupsSummary}`,
    previewText: `Stage-0 roster exclusions verified across ${slate.matchupsSummary} at /packages and /record.`,
    bodyMarkdown: `Hey Member,\n\nActive slate window: **${slateLabel}** (${slate.matchupsSummary}).\n\nOfficial settled record: **${PUBLIC_RECORD_LINE}** (recomputed at /record).\n\nCurrent live storefront offers:\n- **$29 Sunday Full-Slate Pack** (3-8 selective Sniper plays max, $39 credit-back option)\n- **$19 ${slate.tnfMatchup} Primetime Showdown** (single-game dossier + prop & SGP card)\n- **$39/mo GSE Pro Founding Membership** (+EV Scanner, Sniper 5 & DK DFS)\n\nInspect passed markets and sealed member cards at /packages before kickoff.`,
  };

  return NextResponse.json({
    status: "FRAMING_ONLY",
    generatedAt: new Date().toISOString(),
    slateLabel,
    slateWindowLabel: slate.slateWindowLabel,
    tnfMatchup: slate.tnfMatchup,
    officialRecord: {
      wins: verifiedLedger.official.wlp.wins,
      losses: verifiedLedger.official.wlp.losses,
      pushes: verifiedLedger.official.wlp.pushes,
      winRatePct: verifiedLedger.official.gate.winRate,
      netUnits: verifiedLedger.official.units.total,
      recordDisplay: PUBLIC_RECORD_LINE,
    },
    // No starter or inactive claims are made here: depth charts and inactives
    // are Stage 0's job on the picks surface, not a marketing endpoint's.
    stage0ActiveStarters: null,
    publishingNote:
      "Nothing is published from this endpoint. Picks and prices live on /picks behind the Stage-5 gate; this route only reports storefront framing math.",
    decisivePlays: [],
    conformalPassGrades: [
      {
        selection: "No selection is offered or implied by this endpoint",
        decision: "PASS",
        publishAllowed: false,
      },
    ],
    hedonicFraming,
    upliftDefault,
    emailDispatch,
  });
}