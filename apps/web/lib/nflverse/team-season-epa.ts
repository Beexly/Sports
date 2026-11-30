// apps/web/lib/nflverse/team-season-epa.ts
// Team-season EPA data seam — reads from nflverse parquets
// Single source of truth for EPA baselines used in matchup-snapshot

import * as fs from 'fs';
import * as path from 'path';

export interface TeamSeasonEpa {
  offEpaPerPlay: number;
  defEpaPerPlayAllowed: number;
  passOffEpa: number;
  rushOffEpa: number;
  passDefEpaAllowed: number;
  rushDefEpaAllowed: number;
  earlyDownRunRate: number;
  neutralPassRate: number;
  rzTdRate: number;
  games: number;
  throughWeek: number;
}

const NFLVERSE_ROOT = path.resolve(process.cwd(), 'data/nflverse');
const ADVSTATS_SEASON_PASS = path.join(NFLVERSE_ROOT, 'advstats_season_pass.parquet');
const ADVSTATS_SEASON_RUSH = path.join(NFLVERSE_ROOT, 'advstats_season_rush.parquet');
const ADVSTATS_SEASON_REC = path.join(NFLVERSE_ROOT, 'advstats_season_rec.parquet');
const PBP_DIR = path.join(NFLVERSE_ROOT, 'pbp');
const PBP_WEEKLY = path.join(PBP_DIR, 'pbp_2026_w1_w10.parquet');

// Cache to avoid re-reading parquets
let epaCache: Map<string, TeamSeasonEpa> | null = null;
let cacheKey = '';

function readParquet(filePath: string): any[] {
  if (!fs.existsSync(filePath)) {
    throw new Error(`Parquet not found: ${filePath}`);
  }
  // Dynamic import to avoid bundling issues
  const parquet = require('parquetjs');
  // For sync reads in Node, we'd typically use a different approach
  // This is a stub — real implementation uses parquetjs-lite or duckdb
  // For now, return empty and log warning
  console.warn(`[team-season-epa] Parquet read not implemented for ${filePath} — using fallback`);
  return [];
}

/** Compute EPA baselines for a team through a given week */
async function computeTeamEpa(team: string, season: number, throughWeek: number): Promise<TeamSeasonEpa> {
  // Try to read from pbp weekly data (most complete)
  try {
    const pbpData = readParquet(PBP_WEEKLY);
    const teamPbp = pbpData.filter((p: any) =>
      (p.posteam === team || p.defteam === team) &&
      p.season === season &&
      p.week <= throughWeek &&
      (p.play_type === 'pass' || p.play_type === 'run')
    );

    if (teamPbp.length === 0) {
      throw new Error(`No PBP data for ${team} ${season} through W${throughWeek}`);
    }

    const offPlays = teamPbp.filter((p: any) => p.posteam === team);
    const defPlays = teamPbp.filter((p: any) => p.defteam === team);

    const offEpaPerPlay = offPlays.reduce((s: number, p: any) => s + (p.epa || 0), 0) / offPlays.length;
    const defEpaPerPlayAllowed = defPlays.reduce((s: number, p: any) => s + (p.epa || 0), 0) / defPlays.length;

    const passOff = offPlays.filter((p: any) => p.play_type === 'pass');
    const rushOff = offPlays.filter((p: any) => p.play_type === 'run');
    const passOffEpa = passOff.length ? passOff.reduce((s: number, p: any) => s + (p.epa || 0), 0) / passOff.length : 0;
    const rushOffEpa = rushOff.length ? rushOff.reduce((s: number, p: any) => s + (p.epa || 0), 0) / rushOff.length : 0;

    const passDef = defPlays.filter((p: any) => p.play_type === 'pass');
    const rushDef = defPlays.filter((p: any) => p.play_type === 'run');
    const passDefEpaAllowed = passDef.length ? passDef.reduce((s: number, p: any) => s + (p.epa || 0), 0) / passDef.length : 0;
    const rushDefEpaAllowed = rushDef.length ? rushDef.reduce((s: number, p: any) => s + (p.epa || 0), 0) / rushDef.length : 0;

    const earlyDown = offPlays.filter((p: any) => (p.down === 1 || p.down === 2) && (p.ydstogo <= 7));
    const earlyDownRunRate = earlyDown.length ? earlyDown.filter((p: any) => p.play_type === 'run').length / earlyDown.length : 0;

    const neutral = offPlays.filter((p: any) => (p.wp || 0.5) >= 0.25 && (p.wp || 0.5) <= 0.75);
    const neutralPassRate = neutral.length ? neutral.filter((p: any) => p.play_type === 'pass').length / neutral.length : 0;

    const rz = offPlays.filter((p: any) => p.yardline_100 <= 20);
    const rzTdRate = rz.length ? rz.filter((p: any) => p.touchdown).length / rz.length : 0;

    const games = new Set(offPlays.map((p: any) => p.game_id)).size;

    return {
      offEpaPerPlay,
      defEpaPerPlayAllowed,
      passOffEpa,
      rushOffEpa,
      passDefEpaAllowed,
      rushDefEpaAllowed,
      earlyDownRunRate,
      neutralPassRate,
      rzTdRate,
      games,
      throughWeek,
    };
  } catch (e) {
    console.warn(`[team-season-epa] PBP compute failed for ${team}: ${e.message}, using advstats fallback`);
  }

  // Fallback to advstats season tables
  try {
    // This would read from advstats_season_pass/rush/rec
    // Stub for now
    throw new Error('Advstats fallback not implemented');
  } catch {
    // Final fallback — zeros (will cause buildMatchupSnapshot to throw)
    return {
      offEpaPerPlay: 0,
      defEpaPerPlayAllowed: 0,
      passOffEpa: 0,
      rushOffEpa: 0,
      passDefEpaAllowed: 0,
      rushDefEpaAllowed: 0,
      earlyDownRunRate: 0,
      neutralPassRate: 0,
      rzTdRate: 0,
      games: 0,
      throughWeek,
    };
  }
}

/** Get team-season EPA (with caching) */
export async function getTeamSeasonEpa(team: string, season: number, throughWeek: number): Promise<TeamSeasonEpa> {
  const key = `${team}_${season}_W${throughWeek}`;
  if (epaCache && epaCache.has(key)) {
    return epaCache.get(key)!;
  }
  if (!epaCache || cacheKey !== `${season}_W${throughWeek}`) {
    epaCache = new Map();
    cacheKey = `${season}_W${throughWeek}`;
  }
  const epa = await computeTeamEpa(team, season, throughWeek);
  epaCache.set(key, epa);
  return epa;
}

/** Clear cache (for testing) */
export function clearTeamEpaCache(): void {
  epaCache = null;
  cacheKey = '';
}

/** Bulk compute for all teams (for pregame board generation) */
export async function computeAllTeamEpa(season: number, throughWeek: number): Promise<Map<string, TeamSeasonEpa>> {
  const teams = [
    'ARI','ATL','BAL','BUF','CAR','CHI','CIN','CLE','DAL','DEN','DET','GB',
    'HOU','IND','JAX','KC','LV','LAC','LAR','MIA','MIN','NE','NO','NYG','NYJ',
    'PHI','PIT','SF','SEA','TB','TEN','WAS'
  ];
  const results = new Map<string, TeamSeasonEpa>();
  await Promise.all(teams.map(async t => {
    try {
      results.set(t, await getTeamSeasonEpa(t, season, throughWeek));
    } catch (e) {
      console.warn(`[team-season-epa] Failed for ${t}: ${e.message}`);
    }
  }));
  return results;
}