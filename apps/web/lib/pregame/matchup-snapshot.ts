// apps/web/lib/pregame/matchup-snapshot.ts
// Typed pregame card model — single source of truth for matchup data
// Built from REAL inputs only (no synthetic fallbacks)

export interface MatchupSnapshot {
  /** Unique matchup key: AWAY@HOME_WEEK_SEASON */
  matchupKey: string;
  /** Away team tricode */
  away: string;
  /** Home team tricode */
  home: string;
  /** NFL week (1-18) */
  week: number;
  /** Season year */
  season: number;
  /** Kickoff ISO timestamp */
  kickoff: string;
  /** Stadium */
  stadium: string;
  /** Dome/retractable/outdoor */
  roof: 'dome' | 'retractable' | 'outdoor';
  /** Surface type */
  surface: 'grass' | 'turf';
  /** Weather at kickoff (if outdoor) */
  weather?: {
    tempF: number;
    windMph: number;
    precipPct: number;
  };
  /** Confirmed QB1 for each team */
  confirmedQb1: {
    away: string;
    home: string;
  };
  /** Key injuries (OUT/DOUBTFUL) per team */
  keyInjuries: {
    away: Array<{ player: string; position: string; status: 'OUT' | 'DOUBTFUL' }>;
    home: Array<{ player: string; position: string; status: 'OUT' | 'DOUBTFUL' }>;
  };
  /** Market consensus lines at snapshot time */
  market: {
    spread: number;        // home spread (negative = home favored)
    total: number;
    awayMl: number;
    homeMl: number;
    source: 'pinnacle' | 'dk' | 'consensus';
    timestamp: string;
  };
  /** Team-season EPA baselines (from team-season-epa.ts) */
  teamEpa: {
    away: TeamSeasonEpa;
    home: TeamSeasonEpa;
  };
  /** Pace projection (plays per game) */
  projectedPace: {
    totalPlays: number;
    secondsPerPlay: number;
    homeRunRate: number;
    awayRunRate: number;
  };
  /** Model probabilities at snapshot */
  model: {
    awayWinProb: number;
    homeWinProb: number;
    overProb: number;
    awayCoverProb: number;
    homeCoverProb: number;
  };
  /** Data freshness */
  dataFreshness: {
    nflverseWeek: number;
    injuriesAsOf: string;
    marketAsOf: string;
    epaAsOf: string;
  };
  /** Lineage for audit */
  lineage: {
    builtAt: string;
    builtBy: string;
    sources: string[];
  };
}

export interface TeamSeasonEpa {
  /** Overall offensive EPA/play */
  offEpaPerPlay: number;
  /** Overall defensive EPA/play allowed */
  defEpaPerPlayAllowed: number;
  /** Pass offense EPA/play */
  passOffEpa: number;
  /** Rush offense EPA/play */
  rushOffEpa: number;
  /** Pass defense EPA/play allowed */
  passDefEpaAllowed: number;
  /** Rush defense EPA/play allowed */
  rushDefEpaAllowed: number;
  /** Early-down (1st/2nd) run rate */
  earlyDownRunRate: number;
  /** Neutral script (wp 0.25-0.75) pass rate */
  neutralPassRate: number;
  /** Red zone TD rate */
  rzTdRate: number;
  /** Games played (for sample weighting) */
  games: number;
  /** Through week */
  throughWeek: number;
}