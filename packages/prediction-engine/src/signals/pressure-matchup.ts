/**
 * pressure_matchup - opponent-adjusted OL pass-block pressure rate vs DL pass-rush
 * pressure rate differential with BDB 2022/2023 Who-Blocks-Whom weak-link overload,
 * STRAIN closing-rate hazard, and dome silent-count (`playClock <= 3s`) unblocked
 * rush penalty.
 *
 * NULL-NOT-NEUTRAL: requires >= 35 dropbacks on both offenses/defenses; returns
 * `null` differential with named gaps when disabled (`PRESSURE_MATCHUP_ENABLED`
 * default false) or when sample floors are not met. MODEL_VERSION untouched.
 * Pure TypeScript, zero I/O.
 */

export const PRESSURE_MATCHUP_FLAG = "PRESSURE_MATCHUP_ENABLED";
export const MIN_PRESSURE_DROPBACKS = 35;
const LEAGUE_PRESSURE_RATE = 0.335;
const EB_DROPBACK_PRIOR = 120;

export interface TrenchSideProfile {
  readonly teamId: string;
  readonly passBlockDropbacks: number;
  readonly pressuresAllowed: number;
  readonly passRushDropbacks: number;
  readonly pressuresGenerated: number;
  /** Worst individual OL pass-block win rate in [0, 1] (weak-link Veroulis/BDB). */
  readonly weakLinkOlWinRate?: number;
  /** Mean edge/interior STRAIN closing ratio (yds/s divided by distance, typical ~0.45). */
  readonly defStrainIndex?: number;
  /** Away team silent-count snap share at playClock <= 3s in loud dome/hostile crowd. */
  readonly silentCountLateClockShare?: number;
}

export interface PressureMatchupOptions {
  /** PRESSURE_MATCHUP_ENABLED. Default false. */
  readonly enabled?: boolean;
}

export interface TeamExpectedPressureBreakdown {
  readonly shrunkOlPressureAllowed: number;
  readonly shrunkOppDlPressureGenerated: number;
  readonly logOddsBlendedPressureRate: number;
  readonly weakLinkOverloadPenalty: number;
  readonly silentCountCadencePenalty: number;
  readonly projectedDropbackPressureRate: number;
}

export interface PressureMatchupResult {
  readonly enabled: boolean;
  /**
   * awayProjectedPressureRate - homeProjectedPressureRate.
   * Positive = home QB faces cleaner pocket than away QB (home trench edge).
   */
  readonly netHomeCleanPocketEdge: number | null;
  readonly homeExpectedPointsDelta: number | null;
  readonly homeOffenseVsAwayPassRush: TeamExpectedPressureBreakdown | null;
  readonly awayOffenseVsHomePassRush: TeamExpectedPressureBreakdown | null;
  readonly gaps: readonly string[];
}

function logit(p: number): number {
  const pc = Math.min(0.999, Math.max(0.001, p));
  return Math.log(pc / (1 - pc));
}

function sigmoid(z: number): number {
  return 1 / (1 + Math.exp(-z));
}

function computeOneSidePressure(
  offense: TrenchSideProfile,
  defense: TrenchSideProfile,
): TeamExpectedPressureBreakdown {
  const shrunkOl =
    (offense.pressuresAllowed + EB_DROPBACK_PRIOR * LEAGUE_PRESSURE_RATE) /
    (offense.passBlockDropbacks + EB_DROPBACK_PRIOR);
  const shrunkDl =
    (defense.pressuresGenerated + EB_DROPBACK_PRIOR * LEAGUE_PRESSURE_RATE) /
    (defense.passRushDropbacks + EB_DROPBACK_PRIOR);

  // Additive log-odds interaction relative to league baseline (Ridge/BTL style)
  const baseLogit = logit(LEAGUE_PRESSURE_RATE);
  const blendedLogit =
    baseLogit + (logit(shrunkOl) - baseLogit) + (logit(shrunkDl) - baseLogit);

  const weakOl = offense.weakLinkOlWinRate ?? 0.72;
  const strain = defense.defStrainIndex ?? 0.45;
  const weakLinkOverload = Math.max(0, 0.72 - weakOl) * (0.65 + 0.8 * strain);
  const silentCountPenalty = Math.max(0, offense.silentCountLateClockShare ?? 0) * 0.14;

  const projected = Math.min(
    0.72,
    Math.max(0.12, sigmoid(blendedLogit) + weakLinkOverload * 0.35 + silentCountPenalty),
  );

  return {
    shrunkOlPressureAllowed: Number(shrunkOl.toFixed(4)),
    shrunkOppDlPressureGenerated: Number(shrunkDl.toFixed(4)),
    logOddsBlendedPressureRate: Number(sigmoid(blendedLogit).toFixed(4)),
    weakLinkOverloadPenalty: Number((weakLinkOverload * 0.35).toFixed(4)),
    silentCountCadencePenalty: Number(silentCountPenalty.toFixed(4)),
    projectedDropbackPressureRate: Number(projected.toFixed(4)),
  };
}

export function computePressureMatchup(
  home: TrenchSideProfile,
  away: TrenchSideProfile,
  options: PressureMatchupOptions = {},
): PressureMatchupResult {
  if (options.enabled !== true) {
    return {
      enabled: false,
      netHomeCleanPocketEdge: null,
      homeExpectedPointsDelta: null,
      homeOffenseVsAwayPassRush: null,
      awayOffenseVsHomePassRush: null,
      gaps: [`${PRESSURE_MATCHUP_FLAG} is off`],
    };
  }

  const gaps: string[] = [];
  if (home.passBlockDropbacks < MIN_PRESSURE_DROPBACKS) {
    gaps.push(`home ${home.teamId}: passBlockDropbacks (${home.passBlockDropbacks}) < ${MIN_PRESSURE_DROPBACKS}`);
  }
  if (home.passRushDropbacks < MIN_PRESSURE_DROPBACKS) {
    gaps.push(`home ${home.teamId}: passRushDropbacks (${home.passRushDropbacks}) < ${MIN_PRESSURE_DROPBACKS}`);
  }
  if (away.passBlockDropbacks < MIN_PRESSURE_DROPBACKS) {
    gaps.push(`away ${away.teamId}: passBlockDropbacks (${away.passBlockDropbacks}) < ${MIN_PRESSURE_DROPBACKS}`);
  }
  if (away.passRushDropbacks < MIN_PRESSURE_DROPBACKS) {
    gaps.push(`away ${away.teamId}: passRushDropbacks (${away.passRushDropbacks}) < ${MIN_PRESSURE_DROPBACKS}`);
  }

  if (gaps.length > 0) {
    return {
      enabled: true,
      netHomeCleanPocketEdge: null,
      homeExpectedPointsDelta: null,
      homeOffenseVsAwayPassRush: null,
      awayOffenseVsHomePassRush: null,
      gaps,
    };
  }

  const homeSide = computeOneSidePressure(home, away);
  const awaySide = computeOneSidePressure(away, home);
  const netEdge = Number(
    (awaySide.projectedDropbackPressureRate - homeSide.projectedDropbackPressureRate).toFixed(4),
  );
  // ~34 dropbacks/game * ~0.52 EPA swing per pressured dropback
  const expectedPtsDelta = Number((netEdge * 34 * 0.52).toFixed(3));

  return {
    enabled: true,
    netHomeCleanPocketEdge: netEdge,
    homeExpectedPointsDelta: expectedPtsDelta,
    homeOffenseVsAwayPassRush: homeSide,
    awayOffenseVsHomePassRush: awaySide,
    gaps: [],
  };
}
