/**
 * Live Breaking News & 37-Signal Universal 9-Family Situational Disruption Radar (TS Parity).
 *
 * Pure client/server-safe module mirroring Python
 * `intelligence/kernels/breaking_news_and_locker_room_turbulence.py` (`v2.0_37_signals`).
 * Zero `fs`, `path`, or `crypto` imports so `@sports/prediction-engine` remains bundle-safe.
 */

import type { FamilyDelta, FamilyDeltas } from "./master-situational-reasoning-aggregator.js";

export type LiveSituationalSignalFamily =
  | "QB_AVAILABILITY"
  | "COACHING_LOCKER_ROOM"
  | "DISCIPLINE_OFF_FIELD"
  | "SKILL_TRENCH_SHOCKS"
  | "POSITIVE_ACTIVATIONS"
  | "SPECIAL_TEAMS"
  | "SCHEDULE_TRAVEL_FATIGUE"
  | "NARRATIVE_STAKES_REGIME"
  | "WEATHER_ATMOSPHERE";

export type LiveSituationalSignalId =
  | "QB1_RELEASED_OR_CUT_MIDWEEK"
  | "QB1_OUT_OR_IR_MULTI_WEEK"
  | "QB1_BENCHED_TRANSITION"
  | "QB1_CONCUSSION_OR_DNP_MIDWEEK"
  | "QB1_RETURN_OR_DEBUT_TRANSITION"
  | "HC_FIRED_OR_INTERIM_TAKEOVER"
  | "OC_FIRED_OR_PLAYCALLER_STRIPPED"
  | "DC_FIRED_OR_INTERIM_DC_TAKEOVER"
  | "COACHING_LOCKER_ROOM_TURBULENCE"
  | "SCHEME_SIMPLIFICATION_MIDWEEK"
  | "COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL"
  | "CONDUCT_DETRIMENTAL_TEAM_SUSPENSION"
  | "LEAGUE_SUSPENSION_POLICY_VIOLATION"
  | "OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION"
  | "TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR"
  | "RB1_OUT_SUSPENDED_OR_CONCUSSION"
  | "WR1_OR_TE1_OUT_OR_IR_MIDWEEK"
  | "OL_STARTER_OUT_OR_IR_MIDWEEK"
  | "DEF_FRONT_EDGE_DL_LB_OUT_OR_IR"
  | "DEF_SECONDARY_CB_S_OUT_OR_IR"
  | "STARTER_CLUSTER_INJURY_WAVE"
  | "STARTER_REINSTATED_FROM_IR_PUP"
  | "DESIGNATED_TO_RETURN_PRACTICE_WINDOW"
  | "HIGH_PROFILE_MIDSEASON_ACQUISITION"
  | "KICKER_INJURED_OR_EMERGENCY_SIGNING"
  | "PUNTER_OR_LONG_SNAPPER_DISRUPTION"
  | "SHORT_WEEK_COMPOUNDING"
  | "THREE_GAMES_IN_11_DAYS_COMPRESSION"
  | "POST_OVERTIME_SHORT_RECOVERY"
  | "CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK"
  | "POST_BYE_PREPARATION_BOOST"
  | "REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE"
  | "DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES"
  | "ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME"
  | "CONTRACT_INCENTIVE_OR_MILESTONE_WATCH"
  | "SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK"
  | "HOME_PRIMETIME_ATMOSPHERE_SPOT";

export interface LiveSituationalSignalSpec {
  readonly id: LiveSituationalSignalId;
  readonly family: LiveSituationalSignalFamily;
  readonly weight: number;
  readonly side: string;
  readonly canTriggerCircuitBreaker: boolean;
  readonly offEpa: number;
  readonly defEpa: number;
  readonly sackMult: number;
  readonly intMult: number;
  readonly defSackMult: number;
  readonly passRate: number;
  readonly fgProb: number;
  readonly cqr: number;
}

export const LIVE_SITUATIONAL_SIGNAL_CATALOG: Readonly<
  Record<LiveSituationalSignalId, LiveSituationalSignalSpec>
> = {
  QB1_RELEASED_OR_CUT_MIDWEEK: {
    id: "QB1_RELEASED_OR_CUT_MIDWEEK", family: "QB_AVAILABILITY", weight: 0.55, side: "offense",
    canTriggerCircuitBreaker: true, offEpa: -0.05, defEpa: 0, sackMult: 0.1, intMult: 0.12, defSackMult: 0, passRate: -0.025, fgProb: 0, cqr: 0.14,
  },
  QB1_OUT_OR_IR_MULTI_WEEK: {
    id: "QB1_OUT_OR_IR_MULTI_WEEK", family: "QB_AVAILABILITY", weight: 0.42, side: "offense",
    canTriggerCircuitBreaker: true, offEpa: -0.042, defEpa: 0, sackMult: 0.08, intMult: 0.1, defSackMult: 0, passRate: -0.02, fgProb: 0, cqr: 0.11,
  },
  QB1_BENCHED_TRANSITION: {
    id: "QB1_BENCHED_TRANSITION", family: "QB_AVAILABILITY", weight: 0.3, side: "offense",
    canTriggerCircuitBreaker: false, offEpa: -0.028, defEpa: 0, sackMult: 0.06, intMult: 0.08, defSackMult: 0, passRate: -0.015, fgProb: 0, cqr: 0.09,
  },
  QB1_CONCUSSION_OR_DNP_MIDWEEK: {
    id: "QB1_CONCUSSION_OR_DNP_MIDWEEK", family: "QB_AVAILABILITY", weight: 0.22, side: "offense",
    canTriggerCircuitBreaker: false, offEpa: -0.018, defEpa: 0, sackMult: 0.04, intMult: 0.04, defSackMult: 0, passRate: -0.01, fgProb: 0, cqr: 0.08,
  },
  QB1_RETURN_OR_DEBUT_TRANSITION: {
    id: "QB1_RETURN_OR_DEBUT_TRANSITION", family: "QB_AVAILABILITY", weight: 0.1, side: "offense",
    canTriggerCircuitBreaker: false, offEpa: -0.006, defEpa: 0, sackMult: 0.02, intMult: 0.02, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.06,
  },
  HC_FIRED_OR_INTERIM_TAKEOVER: {
    id: "HC_FIRED_OR_INTERIM_TAKEOVER", family: "COACHING_LOCKER_ROOM", weight: 0.48, side: "both",
    canTriggerCircuitBreaker: true, offEpa: -0.028, defEpa: 0.025, sackMult: 0.05, intMult: 0.05, defSackMult: -0.05, passRate: 0, fgProb: 0, cqr: 0.14,
  },
  OC_FIRED_OR_PLAYCALLER_STRIPPED: {
    id: "OC_FIRED_OR_PLAYCALLER_STRIPPED", family: "COACHING_LOCKER_ROOM", weight: 0.38, side: "offense",
    canTriggerCircuitBreaker: false, offEpa: -0.032, defEpa: 0, sackMult: 0.05, intMult: 0.04, defSackMult: 0, passRate: -0.015, fgProb: 0, cqr: 0.1,
  },
  DC_FIRED_OR_INTERIM_DC_TAKEOVER: {
    id: "DC_FIRED_OR_INTERIM_DC_TAKEOVER", family: "COACHING_LOCKER_ROOM", weight: 0.36, side: "defense",
    canTriggerCircuitBreaker: false, offEpa: 0, defEpa: 0.034, sackMult: 0, intMult: 0, defSackMult: -0.08, passRate: 0, fgProb: 0, cqr: 0.1,
  },
  COACHING_LOCKER_ROOM_TURBULENCE: {
    id: "COACHING_LOCKER_ROOM_TURBULENCE", family: "COACHING_LOCKER_ROOM", weight: 0.35, side: "both",
    canTriggerCircuitBreaker: true, offEpa: -0.028, defEpa: 0.014, sackMult: 0.05, intMult: 0.05, defSackMult: -0.04, passRate: 0, fgProb: 0, cqr: 0.1,
  },
  SCHEME_SIMPLIFICATION_MIDWEEK: {
    id: "SCHEME_SIMPLIFICATION_MIDWEEK", family: "COACHING_LOCKER_ROOM", weight: 0.14, side: "offense",
    canTriggerCircuitBreaker: false, offEpa: -0.01, defEpa: 0, sackMult: 0.02, intMult: 0, defSackMult: 0, passRate: -0.015, fgProb: 0, cqr: 0.04,
  },
  COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL: {
    id: "COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL", family: "COACHING_LOCKER_ROOM", weight: 0.18, side: "both",
    canTriggerCircuitBreaker: false, offEpa: -0.012, defEpa: 0.012, sackMult: 0.03, intMult: 0.03, defSackMult: -0.03, passRate: 0, fgProb: 0, cqr: 0.05,
  },
  CONDUCT_DETRIMENTAL_TEAM_SUSPENSION: {
    id: "CONDUCT_DETRIMENTAL_TEAM_SUSPENSION", family: "DISCIPLINE_OFF_FIELD", weight: 0.34, side: "position_routed",
    canTriggerCircuitBreaker: false, offEpa: -0.022, defEpa: 0.008, sackMult: 0.02, intMult: 0.02, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.09,
  },
  LEAGUE_SUSPENSION_POLICY_VIOLATION: {
    id: "LEAGUE_SUSPENSION_POLICY_VIOLATION", family: "DISCIPLINE_OFF_FIELD", weight: 0.26, side: "position_routed",
    canTriggerCircuitBreaker: false, offEpa: -0.016, defEpa: 0.008, sackMult: 0.02, intMult: 0.02, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.07,
  },
  OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION: {
    id: "OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION", family: "DISCIPLINE_OFF_FIELD", weight: 0.16, side: "team_uncertainty",
    canTriggerCircuitBreaker: false, offEpa: -0.008, defEpa: 0.006, sackMult: 0.01, intMult: 0.01, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.06,
  },
  TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR: {
    id: "TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR", family: "DISCIPLINE_OFF_FIELD", weight: 0.2, side: "position_routed",
    canTriggerCircuitBreaker: false, offEpa: -0.012, defEpa: 0, sackMult: 0.02, intMult: 0.02, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.06,
  },
  RB1_OUT_SUSPENDED_OR_CONCUSSION: {
    id: "RB1_OUT_SUSPENDED_OR_CONCUSSION", family: "SKILL_TRENCH_SHOCKS", weight: 0.26, side: "offense_rush",
    canTriggerCircuitBreaker: false, offEpa: -0.016, defEpa: 0, sackMult: 0.02, intMult: 0.01, defSackMult: 0, passRate: 0.022, fgProb: 0, cqr: 0.06,
  },
  WR1_OR_TE1_OUT_OR_IR_MIDWEEK: {
    id: "WR1_OR_TE1_OUT_OR_IR_MIDWEEK", family: "SKILL_TRENCH_SHOCKS", weight: 0.28, side: "offense_pass",
    canTriggerCircuitBreaker: false, offEpa: -0.022, defEpa: 0, sackMult: 0.03, intMult: 0.04, defSackMult: 0, passRate: -0.018, fgProb: 0, cqr: 0.07,
  },
  OL_STARTER_OUT_OR_IR_MIDWEEK: {
    id: "OL_STARTER_OUT_OR_IR_MIDWEEK", family: "SKILL_TRENCH_SHOCKS", weight: 0.24, side: "offense_trench",
    canTriggerCircuitBreaker: false, offEpa: -0.018, defEpa: 0, sackMult: 0.11, intMult: 0.03, defSackMult: 0, passRate: -0.012, fgProb: 0, cqr: 0.06,
  },
  DEF_FRONT_EDGE_DL_LB_OUT_OR_IR: {
    id: "DEF_FRONT_EDGE_DL_LB_OUT_OR_IR", family: "SKILL_TRENCH_SHOCKS", weight: 0.22, side: "defense_front",
    canTriggerCircuitBreaker: false, offEpa: 0, defEpa: 0.02, sackMult: 0, intMult: 0, defSackMult: -0.1, passRate: 0, fgProb: 0, cqr: 0.05,
  },
  DEF_SECONDARY_CB_S_OUT_OR_IR: {
    id: "DEF_SECONDARY_CB_S_OUT_OR_IR", family: "SKILL_TRENCH_SHOCKS", weight: 0.24, side: "defense_secondary",
    canTriggerCircuitBreaker: false, offEpa: 0, defEpa: 0.022, sackMult: 0, intMult: 0, defSackMult: -0.03, passRate: 0, fgProb: 0, cqr: 0.06,
  },
  STARTER_CLUSTER_INJURY_WAVE: {
    id: "STARTER_CLUSTER_INJURY_WAVE", family: "SKILL_TRENCH_SHOCKS", weight: 0.28, side: "both",
    canTriggerCircuitBreaker: false, offEpa: -0.016, defEpa: 0.016, sackMult: 0.04, intMult: 0.03, defSackMult: -0.04, passRate: 0, fgProb: 0, cqr: 0.09,
  },
  STARTER_REINSTATED_FROM_IR_PUP: {
    id: "STARTER_REINSTATED_FROM_IR_PUP", family: "POSITIVE_ACTIVATIONS", weight: -0.18, side: "position_routed",
    canTriggerCircuitBreaker: false, offEpa: 0.014, defEpa: -0.018, sackMult: -0.03, intMult: -0.02, defSackMult: 0.1, passRate: 0, fgProb: 0, cqr: 0.03,
  },
  DESIGNATED_TO_RETURN_PRACTICE_WINDOW: {
    id: "DESIGNATED_TO_RETURN_PRACTICE_WINDOW", family: "POSITIVE_ACTIVATIONS", weight: -0.04, side: "informational",
    canTriggerCircuitBreaker: false, offEpa: 0, defEpa: 0, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.02,
  },
  HIGH_PROFILE_MIDSEASON_ACQUISITION: {
    id: "HIGH_PROFILE_MIDSEASON_ACQUISITION", family: "POSITIVE_ACTIVATIONS", weight: 0.08, side: "position_routed",
    canTriggerCircuitBreaker: false, offEpa: -0.004, defEpa: 0, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.04,
  },
  KICKER_INJURED_OR_EMERGENCY_SIGNING: {
    id: "KICKER_INJURED_OR_EMERGENCY_SIGNING", family: "SPECIAL_TEAMS", weight: 0.2, side: "special_teams",
    canTriggerCircuitBreaker: false, offEpa: -0.004, defEpa: 0, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: -0.065, cqr: 0.04,
  },
  PUNTER_OR_LONG_SNAPPER_DISRUPTION: {
    id: "PUNTER_OR_LONG_SNAPPER_DISRUPTION", family: "SPECIAL_TEAMS", weight: 0.14, side: "special_teams",
    canTriggerCircuitBreaker: false, offEpa: -0.004, defEpa: 0.004, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: -0.025, cqr: 0.03,
  },
  SHORT_WEEK_COMPOUNDING: {
    id: "SHORT_WEEK_COMPOUNDING", family: "SCHEDULE_TRAVEL_FATIGUE", weight: 0.15, side: "fatigue_2h",
    canTriggerCircuitBreaker: false, offEpa: -0.01, defEpa: 0.01, sackMult: 0.03, intMult: 0.02, defSackMult: -0.03, passRate: 0, fgProb: 0, cqr: 0.05,
  },
  THREE_GAMES_IN_11_DAYS_COMPRESSION: {
    id: "THREE_GAMES_IN_11_DAYS_COMPRESSION", family: "SCHEDULE_TRAVEL_FATIGUE", weight: 0.18, side: "fatigue_2h",
    canTriggerCircuitBreaker: false, offEpa: -0.012, defEpa: 0.014, sackMult: 0.04, intMult: 0.02, defSackMult: -0.04, passRate: 0, fgProb: 0, cqr: 0.05,
  },
  POST_OVERTIME_SHORT_RECOVERY: {
    id: "POST_OVERTIME_SHORT_RECOVERY", family: "SCHEDULE_TRAVEL_FATIGUE", weight: 0.14, side: "fatigue_2h",
    canTriggerCircuitBreaker: false, offEpa: -0.008, defEpa: 0.012, sackMult: 0.02, intMult: 0.02, defSackMult: -0.03, passRate: 0, fgProb: 0, cqr: 0.04,
  },
  CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK: {
    id: "CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK", family: "SCHEDULE_TRAVEL_FATIGUE", weight: 0.14, side: "travel_circadian",
    canTriggerCircuitBreaker: false, offEpa: -0.012, defEpa: 0.008, sackMult: 0.02, intMult: 0.02, defSackMult: -0.02, passRate: 0, fgProb: 0, cqr: 0.04,
  },
  POST_BYE_PREPARATION_BOOST: {
    id: "POST_BYE_PREPARATION_BOOST", family: "SCHEDULE_TRAVEL_FATIGUE", weight: -0.1, side: "both",
    canTriggerCircuitBreaker: false, offEpa: 0.012, defEpa: -0.01, sackMult: -0.02, intMult: -0.02, defSackMult: 0.02, passRate: 0, fgProb: 0, cqr: 0,
  },
  REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE: {
    id: "REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE", family: "NARRATIVE_STAKES_REGIME", weight: -0.1, side: "targeted_offense",
    canTriggerCircuitBreaker: false, offEpa: 0.01, defEpa: 0, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0.012, fgProb: 0, cqr: 0.05,
  },
  DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES: {
    id: "DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES", family: "NARRATIVE_STAKES_REGIME", weight: -0.06, side: "stakes",
    canTriggerCircuitBreaker: false, offEpa: 0.005, defEpa: -0.005, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0,
  },
  ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME: {
    id: "ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME", family: "NARRATIVE_STAKES_REGIME", weight: 0.2, side: "late_season_effort",
    canTriggerCircuitBreaker: false, offEpa: -0.014, defEpa: 0.014, sackMult: 0.04, intMult: 0.04, defSackMult: -0.04, passRate: 0, fgProb: 0, cqr: 0.06,
  },
  CONTRACT_INCENTIVE_OR_MILESTONE_WATCH: {
    id: "CONTRACT_INCENTIVE_OR_MILESTONE_WATCH", family: "NARRATIVE_STAKES_REGIME", weight: -0.04, side: "player_prop_watch",
    canTriggerCircuitBreaker: false, offEpa: 0, defEpa: 0, sackMult: 0, intMult: 0, defSackMult: 0, passRate: 0, fgProb: 0, cqr: 0.02,
  },
  SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK: {
    id: "SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK", family: "WEATHER_ATMOSPHERE", weight: 0.22, side: "weather",
    canTriggerCircuitBreaker: false, offEpa: -0.02, defEpa: 0, sackMult: 0, intMult: 0.06, defSackMult: 0, passRate: -0.045, fgProb: -0.055, cqr: 0.07,
  },
  HOME_PRIMETIME_ATMOSPHERE_SPOT: {
    id: "HOME_PRIMETIME_ATMOSPHERE_SPOT", family: "WEATHER_ATMOSPHERE", weight: -0.06, side: "home_atmosphere",
    canTriggerCircuitBreaker: false, offEpa: 0.006, defEpa: -0.006, sackMult: 0, intMult: 0, defSackMult: 0.03, passRate: 0, fgProb: 0, cqr: 0,
  },
};

export interface TeamLiveTransactionInput {
  readonly description: string;
  readonly position?: string;
}

export interface TeamLiveInjuryInput {
  readonly player: string;
  readonly position?: string;
  readonly status: string;
  readonly shortComment?: string;
}

export interface TeamLiveScheduleInput {
  readonly restDays?: number;
  readonly daysSpanLast3Games?: number;
  readonly prevGameWentOt?: boolean;
  readonly isShortWeekKickoff?: boolean;
  readonly isHome?: boolean;
  readonly isDivisional?: boolean;
  readonly tzShiftHours?: number;
  readonly altitudeShock?: boolean;
  readonly departedOcGrudge?: boolean;
  readonly week?: number;
  readonly winPct?: number;
  readonly gamesPlayed?: number;
}

export interface TeamLiveWeatherInput {
  readonly isIndoor?: boolean;
  readonly windMph?: number;
  readonly tempF?: number;
  readonly precipIn?: number;
  readonly isPrimetimeHome?: boolean;
}

export interface TeamLiveSituationalDisruptionInput {
  readonly team: string;
  readonly knownQb1?: string;
  readonly transactions?: readonly TeamLiveTransactionInput[];
  readonly headlines?: readonly string[];
  readonly injuries?: readonly TeamLiveInjuryInput[];
  readonly schedule?: TeamLiveScheduleInput;
  readonly weather?: TeamLiveWeatherInput;
}

export interface TriggeredLiveSituationalSignal {
  readonly id: LiveSituationalSignalId;
  readonly family: LiveSituationalSignalFamily;
  readonly weight: number;
  readonly evidence: string;
}

export interface TeamLiveSituationalDisruptionResult {
  readonly team: string;
  readonly signalsEvaluatedCount: number;
  readonly triggeredSignals: readonly TriggeredLiveSituationalSignal[];
  readonly flags: readonly LiveSituationalSignalId[];
  readonly turbulenceScore: number;
  readonly netTurbulenceScore: number;
  readonly severity: "CRITICAL" | "ELEVATED" | "POSITIVE_BOOST" | "NORMAL";
  readonly offEpaDelta: number;
  readonly defEpaDelta: number;
  readonly sackRateMultDelta: number;
  readonly intRateMultDelta: number;
  readonly defSackRateMultDelta: number;
  readonly passRateDelta: number;
  readonly fgMakeProbDelta: number;
  readonly cqrIntervalWidthMult: number;
  readonly blockBackingTeam: boolean;
  readonly blockBackingReason: string | null;
  readonly auditIgnoredTransactions: readonly string[];
}

export interface MatchupLiveSituationalDisruptionInput {
  readonly away: TeamLiveSituationalDisruptionInput;
  readonly home: TeamLiveSituationalDisruptionInput;
  /** Backed side from caller so fail-closed circuit breaker blocks backing a CRITICAL team. */
  readonly backedSide?: "away" | "home" | "total" | "none";
}

export interface MatchupLiveSituationalDisruptionResult {
  readonly away: TeamLiveSituationalDisruptionResult;
  readonly home: TeamLiveSituationalDisruptionResult;
  /** Net (home - away) orthogonal family deltas ready for `orthogonalizeAndShrink`. */
  readonly familyDeltaContributions: Required<{ [K in keyof FamilyDeltas]: number }>;
  readonly maxCqrIntervalWidthMult: number;
  readonly anyCriticalCircuitBreaker: boolean;
  readonly blockBackingTeam: boolean;
  readonly blockBackingReason: string | null;
}

function normPerson(s: string): string {
  return s
    .toLowerCase()
    .replace(/\./g, "")
    .replace(/'/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

function namesMatch(a: string, b: string): boolean {
  const na = normPerson(a);
  const nb = normPerson(b);
  if (!na || !nb) return false;
  if (na === nb) return true;
  const pa = na.split(" ");
  const pb = nb.split(" ");
  if (pa.length >= 2 && pb.length >= 2 && pa[pa.length - 1] === pb[pb.length - 1]) {
    if (pa[0]?.[0] === pb[0]?.[0] && (pa[0]!.length === 1 || pb[0]!.length === 1)) {
      return true;
    }
  }
  return false;
}

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

export function evaluateTeamLiveSituationalDisruption(
  input: TeamLiveSituationalDisruptionInput,
): TeamLiveSituationalDisruptionResult {
  if (!input || typeof input.team !== "string" || !input.team.trim()) {
    throw new Error("TeamLiveSituationalDisruptionInput.team is required");
  }
  const team = input.team.trim().toUpperCase();
  const knownQb1 = (input.knownQb1 ?? "").trim();
  const triggered = new Map<
    LiveSituationalSignalId,
    {
      spec: LiveSituationalSignalSpec;
      scale: number;
      evidence: string;
      offEpa: number;
      defEpa: number;
      defSackMult: number;
    }
  >();
  const auditIgnoredTransactions: string[] = [];

  const trigger = (
    id: LiveSituationalSignalId,
    evidence: string,
    scale = 1,
    overrides?: { offEpa?: number; defEpa?: number; defSackMult?: number },
  ) => {
    const spec = LIVE_SITUATIONAL_SIGNAL_CATALOG[id];
    const prev = triggered.get(id);
    if (prev && prev.scale >= scale) return;
    triggered.set(id, {
      spec,
      scale,
      evidence: evidence.slice(0, 180),
      offEpa: (overrides?.offEpa ?? spec.offEpa) * scale,
      defEpa: (overrides?.defEpa ?? spec.defEpa) * scale,
      defSackMult: (overrides?.defSackMult ?? spec.defSackMult) * scale,
    });
  };

  const headlineTexts = (input.headlines ?? []).map((h) => h.trim()).filter(Boolean);

  for (const tx of input.transactions ?? []) {
    const desc = tx.description.trim();
    const low = desc.toLowerCase();
    if (!desc) continue;
    const isPs = low.includes("practice squad");

    const qbRelMatch = desc.match(/(?:released|waived|cut)\s+qb\s+([A-Za-z'.-]+(?:\s+[A-Za-z'.-]+){0,3})/i);
    if (qbRelMatch && !isPs) {
      const qName = qbRelMatch[1]!.replace(/[.,;:]+$/, "").trim();
      const last = normPerson(qName).split(" ").pop() ?? "";
      const hlCorrob = headlineTexts.some(
        (h) => last && h.toLowerCase().includes(last) && /(?:released|cut|waived|bench|mcafee|accusations)/i.test(h),
      );
      if (!knownQb1 || namesMatch(qName, knownQb1) || hlCorrob) {
        trigger("QB1_RELEASED_OR_CUT_MIDWEEK", desc);
      } else {
        auditIgnoredTransactions.push(`DEPTH_QB_TRANSACTION: ${desc}`);
      }
      continue;
    }

    if (!isPs && /(?:suspended|reserve\/suspended)/i.test(desc)) {
      if (/conduct\s+detrimental|team\s+suspension/i.test(desc) || headlineTexts.some((h) => /conduct\s+detrimental/i.test(h))) {
        trigger("CONDUCT_DETRIMENTAL_TEAM_SUSPENSION", desc);
      } else {
        trigger("LEAGUE_SUSPENSION_POLICY_VIOLATION", desc);
      }
      if (/\b(?:rb|running back)\b/i.test(desc) || (tx.position ?? "").toUpperCase() === "RB") {
        trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", desc);
      }
      continue;
    }

    const reinstMatch = desc.match(/reinstated\s+(?:([A-Z]{1,4})\s+)?([A-Za-z'.-]+(?:\s+[A-Za-z'.-]+){0,3})\s+from\s+(?:the\s+)?(?:pup|physically unable|ir|injured reserve)/i);
    if (reinstMatch && !isPs) {
      const pos = (reinstMatch[1] ?? tx.position ?? "").toUpperCase();
      if (["DE", "EDGE", "DT", "DL", "LB", "OLB", "ILB"].includes(pos)) {
        trigger("STARTER_REINSTATED_FROM_IR_PUP", desc, 1, { offEpa: 0, defEpa: -0.02, defSackMult: 0.1 });
      } else if (["CB", "S", "FS", "SS", "DB"].includes(pos)) {
        trigger("STARTER_REINSTATED_FROM_IR_PUP", desc, 1, { offEpa: 0, defEpa: -0.016, defSackMult: 0.03 });
      } else {
        trigger("STARTER_REINSTATED_FROM_IR_PUP", desc, 1, { offEpa: 0.014, defEpa: 0, defSackMult: 0 });
      }
      continue;
    }

    if (/designated\s+.*\s+to\s+return\s+from\s+injured\s+reserve/i.test(desc)) {
      trigger("DESIGNATED_TO_RETURN_PRACTICE_WINDOW", desc);
      continue;
    }

    const irMatch = desc.match(/placed\s+(?:([A-Z]{1,4})\s+)?([A-Za-z'.-]+(?:\s+[A-Za-z'.-]+){0,3})\s+on\s+injured\s+reserve/i);
    if (irMatch && !isPs) {
      const pos = (irMatch[1] ?? tx.position ?? "").toUpperCase();
      if (["LT", "RT", "OT", "T"].includes(pos)) trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", desc, 1);
      else if (["C", "G", "OG", "LG", "RG", "OL"].includes(pos)) trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", desc, 0.5);
      else if (pos === "K") trigger("KICKER_INJURED_OR_EMERGENCY_SIGNING", desc);
      else if (pos === "P" || pos === "LS") trigger("PUNTER_OR_LONG_SNAPPER_DISRUPTION", desc);
      continue;
    }

    const stMatch = desc.match(/(?:signed|elevated|claimed)\s+(K|P|LS)\s+/i);
    if (stMatch) {
      if (stMatch[1]!.toUpperCase() === "K") trigger("KICKER_INJURED_OR_EMERGENCY_SIGNING", desc);
      else trigger("PUNTER_OR_LONG_SNAPPER_DISRUPTION", desc);
      continue;
    }

    if (/agreed\s+to\s+terms|traded\s+for|claimed\s+qb/i.test(desc)) {
      trigger("HIGH_PROFILE_MIDSEASON_ACQUISITION", desc);
    }
  }

  for (const h of headlineTexts) {
    if (/(?:released|cut|parts?\s+ways|waived).*(?:quarterback|\bqb\b|rodgers)/i.test(h)) {
      trigger("QB1_RELEASED_OR_CUT_MIDWEEK", h);
    }
    if (/without\s+(?:qb\s+|quarterback\s+)?[A-Z]|battle\s+of\s+backup\s+qbs/i.test(h)) {
      trigger("QB1_OUT_OR_IR_MULTI_WEEK", h);
    }
    if (/\b(?:bench|benched|benching|turn(?:s|ed)?\s+to\s+.*as\s+starting\s+quarterback)\b/i.test(h)) {
      trigger("QB1_BENCHED_TRANSITION", h);
    }
    if (/(?:qb|quarterback)\b.*\b(?:ankle|concussion|sits?\s+out|dnp|questionable)\b/i.test(h)) {
      trigger("QB1_CONCUSSION_OR_DNP_MIDWEEK", h);
    }
    if (/makes\s+(?:his\s+)?(?:home\s+)?debut|second\s+act/i.test(h)) {
      trigger("QB1_RETURN_OR_DEBUT_TRANSITION", h);
    }
    if (/(?:fire[sd]?|dismiss(?:ed)?)\s+(?:head\s+coach|\bhc\b)/i.test(h)) {
      trigger("HC_FIRED_OR_INTERIM_TAKEOVER", h);
    } else if (/(?:fire[sd]?|dismiss(?:ed)?|stripped)\s+(?:offensive\s+coordinator|\boc\b|play[\s-]?call)/i.test(h)) {
      trigger("OC_FIRED_OR_PLAYCALLER_STRIPPED", h);
    } else if (/(?:fire[sd]?|dismiss(?:ed)?)\s+(?:defensive\s+coordinator|\bdc\b)/i.test(h)) {
      trigger("DC_FIRED_OR_INTERIM_DC_TAKEOVER", h);
    }
    if (/\b(?:accusations|defends?\s+himself|fallout|mcafee|podcast|scorched-earth|locker\s+room|rift|mutiny|controversy)\b/i.test(h)) {
      trigger("COACHING_LOCKER_ROOM_TURBULENCE", h);
    }
    if (/\bsimplifying\s+(?:the\s+)?(?:operation|offense|playbook|scheme)/i.test(h)) {
      trigger("SCHEME_SIMPLIFICATION_MIDWEEK", h);
    }
    if (/\d+-game\s+(?:losing\s+)?skid|\blimp(?:s|ing)?\s+in\b|\bhot\s+seat\b/i.test(h)) {
      trigger("COACHING_HOT_SEAT_OR_LOSING_SKID_SPIRAL", h);
    }
    if (/conduct\s+detrimental/i.test(h)) {
      trigger("CONDUCT_DETRIMENTAL_TEAM_SUSPENSION", h);
    } else if (/league\s+suspension|policy\s+violation/i.test(h)) {
      trigger("LEAGUE_SUSPENSION_POLICY_VIOLATION", h);
    }
    if (/\b(?:insinuations|arrest|lawsuit|harassment|trying\s+to\s+contact\s+ex|investigation)\b/i.test(h)) {
      trigger("OFF_FIELD_LEGAL_OR_PERSONAL_DISTRACTION", h);
    }
    if (/trade\s+request|hold[\s-]?in|holdout|disgruntled/i.test(h)) {
      trigger("TRADE_REQUEST_HOLD_IN_OR_DISGRUNTLED_STAR", h);
    }
    if (/\brb\s+[A-Z].*\b(?:out|concussion\s+protocol|suspended)\b/i.test(h)) {
      const expectsPlay = /expect.*to\s+play/i.test(h);
      trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", h, expectsPlay ? 0.5 : 1);
    }
    if (/\bamong\s+(?:4|5|6|7)\s+starters\b/i.test(h)) {
      trigger("STARTER_CLUSTER_INJURY_WAVE", h);
    }
    if (/revenge|fittingly\s+against|former\s+(?:team|coach|oc)/i.test(h)) {
      trigger("REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE", h);
    }
    if (/first\s+place|division\s+lead|must[\s-]win/i.test(h)) {
      trigger("DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES", h);
    }
    if (/rookie\s+wall|eliminated|tanking|woeful/i.test(h)) {
      trigger("ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME", h);
    }
    if (/contract\s+incentive|milestone|record\s+watch/i.test(h)) {
      trigger("CONTRACT_INCENTIVE_OR_MILESTONE_WATCH", h);
    }
  }

  let outCount = 0;
  let qCount = 0;
  for (const inj of input.injuries ?? []) {
    const pos = (inj.position ?? "").toUpperCase();
    const st = inj.status.trim().toLowerCase();
    const isOut = st === "out" || st === "doubtful" || st === "suspended";
    const isQ = st === "questionable";
    if (isOut) outCount += 1;
    if (isQ) qCount += 1;
    if (pos === "QB" && knownQb1 && namesMatch(inj.player, knownQb1)) {
      if (isOut || st.includes("injured reserve")) trigger("QB1_OUT_OR_IR_MULTI_WEEK", `${inj.player} (${inj.status})`);
      else if (isQ) trigger("QB1_CONCUSSION_OR_DNP_MIDWEEK", `${inj.player} (${inj.status})`);
    } else if (isOut && pos === "RB") {
      trigger("RB1_OUT_SUSPENDED_OR_CONCUSSION", `${inj.player} (${inj.status})`);
    } else if (isOut && (pos === "WR" || pos === "TE")) {
      trigger("WR1_OR_TE1_OUT_OR_IR_MIDWEEK", `${inj.player} (${inj.status})`);
    } else if (isOut && ["LT", "RT", "OT", "T"].includes(pos)) {
      trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", `${inj.player} (${inj.status})`, 1);
    } else if (isOut && ["C", "G", "OG", "LG", "RG", "OL"].includes(pos)) {
      trigger("OL_STARTER_OUT_OR_IR_MIDWEEK", `${inj.player} (${inj.status})`, 0.5);
    } else if (isOut && ["DE", "DT", "DL", "EDGE", "LB", "OLB", "ILB"].includes(pos)) {
      trigger("DEF_FRONT_EDGE_DL_LB_OUT_OR_IR", `${inj.player} (${inj.status})`);
    } else if (isOut && ["CB", "S", "FS", "SS", "DB"].includes(pos)) {
      trigger("DEF_SECONDARY_CB_S_OUT_OR_IR", `${inj.player} (${inj.status})`);
    } else if ((isOut || isQ) && pos === "K") {
      trigger("KICKER_INJURED_OR_EMERGENCY_SIGNING", `${inj.player} (${inj.status})`);
    }
  }
  if (outCount + qCount >= 4) {
    trigger("STARTER_CLUSTER_INJURY_WAVE", `${outCount} Out + ${qCount} Questionable`);
  }

  const sched = input.schedule;
  if (sched) {
    if ((sched.daysSpanLast3Games ?? 14) <= 11.5) {
      trigger("THREE_GAMES_IN_11_DAYS_COMPRESSION", `3-in-${sched.daysSpanLast3Games} days`);
    }
    if (sched.prevGameWentOt) {
      trigger("POST_OVERTIME_SHORT_RECOVERY", "Previous game OT");
    }
    if ((sched.tzShiftHours ?? 0) >= 2 || sched.altitudeShock) {
      trigger("CROSS_COUNTRY_CIRCADIAN_OR_ALTITUDE_SHOCK", "Travel/altitude shock");
    }
    if ((sched.restDays ?? 7) >= 10) {
      trigger("POST_BYE_PREPARATION_BOOST", `Rest days ${sched.restDays}`);
    }
    if (sched.departedOcGrudge) {
      trigger("REVENGE_OR_DEPARTED_COORDINATOR_GRUDGE", "Departed OC grudge");
    }
    if (sched.isDivisional && (sched.winPct ?? 0.5) >= 0.45) {
      trigger("DIVISIONAL_FIRST_PLACE_OR_MUST_WIN_STAKES", "Divisional stakes");
    }
    if ((sched.week ?? 0) >= 12 && (sched.gamesPlayed ?? 0) >= 10 && (sched.winPct ?? 0.5) <= 0.275) {
      trigger("ELIMINATED_TANK_OR_ROOKIE_WALL_REGIME", "Eliminated late-season regime");
    }
  }

  const wx = input.weather;
  if (wx) {
    if (!wx.isIndoor && ((wx.windMph ?? 0) >= 16 || (wx.tempF ?? 65) <= 26 || (wx.precipIn ?? 0) >= 0.12)) {
      trigger("SEVERE_WEATHER_WIND_COLD_PRECIP_SHOCK", "Severe outdoor weather");
    }
    if (wx.isPrimetimeHome && (sched?.isShortWeekKickoff || sched?.isHome)) {
      trigger("HOME_PRIMETIME_ATMOSPHERE_SPOT", "Home primetime atmosphere");
    }
  }

  const posBase = Array.from(triggered.values()).reduce(
    (s, x) => s + Math.max(0, x.spec.weight * x.scale),
    0,
  );
  if (sched?.isShortWeekKickoff && posBase > 0) {
    trigger("SHORT_WEEK_COMPOUNDING", "Short-week compounding on active disruption", 1);
  }

  const triggeredList = Array.from(triggered.values());
  const turbulenceScore = Math.min(
    1,
    Number(triggeredList.reduce((s, x) => s + Math.max(0, x.spec.weight * x.scale), 0).toFixed(4)),
  );
  const netTurbulenceScore = Number(
    clamp(triggeredList.reduce((s, x) => s + x.spec.weight * x.scale, 0), -0.35, 1).toFixed(4),
  );
  const offEpaDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.offEpa, 0), -0.095, 0.045).toFixed(4),
  );
  const defEpaDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.defEpa, 0), -0.045, 0.065).toFixed(4),
  );
  const sackRateMultDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.spec.sackMult * x.scale, 0), -0.1, 0.24).toFixed(4),
  );
  const intRateMultDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.spec.intMult * x.scale, 0), -0.05, 0.24).toFixed(4),
  );
  const defSackRateMultDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.defSackMult, 0), -0.22, 0.2).toFixed(4),
  );
  const passRateDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.spec.passRate * x.scale, 0), -0.07, 0.05).toFixed(4),
  );
  const fgMakeProbDelta = Number(
    clamp(triggeredList.reduce((s, x) => s + x.spec.fgProb * x.scale, 0), -0.1, 0.02).toFixed(4),
  );
  const cqrIntervalWidthMult = Number(
    clamp(1 + triggeredList.reduce((s, x) => s + x.spec.cqr * x.scale, 0), 1, 1.38).toFixed(4),
  );

  const hasBreaker = triggeredList.some((x) => x.spec.canTriggerCircuitBreaker);
  const blockBackingTeam = (turbulenceScore >= 0.7 && hasBreaker) || offEpaDelta <= -0.055;
  const severity: TeamLiveSituationalDisruptionResult["severity"] = blockBackingTeam || turbulenceScore >= 0.7
    ? "CRITICAL"
    : turbulenceScore >= 0.3
      ? "ELEVATED"
      : triggeredList.some((x) => x.spec.weight < 0)
        ? "POSITIVE_BOOST"
        : "NORMAL";

  return {
    team,
    signalsEvaluatedCount: Object.keys(LIVE_SITUATIONAL_SIGNAL_CATALOG).length,
    triggeredSignals: triggeredList.map((x) => ({
      id: x.spec.id,
      family: x.spec.family,
      weight: Number((x.spec.weight * x.scale).toFixed(4)),
      evidence: x.evidence,
    })),
    flags: triggeredList.map((x) => x.spec.id),
    turbulenceScore,
    netTurbulenceScore,
    severity,
    offEpaDelta,
    defEpaDelta,
    sackRateMultDelta,
    intRateMultDelta,
    defSackRateMultDelta,
    passRateDelta,
    fgMakeProbDelta,
    cqrIntervalWidthMult,
    blockBackingTeam,
    blockBackingReason: blockBackingTeam
      ? `STAGE5_TURBULENCE_CIRCUIT_BREAKER: CRITICAL midweek shock on ${team} (score=${turbulenceScore.toFixed(2)})`
      : null,
    auditIgnoredTransactions,
  };
}

function teamProbDeltas(res: TeamLiveSituationalDisruptionResult) {
  let pressure = 0;
  let weather = 0;
  let restFatigue = 0;
  let coveragePersonnel = 0;
  let qbSkillScript = 0;
  let marketMicrostructure = 0;

  for (const sig of res.triggeredSignals) {
    const spec = LIVE_SITUATIONAL_SIGNAL_CATALOG[sig.id];
    const netUnit = spec.offEpa - spec.defEpa;
    switch (sig.family) {
      case "QB_AVAILABILITY":
        qbSkillScript += netUnit * 0.45;
        break;
      case "COACHING_LOCKER_ROOM":
        qbSkillScript += spec.offEpa * 0.4;
        coveragePersonnel -= spec.defEpa * 0.4;
        break;
      case "DISCIPLINE_OFF_FIELD":
        qbSkillScript += spec.offEpa * 0.35;
        marketMicrostructure += spec.offEpa * 0.15;
        break;
      case "SKILL_TRENCH_SHOCKS":
        if (sig.id === "OL_STARTER_OUT_OR_IR_MIDWEEK" || sig.id === "DEF_FRONT_EDGE_DL_LB_OUT_OR_IR") {
          pressure += netUnit * 0.45;
        } else {
          coveragePersonnel += netUnit * 0.45;
        }
        break;
      case "POSITIVE_ACTIVATIONS":
        if (res.defSackRateMultDelta > 0) pressure += 0.008;
        else coveragePersonnel += netUnit * 0.35;
        break;
      case "SPECIAL_TEAMS":
        marketMicrostructure += res.fgMakeProbDelta * 0.25;
        break;
      case "SCHEDULE_TRAVEL_FATIGUE":
        restFatigue += netUnit * 0.4;
        break;
      case "NARRATIVE_STAKES_REGIME":
        qbSkillScript += netUnit * 0.35;
        break;
      case "WEATHER_ATMOSPHERE":
        weather += netUnit * 0.3;
        break;
    }
  }
  return { pressure, weather, restFatigue, coveragePersonnel, qbSkillScript, marketMicrostructure };
}

export function evaluateMatchupLiveSituationalDisruption(
  input: MatchupLiveSituationalDisruptionInput,
): MatchupLiveSituationalDisruptionResult {
  const away = evaluateTeamLiveSituationalDisruption(input.away);
  const home = evaluateTeamLiveSituationalDisruption(input.home);
  const aD = teamProbDeltas(away);
  const hD = teamProbDeltas(home);

  const familyDeltaContributions = {
    pressure: Number(clamp(hD.pressure - aD.pressure, -0.05, 0.05).toFixed(6)),
    weather: Number(clamp(hD.weather - aD.weather, -0.05, 0.05).toFixed(6)),
    restFatigue: Number(clamp(hD.restFatigue - aD.restFatigue, -0.05, 0.05).toFixed(6)),
    coveragePersonnel: Number(clamp(hD.coveragePersonnel - aD.coveragePersonnel, -0.05, 0.05).toFixed(6)),
    qbSkillScript: Number(clamp(hD.qbSkillScript - aD.qbSkillScript, -0.05, 0.05).toFixed(6)),
    marketMicrostructure: Number(clamp(hD.marketMicrostructure - aD.marketMicrostructure, -0.05, 0.05).toFixed(6)),
  };

  const anyCriticalCircuitBreaker = away.blockBackingTeam || home.blockBackingTeam;
  let blockBackingTeam = false;
  let blockBackingReason: string | null = null;
  if (input.backedSide === "away" && away.blockBackingTeam) {
    blockBackingTeam = true;
    blockBackingReason = away.blockBackingReason;
  } else if (input.backedSide === "home" && home.blockBackingTeam) {
    blockBackingTeam = true;
    blockBackingReason = home.blockBackingReason;
  } else if (!input.backedSide && anyCriticalCircuitBreaker) {
    blockBackingTeam = true;
    blockBackingReason = away.blockBackingReason ?? home.blockBackingReason;
  }

  return {
    away,
    home,
    familyDeltaContributions,
    maxCqrIntervalWidthMult: Math.max(away.cqrIntervalWidthMult, home.cqrIntervalWidthMult),
    anyCriticalCircuitBreaker,
    blockBackingTeam,
    blockBackingReason,
  };
}

export function addLiveRadarDeltasToFamilies(
  familyDeltas: FamilyDeltas,
  contrib: Required<{ [K in keyof FamilyDeltas]: number }>,
): FamilyDeltas {
  const add = (cur: FamilyDelta | undefined, d: number): FamilyDelta | undefined => {
    if (d === 0) return cur;
    if (Array.isArray(cur)) return [...cur, d];
    return Number((((cur as number | undefined) ?? 0) + d).toFixed(6));
  };
  return {
    ...familyDeltas,
    ...(add(familyDeltas.pressure, contrib.pressure) !== undefined
      ? { pressure: add(familyDeltas.pressure, contrib.pressure) }
      : {}),
    ...(add(familyDeltas.weather, contrib.weather) !== undefined
      ? { weather: add(familyDeltas.weather, contrib.weather) }
      : {}),
    ...(add(familyDeltas.restFatigue, contrib.restFatigue) !== undefined
      ? { restFatigue: add(familyDeltas.restFatigue, contrib.restFatigue) }
      : {}),
    ...(add(familyDeltas.coveragePersonnel, contrib.coveragePersonnel) !== undefined
      ? { coveragePersonnel: add(familyDeltas.coveragePersonnel, contrib.coveragePersonnel) }
      : {}),
    ...(add(familyDeltas.qbSkillScript, contrib.qbSkillScript) !== undefined
      ? { qbSkillScript: add(familyDeltas.qbSkillScript, contrib.qbSkillScript) }
      : {}),
    ...(add(familyDeltas.marketMicrostructure, contrib.marketMicrostructure) !== undefined
      ? { marketMicrostructure: add(familyDeltas.marketMicrostructure, contrib.marketMicrostructure) }
      : {}),
  };
}
