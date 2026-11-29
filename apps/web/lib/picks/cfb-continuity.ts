/**
 * Week-over-week roster / QB continuity delta for NCAAF.
 *
 * Non-breaking companion to `depth-chart-continuity.ts` (which handles NFL
 * OL/DL/DB retention via nflverse). When prior or current snapshots contain
 * zero rows for a team, returns null with no synthetic fallback constant.
 */

export interface CfbSnapshotPlayer {
  readonly team: string;
  readonly position: string;
  readonly depthRank: number;
  readonly playerId?: string | null;
  readonly playerName: string;
}

export interface CfbContinuityResult {
  readonly qbStarterChanged: boolean | null;
  readonly offenseStarterRetentionDelta: number | null;
  readonly priorStarters: number;
  readonly currentStarters: number;
  readonly basis: "week_over_week_cfb_starter_retention";
}

function normalizeTeam(raw: string): string {
  return (raw ?? "").trim().toUpperCase();
}

function playerKey(row: CfbSnapshotPlayer): string {
  const pid = (row.playerId ?? "").trim();
  if (pid) return `id:${pid}`;
  return `name:${row.playerName.trim().toLowerCase().replace(/[^a-z0-9]+/g, " ")}`;
}

export function computeCfbContinuity(
  team: string,
  priorRows: readonly CfbSnapshotPlayer[],
  currentRows: readonly CfbSnapshotPlayer[],
): CfbContinuityResult {
  const target = normalizeTeam(team);
  const prior = priorRows.filter((r) => normalizeTeam(r.team) === target && r.depthRank === 1);
  const current = currentRows.filter((r) => normalizeTeam(r.team) === target && r.depthRank === 1);

  if (prior.length === 0 || current.length === 0) {
    return {
      qbStarterChanged: null,
      offenseStarterRetentionDelta: null,
      priorStarters: prior.length,
      currentStarters: current.length,
      basis: "week_over_week_cfb_starter_retention",
    };
  }

  const priorKeys = new Set(prior.map(playerKey));
  const currentKeys = new Set(current.map(playerKey));
  let retained = 0;
  for (const k of priorKeys) {
    if (currentKeys.has(k)) retained += 1;
  }

  const priorQbs = prior.filter((r) => r.position.trim().toUpperCase() === "QB").map(playerKey);
  const currentQbs = current.filter((r) => r.position.trim().toUpperCase() === "QB").map(playerKey);
  const qbStarterChanged =
    priorQbs.length > 0 && currentQbs.length > 0
      ? !priorQbs.some((q) => currentQbs.includes(q))
      : null;

  return {
    qbStarterChanged,
    offenseStarterRetentionDelta: Number((retained / priorKeys.size - 1).toFixed(4)),
    priorStarters: priorKeys.size,
    currentStarters: currentKeys.size,
    basis: "week_over_week_cfb_starter_retention",
  };
}
