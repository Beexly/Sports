export interface SnapshotMeta {
  season: number;
  week: number;
  generatedUtc: string;
  sourceLabel: string;
  slateGames: number;
  notes: string;
}

export type TdPriceStatus = "QUOTED" | "LISTED_NO_QUOTE" | "NOT_QUOTED";

export interface TdPlayerRow {
  playerId: string;
  name: string;
  team: string;
  opp: string;
  matchup: string;
  pos: "QB" | "RB" | "WR" | "TE";
  homeAway: "H" | "A";
  env: "IN" | "OUT";
  slates: string[];
  dkSalary: number | null;
  impliedTeamTotal: number | null;
  impDiff: number | null;
  anytimeTdProb: number;
  firstTdProb: number;
  twoPlusTdProb: number;
  anytimeBookOdds: number | null;
  firstTdBookOdds: number | null;
  twoPlusTdBookOdds: number | null;
  vegasAnytimeProb: number | null;
  vegasFirstTdProb: number | null;
  vegasTwoPlusTdProb: number | null;
  vegasShareTeamBudgetPct: number;
  anytimeEdgePct: number | null;
  firstTdEdgePct: number | null;
  twoPlusEdgePct: number | null;
  priceStatus: TdPriceStatus;
  rzCarries: number;
  rzTargets: number;
  inside5: number;
  rzTds: number;
  rzTouchesL2: number;
  rzTouchesL4: number;
  rzTouchesL8: number;
  tdsPerGameL4: number;
  tdsPerGameL8: number;
  tdsPerGameL16: number;
  tdsPerGameSeason: number;
  defTdRankL2: number;
  defTdRankL4: number;
  defTdRankSeason: number;
  confidence: number;
  injuryStatus: string | null;
}

export interface TdReportSnapshot {
  meta: SnapshotMeta;
  slates: string[];
  teams: string[];
  rows: TdPlayerRow[];
}

export type PropMarketType =
  | "Pass Yds"
  | "Rush Yds"
  | "Rec Yds"
  | "Receptions"
  | "Pass Att"
  | "Pass TDs"
  | "Anytime TD";

export interface PropFactorBreakdown {
  hitRate: number;
  trend: number;
  matchupDvp: number;
  usage: number;
  environment: number;
  lineMove: number;
}

export type RoleShiftBadge =
  | "ROLE_EXPANDED"
  | "STALE_UNDER_TRAP"
  | "WEAPONS_DEPLETED"
  | "WEATHER_WIND_SHOCK";

export interface PropHitRateRow {
  id: string;
  playerId: string;
  name: string;
  team: string;
  opp: string;
  matchup: string;
  pos: "QB" | "RB" | "WR" | "TE";
  book: string;
  propType: PropMarketType;
  line: number;
  openLine: number | null;
  recommendedSide: "OVER" | "UNDER";
  bestOdds: number | null;
  l5Hits: number;
  l5Games: number;
  l5Rate: number;
  l10Hits: number;
  l10Games: number;
  l10Rate: number;
  seasonHits: number;
  seasonGames: number;
  seasonRate: number;
  lastGameVal: number | null;
  seasonAvg: number;
  modelProjection: number;
  confidence: number;
  evPct: number;
  edgePct: number;
  factorBreakdown: PropFactorBreakdown;
  roleShiftBadge?: RoleShiftBadge;
  situationalNote?: string;
  vacatedTeammates?: string[];
  lastSnapPct?: number;
  snapDeltaPct?: number;
}

export interface PropsHitRatesSnapshot {
  meta: SnapshotMeta;
  propTypes: PropMarketType[];
  books: string[];
  teams: string[];
  rows: PropHitRateRow[];
}

export interface OwnershipSlateMeta {
  id: string;
  label: string;
  gameType: "Classic" | "Showdown";
  gameCount: number;
}

export interface OwnershipRow {
  slateId: string;
  slateLabel: string;
  gameType: "Classic" | "Showdown";
  rosterSlot: string;
  playerId: string;
  name: string;
  team: string;
  opp: string;
  pos: string;
  salary: number;
  projection: number;
  projOwnPct: number;
  actualOwnPct: number | null;
  leverageScore: number;
  valuePerK: number;
}

export interface OwnershipSnapshot {
  meta: SnapshotMeta;
  slates: OwnershipSlateMeta[];
  rows: OwnershipRow[];
}

export type DvpDepthRole = "QB" | "RB1" | "RB2" | "WR1" | "WR2" | "WR3" | "TE1";

export interface NetDvpTeamRow {
  team: string;
  posDepth: DvpDepthRole;
  gamesPlayed: number;
  rawFpAllowedPerGame: number;
  netFpDiffPerGame: number;
  rawRank: number;
  netRank: number;
  passYdsAllowedPg: number;
  rushYdsAllowedPg: number;
  recYdsAllowedPg: number;
  tdsAllowedPg: number;
  nextOpponent: string | null;
}

export interface NetDvpSnapshot {
  meta: SnapshotMeta;
  positions: DvpDepthRole[];
  rows: NetDvpTeamRow[];
}

export type SnapWindowKey = "Season" | "L4" | "Last Week";

export interface SnapWindowMetrics {
  games: number;
  snaps: number;
  teamSnaps: number;
  snapPct: number;
  netSnapDiff: number;
  fpPerSnap: number;
  snapPerThousandSalary: number | null;
  carryPerSnap: number;
  targetPerSnap: number;
  recPerSnap: number;
}

export interface SnapCountRow {
  playerId: string;
  name: string;
  team: string;
  opp: string;
  pos: "QB" | "RB" | "WR" | "TE";
  depthRank: 1 | 2 | 3;
  slates: string[];
  dkSalary: number | null;
  windows: Record<SnapWindowKey, SnapWindowMetrics | null>;
}

export interface SnapCountsSnapshot {
  meta: SnapshotMeta;
  windows: SnapWindowKey[];
  teams: string[];
  rows: SnapCountRow[];
}

export type StarterStatusBadge = "CONFIRMED" | "EXPECTED" | "QUESTIONABLE" | "OUT";

export interface LineupStarter {
  pos: "QB" | "RB" | "WR" | "TE";
  slotLabel: string;
  name: string;
  statusBadge: StarterStatusBadge;
  injuryNote: string | null;
  dkSalary: number | null;
  projection: number | null;
}

export interface OutLineupPlayer {
  player: string;
  pos: string;
  status: string;
  injury: string;
}

export interface LineupTeamBlock {
  team: string;
  displayName: string;
  record: string;
  moneyline: number | null;
  impliedTotal: number | null;
  lineBadge: string;
  starters: LineupStarter[];
  outPlayers?: OutLineupPlayer[];
  xIntelNotes?: string[];
}

export interface StartingLineupGame {
  eventId: string;
  matchup: string;
  kickoffUtc: string;
  status: string;
  venue: string;
  env: "IN" | "OUT";
  spreadDisplay: string;
  total: number | null;
  openSpread: string | null;
  openTotal: number | null;
  away: LineupTeamBlock;
  home: LineupTeamBlock;
}

export interface StartingLineupsSnapshot {
  meta: SnapshotMeta;
  games: StartingLineupGame[];
}
