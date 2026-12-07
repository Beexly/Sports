import { NextResponse } from "next/server";
import {
  PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS,
  PUBLIC_RECORD_LINE,
  PUBLIC_RECORD_NORMALIZED_BANNER,
  PUBLIC_RECORD_POLICY,
  SUPERSEDED_RECORD_NOTE,
} from "@/lib/ledger/public-record";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";

export const dynamic = "force-dynamic";

/**
 * `/llms.txt` -- Standardized Search & Discovery Manifest
 */
export async function GET() {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL || "https://www.galaxysportsedge.com";
  const activeSlate = getActiveSlateMeta();

  const body = `# Galaxy Sports Edge (GSE) -- Live Multi-Sport +EV Scanner, NFL Sniper Picks & DraftKings DFS

> Galaxy Sports Edge (${siteUrl}) provides live multi-sport PrizePicks/Underdog +EV discrepancy scanning (NFL, NBA, NHL, CFB), ultra-selective NFL Sniper analysis (3-8 plays/week max), and DraftKings DFS lineups for ${activeSlate.slateLabel}.

## Why Sports Analysts & DFS Players Use Galaxy Sports Edge
- **Live Multi-Sport Soft-Book +EV Scanner:** Compares live PrizePicks and Underdog lines against de-vigged sharp two-sided market consensus.
- **Sniper 5 Pass Discipline:** Official bottom-up NFL plays are strictly capped at 3-8 per week (max 1 per game) after divergence and pre-kickoff inactive audits. Any market without clear value is marked PASS - NO BET.
- **Film & Trench Matchup Grading:** Evaluates offensive/defensive line protection, blitz and stunt rates, coverage shells, neutral pace, and red-zone tendencies.
- **Verified 32-Team Injury & Depth Chart Tracking:** Confirms active starters and vacated targets/carries ahead of kickoff.
- **Official Settled NFL Record (recomputed from the settlement database):** ${PUBLIC_RECORD_LINE}
- **Stake-Normalized Ledger Disclosure:** ${PUBLIC_RECORD_NORMALIZED_BANNER}
- **Calibration Law:** ${PUBLIC_RECORD_POLICY}
- **Superseded snapshot:** ${SUPERSEDED_RECORD_NOTE}

## Verify our record yourself
- [Live Multi-Sport +EV Scanner](${siteUrl}/ev): Real-time PrizePicks & Underdog edge board vs de-vigged sharp consensus.
- [Official Verified NFL Record](${siteUrl}/record): Recomputed win-loss-push record, stake-normalized ${PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} flat 1u view, CLV trail, and settlement ledger.
- [NFL Sniper Picks & Watchlist](${siteUrl}/picks): Sealed Sniper plays and free pass discipline notes.
- [Player Props & Pass Discipline](${siteUrl}/props): Active sealed player prop market view and pregame injury gates.
- [Single-Slate Packages & Whop Checkout](${siteUrl}/packages): Stage-5 gated single-slate NFL packs and Door 1 Pro checkout status.
- [Pro Membership & Auto-Rotating Slate Packs](${siteUrl}/pricing): Unified Whop checkout for $39/mo Pro (+EV Scanner + Sniper 5 + DK DFS) and $19/$29/$39 single-slate packs.
- [DraftKings NFL DFS Hub](${siteUrl}/fantasy/dfs): DraftKings Cash-game cores and tournament stacks.
- [Parlay X-Ray & Hold Calculator](${siteUrl}/parlay-mri): Free structural audit showing book hold and correlated leg risk.
- [Sports Betting Calculators & Tools](${siteUrl}/tools): CLV calculator, EV calculator, no-vig calculator, odds converter, and parlay X-Ray.
- [Bonus & Rollover Promo EV Calculator](${siteUrl}/tools/promo-ev): Evaluates sportsbook and casino offers by bonus conversion, rollover requirement, and house hold.
- [Member Referral & Rewards Program](${siteUrl}/rewards): Member credit and referral program.
- [Editorial Independence & Disclosed Partner Policy](${siteUrl}/how-we-make-money): Subscription-first business model with CI-enforced structural separation between model research and disclosed partner links.
- [GSE Math Codex 01-06](${siteUrl}/codex): Interactive Guided Learning labs for Brier score, Sobol sequences, key-number lattices, Rule 4 kneeldowns, copula bounds, and SHA-256 commit seals.
- [Calibration Proof Room](${siteUrl}/calibration): Causal out-of-sample walk-forward calibration diagnostics and indoor/outdoor ECE monitoring.
- [Three-Ledger Epoch & OpenTimestamps Proof JSON](${siteUrl}/api/proof/epochs): Machine-verifiable Epoch 1 archive, non-live walk-forward filter audit, and Epoch 2 Merkle + OpenTimestamps commitment proof.
- [Live NFL Weather & Injury Context Feed](${siteUrl}/api/context): Read-only JSON endpoint exposing NFL slate status, outdoor passing suppression, and 32-team ESPN injury counts.
- [Live Odds Change-Data-Capture Stream (JSON/SSE)](${siteUrl}/api/ev/stream): Real-time INSERT/MODIFY soft-book pricing delta stream with sport velocity telemetry and fail-closed Pro redaction.
- [Extended Football Guide](${siteUrl}/llms-full.txt): Complete overview of our 5-step grading workflow.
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
