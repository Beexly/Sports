/**
 * Server-side loader for the two-doctrines board.
 *
 * One seam for /, /board, /picks and /api/board so the four surfaces can never
 * drift. STALENESS_LAW: a load failure is NOT an error page - it composes the
 * PASS doctrine with a resting board. No "temporarily unavailable" anywhere.
 *
 * Confidence on Zone 1 plays is public doctrine (WP-5): every PLAY shows its
 * integer XX/100 to every viewer. The paid selection/line stays gated by the
 * viewer's real canSeePremiumPicks entitlement, redacted server-side.
 */

import type { Entitlements } from "@sports/types";
import { getEntitlements } from "@sports/types";
import { loadBoardState, type BoardStatePayload, type BoardStateRow } from "./state";
import { loadBoardPasses, type BoardPassesPayload, type PassListRow } from "./passes";
import { composeDoctrineBoard, type DoctrineBoard } from "./staleness-law";
import { loadVerifiedWeek12SovereignSlate } from "@/lib/slate/sovereign-week12-loader";
import { sealedPacketState } from "@/lib/slate/sealed-pack-freshness";

/**
 * Chow/ESS & Sovereign 5-Gate Zone-1 Filter:
 * Quarantines un-gated <=56/100 DB filler rows (e.g., 55/100 MLS/NHL/NBA/CFB
 * single-book echoes) out of Zone 1 (`publishedToday`) into `gatedTodayRows`
 * so zero unverified filler plays ever surface on /, /board, /picks, or /api/board.
 */
function quarantineUngatedFillerFromState(
  state: BoardStatePayload | null,
): BoardStatePayload | null {
  if (!state) return null;
  const keptPublished: BoardStateRow[] = [];
  const demotedToPass: BoardStateRow[] = [];

  for (const row of state.data.publishedToday) {
    const conf = typeof row.confidence === "number" ? Math.round(row.confidence) : 0;
    if (conf <= 56) {
      demotedToPass.push({
        ...row,
        status: "GATED_TODAY",
        gateReason:
          row.gateReason ??
          "Pass discipline: projection sits inside the conservative uncertainty interval and fails the minimum conviction threshold.",
      });
    } else {
      keptPublished.push(row);
    }
  }

  if (demotedToPass.length === 0) return state;

  return {
    ...state,
    data: {
      ...state.data,
      openPicks: keptPublished.length,
      gatedToday: state.data.gatedToday + demotedToPass.length,
      publishedToday: keptPublished,
      gatedTodayRows: [...demotedToPass, ...state.data.gatedTodayRows],
    },
  };
}

export async function loadDoctrineBoard(
  viewerEntitlements?: Entitlements,
): Promise<DoctrineBoard> {
  const base = viewerEntitlements ?? getEntitlements("FREE");
  const doctrineEntitlements: Entitlements = { ...base, canSeeConfidence: true };

  let state: Awaited<ReturnType<typeof loadBoardState>> | null = null;
  let passes: Awaited<ReturnType<typeof loadBoardPasses>> | null = null;
  try {
    state = await loadBoardState(new Date(), doctrineEntitlements);
  } catch {
    state = null; // PASS doctrine, never an outage page
  }
  try {
    passes = await loadBoardPasses(new Date(), { includeNoBetDetail: false });
  } catch {
    passes = null;
  }

  const sanitizedState = quarantineUngatedFillerFromState(state);

  // Merge verified Sovereign V61 Week 12 documented passes when execution_receipt passes G1..G5
  // AND the packet is still pre-kickoff. A pass row for a game that has already
  // kicked off is history, not a current evaluation, and the staleness law says
  // stale rows leave the board rather than sit in the live pass lane.
  let mergedPasses: BoardPassesPayload | null = passes;
  try {
    const sovereignSlate = loadVerifiedWeek12SovereignSlate();
    const packetLive =
      sovereignSlate !== null &&
      sealedPacketState(sovereignSlate.execution_receipt.primary_matchup) === "PRE_KICKOFF";
    if (sovereignSlate && packetLive && sovereignSlate.documented_passes.length > 0) {
      const sovereignPassRows: PassListRow[] = sovereignSlate.documented_passes.map((p) => ({
        id: p.gameId,
        gameId: p.gameId,
        matchup: `${p.matchup} (${p.selection})`,
        sport: "NFL",
        edgeIndex: null,
        reason: p.rationale,
        evaluatedAt: sovereignSlate.generated_at,
      }));
      const existing = passes?.data.passes ?? [];
      mergedPasses = {
        data: {
          date: passes?.data.date ?? sovereignSlate.generated_at.slice(0, 10),
          passes: [...sovereignPassRows, ...existing],
        },
        meta: passes?.meta ?? { isSampleData: false },
      };
    }
  } catch {
    // Fail closed: if Sovereign execution_receipt fails verification, never inject unverified rows.
  }

  return composeDoctrineBoard({
    state: sanitizedState,
    passes: mergedPasses,
    viewerCanSeeSelection: base.canSeePremiumPicks === true,
  });
}