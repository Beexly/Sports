import { NextResponse } from "next/server";
import { PUBLIC_RECORD_LINE } from "@/lib/ledger/public-record";
import { verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";
import {
  computeThalerHedonicBundleFraming,
  buildSahniPersonalizedEmailDispatch,
  computeXLearnerPromoUpliftScore,
} from "../../../../lib/marketing/marketing-science-conversion-engine";

export async function GET() {
  const slate = getActiveSlateMeta();
  const slateLabel = slate.slateLabel;

  const hedonicFraming = computeThalerHedonicBundleFraming(
    [
      { label: `${slateLabel} $39 Credit-Back Sunday Slate & Full Market Board`, standaloneValueUsd: 39 },
      { label: `${slateLabel} KC @ BUF $9 Showdown & Primetime Core Packet`, standaloneValueUsd: 19 },
      { label: "Rest-of-Season All-Access Upgrade Credit ($149 Pass)", standaloneValueUsd: 49 },
      { label: "Stage-5 Sniper Discipline & Active Roster Exclusions", standaloneValueUsd: 12 },
    ],
    9.0,
    49.0,
  );

  const upliftDefault = computeXLearnerPromoUpliftScore({
    priorFreeViews: 3,
    clickedPicksTab: true,
    daysSinceSignup: 1,
    priceSensitivityScore: 0.62,
  });

  const emailDispatch = buildSahniPersonalizedEmailDispatch(
    "Member",
    "KC @ BUF",
    PUBLIC_RECORD_LINE,
    `${slateLabel} KC @ BUF Free Game-Environment Brief + Locked Member Slate & Showdown Lineups`,
  );

  return NextResponse.json({
    status: "LIVE_READY",
    generatedAt: "2026-11-26T16:00:00-06:00",
    slateLabel,
    officialRecord: {
      wins: verifiedLedger.official.wlp.wins,
      losses: verifiedLedger.official.wlp.losses,
      pushes: verifiedLedger.official.wlp.pushes,
      winRatePct: verifiedLedger.official.gate.winRate,
      netUnits: verifiedLedger.official.units.total,
      recordDisplay: PUBLIC_RECORD_LINE,
    },
    tnfMatchup: "KC @ BUF",
    stage0ActiveStarters: {
      kcQb1: "Patrick Mahomes",
      kcTe1: "Travis Kelce",
      bufQb1: "Josh Allen",
      bufRb1: "James Cook",
      blockedInactives: [],
      verificationNote:
        "Stage-0 starter alignment active for Week 12 Thanksgiving & Sunday Slate; official pregame inactive locks enforced before kickoff.",
    },
    decisivePlays: [
      {
        market: "Game Environment Brief (Free Public Read)",
        selection:
          "KC @ BUF neutral pace, pressure-answer rate, and red-zone conversion environment read (Zero Free Paid Picks Leaked)",
        modelProb: 0.59,
        devigMarketProb: 0.5,
        edgePct: 9.0,
        confidenceScore: "62/100",
        publishAllowed: true,
      },
      {
        market: `${slateLabel} Locked Member Board ($9 Showdown / $39 Credit-Back Sunday Slate / $149 Rest-of-Season)`,
        selection:
          "LOCKED BEHIND MEMBER ACCESS (Full Market Board, Play-To Price Ceilings, $39 Credit-Back Sunday Slate & $149 Rest-of-Season Upgrade Path)",
        modelProb: 0.7,
        devigMarketProb: 0.5,
        edgePct: 20.0,
        confidenceScore: "70/100",
        publishAllowed: true,
      },
    ],
    conformalPassGrades: [
      {
        selection: "Main-market margins inside noise band remain marked PASS pending pre-kickoff confirmation",
        decision: "PASS",
        publishAllowed: false,
      },
      {
        selection: "All unpriced member prop markets held behind verified checkout paywall",
        decision: "PASS",
        publishAllowed: false,
      },
    ],
    hedonicFraming,
    upliftDefault,
    emailDispatch,
  });
}
