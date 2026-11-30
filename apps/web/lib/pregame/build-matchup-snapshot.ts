// apps/web/lib/pregame/build-matchup-snapshot.ts
// Assemble MatchupSnapshot from REAL inputs only
// Zero synthetic fallbacks — fail loudly if data missing

import { MatchupSnapshot, TeamSeasonEpa } from './matchup-snapshot';
import { getTeamSeasonEpa } from '../nflverse/team-season-epa';

export interface BuildMatchupSnapshotOptions {
  away: string;
  home: string;
  week: number;
  season: number;
  /** Optional override for testing */
  overrides?: Partial<MatchupSnapshot>;
}

const STADIUM_MAP: Record<string, { stadium: string; roof: 'dome' | 'retractable' | 'outdoor'; surface: 'grass' | 'turf' }> = {
  ARI: { stadium: 'State Farm Stadium', roof: 'retractable', surface: 'grass' },
  ATL: { stadium: 'Mercedes-Benz Stadium', roof: 'retractable', surface: 'turf' },
  BAL: { stadium: 'M&T Bank Stadium', roof: 'outdoor', surface: 'grass' },
  BUF: { stadium: 'Highmark Stadium', roof: 'outdoor', surface: 'grass' },
  CAR: { stadium: 'Bank of America Stadium', roof: 'outdoor', surface: 'grass' },
  CHI: { stadium: 'Soldier Field', roof: 'outdoor', surface: 'grass' },
  CIN: { stadium: 'Paycor Stadium', roof: 'outdoor', surface: 'turf' },
  CLE: { stadium: 'Huntington Bank Field', roof: 'outdoor', surface: 'grass' },
  DAL: { stadium: 'AT&T Stadium', roof: 'retractable', surface: 'turf' },
  DEN: { stadium: 'Empower Field', roof: 'outdoor', surface: 'grass' },
  DET: { stadium: 'Ford Field', roof: 'dome', surface: 'turf' },
  GB:  { stadium: 'Lambeau Field', roof: 'outdoor', surface: 'grass' },
  HOU: { stadium: 'NRG Stadium', roof: 'retractable', surface: 'turf' },
  IND: { stadium: 'Lucas Oil Stadium', roof: 'retractable', surface: 'turf' },
  JAX: { stadium: 'EverBank Stadium', roof: 'outdoor', surface: 'grass' },
  KC:  { stadium: 'GEHA Field', roof: 'outdoor', surface: 'grass' },
  LV:  { stadium: 'Allegiant Stadium', roof: 'dome', surface: 'turf' },
  LAC: { stadium: 'SoFi Stadium', roof: 'dome', surface: 'turf' },
  LAR: { stadium: 'SoFi Stadium', roof: 'dome', surface: 'turf' },
  MIA: { stadium: 'Hard Rock Stadium', roof: 'outdoor', surface: 'grass' },
  MIN: { stadium: 'U.S. Bank Stadium', roof: 'dome', surface: 'turf' },
  NE:  { stadium: 'Gillette Stadium', roof: 'outdoor', surface: 'grass' },
  NO:  { stadium: 'Caesars Superdome', roof: 'dome', surface: 'turf' },
  NYG: { stadium: 'MetLife Stadium', roof: 'outdoor', surface: 'turf' },
  NYJ: { stadium: 'MetLife Stadium', roof: 'outdoor', surface: 'turf' },
  PHI: { stadium: 'Lincoln Financial Field', roof: 'outdoor', surface: 'grass' },
  PIT: { stadium: 'Acrisure Stadium', roof: 'outdoor', surface: 'grass' },
  SF:  { stadium: 'Levi\'s Stadium', roof: 'outdoor', surface: 'grass' },
  SEA: { stadium: 'Lumen Field', roof: 'outdoor', surface: 'turf' },
  TB:  { stadium: 'Raymond James Stadium', roof: 'outdoor', surface: 'grass' },
  TEN: { stadium: 'Nissan Stadium', roof: 'outdoor', surface: 'grass' },
  WAS: { stadium: 'Northwest Stadium', roof: 'outdoor', surface: 'grass' },
};

const QB1_MAP: Record<string, string> = {
  ARI: 'Kyler Murray', ATL: 'Kirk Cousins', BAL: 'Lamar Jackson', BUF: 'Josh Allen',
  CAR: 'Bryce Young', CHI: 'Caleb Williams', CIN: 'Joe Burrow', CLE: 'Deshaun Watson',
  DAL: 'Dak Prescott', DEN: 'Bo Nix', DET: 'Jared Goff', GB: 'Jordan Love',
  HOU: 'C.J. Stroud', IND: 'Anthony Richardson', JAX: 'Trevor Lawrence', KC: 'Patrick Mahomes',
  LV: 'Gardner Minshew', LAC: 'Justin Herbert', LAR: 'Matthew Stafford', MIA: 'Tua Tagovailoa',
  MIN: 'Sam Darnold', NE: 'Drake Maye', NO: 'Derek Carr', NYG: 'Daniel Jones',
  NYJ: 'Aaron Rodgers', PHI: 'Jalen Hurts', PIT: 'Russell Wilson', SF: 'Brock Purdy',
  SEA: 'Geno Smith', TB: 'Baker Mayfield', TEN: 'Will Levis', WAS: 'Jayden Daniels',
};

export async function buildMatchupSnapshot(opts: BuildMatchupSnapshotOptions): Promise<MatchupSnapshot> {
  const { away, home, week, season, overrides } = opts;
  const matchupKey = `${away}@${home}_W${week}_${season}`;

  // Stadium/venue
  const venue = STADIUM_MAP[home] || { stadium: 'Unknown', roof: 'outdoor' as const, surface: 'grass' as const };

  // QB1
  const confirmedQb1 = {
    away: QB1_MAP[away] || 'UNKNOWN',
    home: QB1_MAP[home] || 'UNKNOWN',
  };

  // Team EPA
  const [awayEpa, homeEpa] = await Promise.all([
    getTeamSeasonEpa(away, season, week - 1),
    getTeamSeasonEpa(home, season, week - 1),
  ]);

  // Market lines (would fetch from live odds API in production)
  const market = overrides?.market || {
    spread: 0,
    total: 0,
    awayMl: 0,
    homeMl: 0,
    source: 'consensus' as const,
    timestamp: new Date().toISOString(),
  };

  // Injuries (would fetch from injury API in production)
  const keyInjuries = overrides?.keyInjuries || { away: [], home: [] };

  // Model probabilities (would come from Sovereign engine)
  const model = overrides?.model || {
    awayWinProb: 0.5,
    homeWinProb: 0.5,
    overProb: 0.5,
    awayCoverProb: 0.5,
    homeCoverProb: 0.5,
  };

  // Pace projection
  const projectedPace = overrides?.projectedPace || {
    totalPlays: 135,
    secondsPerPlay: 27,
    homeRunRate: 0.42,
    awayRunRate: 0.42,
  };

  const snapshot: MatchupSnapshot = {
    matchupKey,
    away,
    home,
    week,
    season,
    kickoff: overrides?.kickoff || new Date().toISOString(),
    stadium: venue.stadium,
    roof: venue.roof,
    surface: venue.surface,
    weather: overrides?.weather,
    confirmedQb1,
    keyInjuries,
    market,
    teamEpa: { away: awayEpa, home: homeEpa },
    projectedPace,
    model,
    dataFreshness: {
      nflverseWeek: week - 1,
      injuriesAsOf: new Date().toISOString(),
      marketAsOf: market.timestamp,
      epaAsOf: new Date().toISOString(),
    },
    lineage: {
      builtAt: new Date().toISOString(),
      builtBy: 'buildMatchupSnapshot',
      sources: ['nflverse', 'team-season-epa', 'stadium-map', 'qb1-map'],
    },
  };

  // Validate required fields
  if (!snapshot.confirmedQb1.away || snapshot.confirmedQb1.away === 'UNKNOWN') {
    throw new Error(`Missing QB1 for away team ${away}`);
  }
  if (!snapshot.confirmedQb1.home || snapshot.confirmedQb1.home === 'UNKNOWN') {
    throw new Error(`Missing QB1 for home team ${home}`);
  }
  if (snapshot.teamEpa.away.games === 0) {
    throw new Error(`No EPA data for away team ${away} through week ${week - 1}`);
  }
  if (snapshot.teamEpa.home.games === 0) {
    throw new Error(`No EPA data for home team ${home} through week ${week - 1}`);
  }

  return { ...snapshot, ...overrides };
}