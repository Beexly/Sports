/**
 * Zero-bookmaker empirical NFL situational physics priors grounded in multi-season
 * historical weather, stadium acoustics, and officiating variance receipts.
 */

export interface Archive2WeatherBand {
  readonly label: string;
  readonly nGames: number;
  readonly avgPts: number;
  readonly underRate: number;
  readonly empiricalDeltaPts: number;
}

export interface Archive2VenueNoisePrior {
  readonly team: string;
  readonly stadium: string;
  readonly nGames: number;
  readonly noiseIdx: number;
  readonly falseStartEffect: number;
  readonly zScore: number;
}

export interface Archive2WeatherPriorResult {
  readonly empiricalTotalDeltaPts: number;
  readonly expectedUnderShift: number;
  readonly empiricalPassRatePrior: number;
  readonly bookmakerFeaturesCount: 0;
}

export interface Archive2CrowdDisruptionResult {
  readonly matchedVenue: string | null;
  readonly noiseIdx: number;
  readonly falseStartDisruptionDelta: number;
  readonly zScore: number;
  readonly bookmakerFeaturesCount: 0;
}

export interface Archive2RefVarianceResult {
  readonly flagsPerGame: number;
  readonly scaledPenaltySpread: number;
  readonly overRateTilt: number;
  readonly bookmakerFeaturesCount: 0;
}

export const ARCHIVE2_WIND_EMPIRICAL_BANDS: readonly Archive2WeatherBand[] = Object.freeze([
  { label: "0 to 5 mph", nGames: 1252, avgPts: 45.4, underRate: 0.47, empiricalDeltaPts: 0.0 },
  { label: "6 to 10 mph", nGames: 2151, avgPts: 43.9, underRate: 0.5, empiricalDeltaPts: -1.5 },
  { label: "11 to 15 mph", nGames: 1283, avgPts: 42.1, underRate: 0.56, empiricalDeltaPts: -3.3 },
  { label: "16 to 20 mph", nGames: 353, avgPts: 41.9, underRate: 0.53, empiricalDeltaPts: -3.5 },
  { label: "Over 20 mph", nGames: 131, avgPts: 37.9, underRate: 0.6, empiricalDeltaPts: -7.5 },
]);

export const ARCHIVE2_SKY_EMPIRICAL_BANDS: readonly Archive2WeatherBand[] = Object.freeze([
  { label: "Dry", nGames: 4383, avgPts: 44.0, underRate: 0.5, empiricalDeltaPts: 0.0 },
  { label: "Rain", nGames: 618, avgPts: 40.2, underRate: 0.6, empiricalDeltaPts: -3.8 },
  { label: "Heavy rain (0.25 in+)", nGames: 63, avgPts: 36.0, underRate: 0.68, empiricalDeltaPts: -8.0 },
  { label: "Snow", nGames: 140, avgPts: 43.3, underRate: 0.45, empiricalDeltaPts: -0.7 },
  { label: "Fog", nGames: 427, avgPts: 41.6, underRate: 0.56, empiricalDeltaPts: -2.4 },
]);

export const ARCHIVE2_LOUD_VENUES_TOP: readonly Archive2VenueNoisePrior[] = Object.freeze([
  { team: "SEA", stadium: "Lumen Field", nGames: 80, noiseIdx: 0.44, falseStartEffect: 0.22, zScore: 2.22 },
  { team: "PIT", stadium: "Acrisure Stadium", nGames: 78, noiseIdx: 0.41, falseStartEffect: 0.33, zScore: 2.07 },
  { team: "MIA", stadium: "Hard Rock Stadium", nGames: 77, noiseIdx: 0.32, falseStartEffect: 0.25, zScore: 1.62 },
  { team: "CLE", stadium: "Huntington Bank Field", nGames: 77, noiseIdx: 0.3, falseStartEffect: 0.13, zScore: 1.52 },
  { team: "TEN", stadium: "Nissan Stadium", nGames: 79, noiseIdx: 0.26, falseStartEffect: 0.23, zScore: 1.31 },
  { team: "ATL", stadium: "Mercedes-Benz Stadium", nGames: 70, noiseIdx: 0.25, falseStartEffect: 0.28, zScore: 1.26 },
  { team: "DEN", stadium: "Empower Field at Mile High", nGames: 79, noiseIdx: 0.23, falseStartEffect: 0.11, zScore: 1.16 },
  { team: "DAL", stadium: "AT&T Stadium", nGames: 78, noiseIdx: 0.21, falseStartEffect: 0.2, zScore: 1.06 },
]);

export function computeArchive2WeatherEmpiricalPrior(params: {
  readonly isDome: boolean;
  readonly windMph?: number;
  readonly sky?: "dry" | "rain" | "heavy_rain" | "snow" | "fog";
  readonly tempF?: number;
}): Archive2WeatherPriorResult {
  if (params.isDome) {
    return {
      empiricalTotalDeltaPts: 0,
      expectedUnderShift: 0,
      empiricalPassRatePrior: 0.58,
      bookmakerFeaturesCount: 0,
    };
  }
  const wind = Math.max(0, params.windMph ?? 0);
  if (!Number.isFinite(wind)) {
    throw new RangeError(`windMph must be finite, got ${params.windMph}`);
  }
  let windBand = ARCHIVE2_WIND_EMPIRICAL_BANDS[0]!;
  let passRate = 0.58;
  if (wind > 20) {
    windBand = ARCHIVE2_WIND_EMPIRICAL_BANDS[4]!;
    passRate = 0.54;
  } else if (wind >= 16) {
    windBand = ARCHIVE2_WIND_EMPIRICAL_BANDS[3]!;
    passRate = 0.56;
  } else if (wind >= 11) {
    windBand = ARCHIVE2_WIND_EMPIRICAL_BANDS[2]!;
    passRate = 0.57;
  } else if (wind >= 6) {
    windBand = ARCHIVE2_WIND_EMPIRICAL_BANDS[1]!;
    passRate = 0.58;
  }

  const skyIdx =
    params.sky === "heavy_rain"
      ? 2
      : params.sky === "rain"
        ? 1
        : params.sky === "snow"
          ? 3
          : params.sky === "fog"
            ? 4
            : 0;
  const skyBand = ARCHIVE2_SKY_EMPIRICAL_BANDS[skyIdx]!;

  // Damp additive combination capped at -9.5 pts to avoid double-counting wind+rain storms
  const rawDelta = windBand.empiricalDeltaPts + 0.65 * skyBand.empiricalDeltaPts;
  const coldPenalty = params.tempF !== undefined && Number.isFinite(params.tempF) && params.tempF <= 20 ? -1.2 : 0;
  const boundedDelta = Math.max(-9.5, Math.min(0, rawDelta + coldPenalty));
  const underShift = Math.max(-0.05, 0.5 * (windBand.underRate - 0.5) + 0.5 * (skyBand.underRate - 0.5));

  return {
    empiricalTotalDeltaPts: Number(boundedDelta.toFixed(3)),
    expectedUnderShift: Number(underShift.toFixed(4)),
    empiricalPassRatePrior: passRate,
    bookmakerFeaturesCount: 0,
  };
}

export function computeArchive2CrowdDisruptionPrior(
  homeTeamAbbr: string,
  isDome: boolean,
): Archive2CrowdDisruptionResult {
  const norm = homeTeamAbbr.trim().toUpperCase();
  const hit = ARCHIVE2_LOUD_VENUES_TOP.find((v) => v.team === norm);
  if (hit) {
    return {
      matchedVenue: hit.stadium,
      noiseIdx: hit.noiseIdx,
      falseStartDisruptionDelta: Number((hit.falseStartEffect * 0.5).toFixed(4)),
      zScore: hit.zScore,
      bookmakerFeaturesCount: 0,
    };
  }
  const roofNoise = isDome ? 0.11 : 0.06;
  return {
    matchedVenue: null,
    noiseIdx: roofNoise,
    falseStartDisruptionDelta: Number((roofNoise * 0.25).toFixed(4)),
    zScore: 0,
    bookmakerFeaturesCount: 0,
  };
}

export function computeArchive2RefVariancePrior(flagsPerGame: number, overZ: number): Archive2RefVarianceResult {
  if (!Number.isFinite(flagsPerGame) || !Number.isFinite(overZ) || flagsPerGame < 0) {
    throw new RangeError("flagsPerGame and overZ must be finite with flagsPerGame >= 0");
  }
  const leagueAvgFlags = 12.1;
  const spread = (flagsPerGame - leagueAvgFlags) * 0.35;
  const tilt = Math.max(-0.04, Math.min(0.04, overZ * 0.015));
  return {
    flagsPerGame: Number(flagsPerGame.toFixed(2)),
    scaledPenaltySpread: Number(spread.toFixed(4)),
    overRateTilt: Number(tilt.toFixed(4)),
    bookmakerFeaturesCount: 0,
  };
}
