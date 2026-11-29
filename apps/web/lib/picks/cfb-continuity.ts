/**
 * Week-over-week offensive roster & QB continuity delta for NCAAF.
 *
 * Non-breaking companion to `depth-chart-continuity.ts` (which handles NFL
 * OL/DL/DB retention via nflverse). Strictly filters to offensive starter
 * positions so defensive/ST units never pollute `offenseStarterRetentionDelta`.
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
  readonly qbStatus: "UNCHANGED" | "CHANGED" | "CURRENT_QB_MISSING" | "NO_QB_SNAPSHOT";
  readonly offenseStarterRetentionDelta: number | null;
  readonly priorStarters: number;
  readonly currentStarters: number;
  readonly basis: "week_over_week_cfb_starter_retention";
}

const OFFENSE_POSITIONS = new Set([
  "QB",
  "RB",
  "FB",
  "WR",
  "TE",
  "OL",
  "OT",
  "OG",
  "LT",
  "LG",
  "C",
  "RG",
  "RT",
]);

const CFB_TEAM_ALIASES: Readonly<Record<string, string>> = {
  ARIZ: "ARI",
  CONN: "UCONN",
  LVILLE: "LOU",
  MASS: "UMASS",
  MIZZ: "MIZ",
  SJSU: "SJ",
  NMSU: "NMST",
};

export function normalizeCfbTeam(raw: string): string {
  const token = (raw ?? "").trim().toUpperCase().replace(/[^A-Z0-9]/g, "");
  return CFB_TEAM_ALIASES[token] ?? token;
}

function playerKey(row: CfbSnapshotPlayer): string | null {
  const pid = (row.playerId ?? "").trim();
  if (pid) return `id:${pid}`;
  const cleaned = (row.playerName ?? "")
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
  if (!cleaned) return null;
  return `name:${cleaned}`;
}

export function computeCfbContinuity(
  team: string,
  priorRows: readonly CfbSnapshotPlayer[],
  currentRows: readonly CfbSnapshotPlayer[],
): CfbContinuityResult {
  const target = normalizeCfbTeam(team);
  const isOffenseStarter = (r: CfbSnapshotPlayer): boolean =>
    normalizeCfbTeam(r.team) === target &&
    r.depthRank === 1 &&
    OFFENSE_POSITIONS.has((r.position ?? "").trim().toUpperCase());

  const prior = priorRows.filter(isOffenseStarter);
  const current = currentRows.filter(isOffenseStarter);

  if (prior.length === 0 || current.length === 0) {
    return {
      qbStarterChanged: null,
      qbStatus: "NO_QB_SNAPSHOT",
      offenseStarterRetentionDelta: null,
      priorStarters: prior.length,
      currentStarters: current.length,
      basis: "week_over_week_cfb_starter_retention",
    };
  }

  const priorKeys = new Set(prior.map(playerKey).filter((k): k is string => k !== null));
  const currentKeys = new Set(current.map(playerKey).filter((k): k is string => k !== null));
  if (priorKeys.size === 0 || currentKeys.size === 0) {
    return {
      qbStarterChanged: null,
      qbStatus: "NO_QB_SNAPSHOT",
      offenseStarterRetentionDelta: null,
      priorStarters: priorKeys.size,
      currentStarters: currentKeys.size,
      basis: "week_over_week_cfb_starter_retention",
    };
  }

  let retained = 0;
  for (const k of priorKeys) {
    if (currentKeys.has(k)) retained += 1;
  }

  const priorQbs = prior
    .filter((r) => r.position.trim().toUpperCase() === "QB")
    .map(playerKey)
    .filter((k): k is string => k !== null);
  const currentQbs = current
    .filter((r) => r.position.trim().toUpperCase() === "QB")
    .map(playerKey)
    .filter((k): k is string => k !== null);

  let qbStarterChanged: boolean | null = null;
  let qbStatus: CfbContinuityResult["qbStatus"] = "NO_QB_SNAPSHOT";
  if (priorQbs.length > 0 && currentQbs.length === 0) {
    qbStarterChanged = true;
    qbStatus = "CURRENT_QB_MISSING";
  } else if (priorQbs.length > 0 && currentQbs.length > 0) {
    qbStarterChanged = !priorQbs.some((q) => currentQbs.includes(q));
    qbStatus = qbStarterChanged ? "CHANGED" : "UNCHANGED";
  }

  return {
    qbStarterChanged,
    qbStatus,
    offenseStarterRetentionDelta: Number((retained / priorKeys.size - 1).toFixed(4)),
    priorStarters: priorKeys.size,
    currentStarters: currentKeys.size,
    basis: "week_over_week_cfb_starter_retention",
  };
}
