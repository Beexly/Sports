/**
 * Selects a balanced 4-player mid-tier starter preview (QB4, RB4, WR4, TE4) for logged-out visitors.
 */

export type PreviewPosition = "QB" | "RB" | "WR" | "TE";

export interface DfsPreviewCandidate {
  readonly id: string;
  readonly name: string;
  readonly pos: string;
  readonly team: string;
  readonly opp: string;
  readonly salary: number;
  readonly proj: number;
  readonly status: string;
  readonly floor?: number;
  readonly ceiling?: number;
  readonly projOwn?: number;
}

export interface DfsPreviewEntry<T extends DfsPreviewCandidate = DfsPreviewCandidate> {
  readonly pos: PreviewPosition;
  readonly rank: number;
  readonly rankLabel: string;
  readonly player: T;
}

const PREVIEW_POSITIONS: readonly PreviewPosition[] = ["QB", "RB", "WR", "TE"];
const EXCLUDED_PREVIEW_STATUSES = new Set([
  "O",
  "OUT",
  "IR",
  "D",
  "DOUBTFUL",
  "Q",
  "QUESTIONABLE",
  "BYE",
  "SUSP",
  "SUSPENDED",
  "PUP",
]);

function isHealthyPreviewCandidate(player: DfsPreviewCandidate): boolean {
  const st = (player.status || "").trim().toUpperCase();
  if (EXCLUDED_PREVIEW_STATUSES.has(st)) return false;
  return player.salary > 0 && player.proj > 0;
}

export function selectDfsMidTierPreview<T extends DfsPreviewCandidate>(
  players: readonly T[],
  targetRank = 4,
): DfsPreviewEntry<T>[] {
  const boundedTarget = Math.max(2, Math.floor(targetRank));
  const out: DfsPreviewEntry<T>[] = [];

  for (const pos of PREVIEW_POSITIONS) {
    const eligible = players
      .filter((p) => p.pos.trim().toUpperCase() === pos && isHealthyPreviewCandidate(p))
      .sort(
        (a, b) =>
          b.proj - a.proj || b.salary - a.salary || a.name.localeCompare(b.name),
      );

    if (eligible.length === 0) continue;

    // Never surface #1 overall plays in the free preview when at least 2 starters exist.
    const rawIdx = Math.min(boundedTarget - 1, eligible.length - 1);
    const chosenIdx = eligible.length >= 2 ? Math.max(1, rawIdx) : 0;
    const rank = chosenIdx + 1;
    out.push({
      pos,
      rank,
      rankLabel: `${pos}${rank}`,
      player: eligible[chosenIdx]!,
    });
  }

  return out;
}
