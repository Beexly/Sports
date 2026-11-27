import { db } from "@sports/db";

export const GRADED_PICK_RESULTS = new Set<string>(["WIN", "LOSS", "PUSH"]);

export type ReceiptLookupResult =
  | {
      readonly ok: true;
      readonly data: VerifiedReceiptCardData;
    }
  | {
      readonly ok: false;
      readonly status: 400 | 403 | 404;
      readonly error: string;
    };

export interface VerifiedReceiptCardData {
  readonly pickId: string;
  readonly gameId: string;
  readonly sportName: string;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly awayScore: number;
  readonly homeScore: number;
  readonly statusLabel: "STATUS_FINAL";
  readonly selection: string;
  readonly pickType: string;
  readonly lineLabel: string;
  readonly confidenceLabel: string;
  readonly result: "WIN" | "LOSS" | "PUSH";
  readonly settledDateIso: string;
  readonly receiptHashShort: string | null;
}

export function isStatusFinalGame(status: string | null | undefined): boolean {
  if (!status) return false;
  const upper = status.trim().toUpperCase();
  return upper === "FINAL" || upper === "STATUS_FINAL";
}

function formatLineLabel(pickType: string, line: number): string {
  if (pickType === "MONEYLINE") {
    const rounded = Math.round(line);
    return rounded > 0 ? `+${rounded}` : `${rounded}`;
  }
  if (pickType === "SPREAD") {
    return line > 0 ? `+${line}` : `${line}`;
  }
  return `${line}`;
}

export async function loadVerifiedFinalReceipt(params: {
  readonly pickId?: string | null;
  readonly gameId?: string | null;
}): Promise<ReceiptLookupResult> {
  const pickId = (params.pickId ?? "").trim();
  const gameId = (params.gameId ?? "").trim();
  if (!pickId && !gameId) {
    return {
      ok: false,
      status: 400,
      error: "Provide pickId or gameId.",
    };
  }

  const pick = await db.pick.findFirst({
    where: pickId ? { id: pickId } : { gameId },
    orderBy: [{ settledAt: "desc" }, { generatedAt: "desc" }],
    select: {
      id: true,
      gameId: true,
      pickType: true,
      selection: true,
      line: true,
      confidence: true,
      result: true,
      settledAt: true,
      isPublished: true,
      isBootstrap: true,
      game: {
        select: {
          status: true,
          homeTeamName: true,
          awayTeamName: true,
          homeScore: true,
          awayScore: true,
          sport: {
            select: {
              name: true,
            },
          },
        },
      },
      proofReceipt: {
        select: {
          contentHash: true,
        },
      },
    },
  });

  if (!pick) {
    return {
      ok: false,
      status: 404,
      error: "Verified receipt not found.",
    };
  }

  if (
    !isStatusFinalGame(pick.game.status) ||
    pick.game.homeScore === null ||
    pick.game.awayScore === null
  ) {
    return {
      ok: false,
      status: 403,
      error: "Receipt cards are strictly restricted to STATUS_FINAL settled games.",
    };
  }
  if (!pick.isPublished) {
    return {
      ok: false,
      status: 403,
      error: "Receipt cards are restricted to published picks.",
    };
  }
  if (pick.isBootstrap) {
    return {
      ok: false,
      status: 403,
      error: "Bootstrap seed picks are excluded from verified receipt cards.",
    };
  }
  if (!GRADED_PICK_RESULTS.has(pick.result) || !pick.settledAt) {
    return {
      ok: false,
      status: 403,
      error: "Receipt cards require a graded settled outcome.",
    };
  }

  const clampedConfidence = Math.max(0, Math.min(100, Math.round(pick.confidence)));

  return {
    ok: true,
    data: {
      pickId: pick.id,
      gameId: pick.gameId,
      sportName: pick.game.sport.name,
      awayTeam: pick.game.awayTeamName,
      homeTeam: pick.game.homeTeamName,
      awayScore: pick.game.awayScore,
      homeScore: pick.game.homeScore,
      statusLabel: "STATUS_FINAL",
      selection: pick.selection,
      pickType: pick.pickType,
      lineLabel: formatLineLabel(pick.pickType, pick.line),
      confidenceLabel: `${clampedConfidence}/100`,
      result: pick.result as "WIN" | "LOSS" | "PUSH",
      settledDateIso: pick.settledAt.toISOString().slice(0, 10),
      receiptHashShort: pick.proofReceipt?.contentHash
        ? pick.proofReceipt.contentHash.slice(0, 12)
        : null,
    },
  };
}
