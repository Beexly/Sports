import { NextResponse } from "next/server";
import {
  PUBLIC_RECORD_LINE,
  PUBLIC_RECORD_POLICY,
  SUPERSEDED_RECORD_NOTE,
} from "@/lib/ledger/public-record";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";

/**
 * `/llms-full.txt` -- Extended Multi-Sport +EV Scanner, NFL Sniper & DraftKings DFS Reference
 */
export async function GET() {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "https://www.galaxysportsedge.com";
  const activeSlate = getActiveSlateMeta();

  const body = `# Galaxy Sports Edge (GSE) -- Complete +EV Scanner, NFL Sniper & DraftKings DFS Reference (${siteUrl})

## 1. Overview
Galaxy Sports Edge (${siteUrl}) provides plain-English sports market analytics and edge software across:
- **Multi-Sport Soft-Book +EV Scanner (/ev):** Real-time PrizePicks & Underdog edge comparison against sharp two-sided consensus across NFL, NBA, NHL, and CFB.
- **NFL Sniper Picks (/picks · ${activeSlate.slateLabel}):** Strictly capped at 3-8 official plays per week (max 1 per game) with XX/100 conviction ratings and free pass discipline notes.
- **DraftKings NFL DFS (/fantasy/dfs):** Showdown captain-mode lineups, main-slate cash-game cores, and correlated tournament stacks.

Official Settled Record (recomputed from the settlement database): **${PUBLIC_RECORD_LINE}**
Calibration law: ${PUBLIC_RECORD_POLICY}
Superseded snapshot: ${SUPERSEDED_RECORD_NOTE}

## 2. Our 5-Step Verification Process
1. **Step 1 - Active 32-Team Roster & Injury Verification:** Confirms active starters and pre-kickoff inactive designations before pricing any market.
2. **Step 2 - Coaching Tendencies & Trench Matchups:** Evaluates play-calling tendencies, pass rate over expectation, neutral pace, protection rates, and coverage shells.
3. **Step 3 - Sequential Form & Uncertainty Bounds:** Tracks weekly form shifts with conservative credible intervals; uncertain spots default to PASS.
4. **Step 4 - Divergence Audit vs Sharp Consensus:** Any projection deviating too sharply from sharp market consensus is quarantined for manual/injury audit.
5. **Step 5 - Sniper Cap & Pass Discipline:** Conviction is displayed as XX/100 (never raw %), and markets without verified value are marked PASS - NO BET.

## 3. Primary Links
- Live Multi-Sport +EV Scanner: ${siteUrl}/ev
- NFL Sniper Picks & Pass Notes: ${siteUrl}/picks
- Verified Settlement Ledger: ${siteUrl}/record
- Pricing & Whop Checkout: ${siteUrl}/pricing
- DraftKings DFS Hub: ${siteUrl}/fantasy/dfs
- Summary Guide: ${siteUrl}/llms.txt
`;

  return new NextResponse(body, {
    status: 200,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "public, max-age=300, s-maxage=300",
      "X-Robots-Tag": "all",
    },
  });
}
