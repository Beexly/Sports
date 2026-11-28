import { buildFixtureKey, normalizeLeague } from "./fixture-key";

export const BASELINE_POLL_INTERVAL_MS = 15_000;
export const HOT_POLL_INTERVAL_MS = 2_500;
export const NFL_INACTIVE_WINDOW_MINUTES = 90;
export const DEFAULT_NBA_REPORT_WINDOW_START_MINUTES = 17 * 60 + 25;
export const DEFAULT_NBA_REPORT_WINDOW_END_MINUTES = 17 * 60 + 45;
export const DEFAULT_ALERT_TTL_MS = 15 * 60 * 1_000;

export type PollingTriggerReason =
  | "NFL_T_MINUS_90M"
  | "NBA_INJURY_REPORT_1730_ET"
  | "BREAKING_INJURY_ALERT";

export interface ScheduledFixture {
  league: string;
  startTimeUtc: string | Date;
  awayTeam: string;
  homeTeam: string;
  fixtureKey?: string;
}

export interface BreakingInjuryAlert {
  id?: string;
  fixtureKey?: string;
  league?: string;
  player?: string;
  status?: string;
  severity?: string;
  reportedAtUtc: string | Date;
  ttlMs?: number;
}

export interface EasternClockInfo {
  date: string;
  time24: string;
  hour: number;
  minute: number;
  minutesOfDay: number;
  utcOffsetMinutes: number;
  isDst: boolean;
}

export interface PollingWindowOptions {
  baselineIntervalMs?: number;
  hotIntervalMs?: number;
  nflWindowMinutes?: number;
  nbaWindowStartMinutesEt?: number;
  nbaWindowEndMinutesEt?: number;
}

export interface PollingWindowEvaluation {
  evaluatedAtUtc: string;
  mode: "hot" | "baseline";
  pollIntervalMs: number;
  triggers: PollingTriggerReason[];
  activeFixtureKeys: string[];
  activeAlertIds: string[];
  etClock: EasternClockInfo;
}

const ET_FORMATTER = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/New_York",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
  hourCycle: "h23",
});

function toDate(value: string | Date, label: string): Date {
  const d = value instanceof Date ? new Date(value.getTime()) : new Date(value);
  if (Number.isNaN(d.getTime())) {
    throw new Error(`Invalid ${label}: ${String(value)}`);
  }
  return d;
}

export function getEasternClock(nowUtc: string | Date): EasternClockInfo {
  const dateObj = toDate(nowUtc, "nowUtc");
  const parts = ET_FORMATTER.formatToParts(dateObj);
  const map: Record<string, string> = {};
  for (const part of parts) {
    if (part.type !== "literal") {
      map[part.type] = part.value;
    }
  }

  const year = Number(map.year);
  const month = Number(map.month);
  const day = Number(map.day);
  const hour = Number(map.hour);
  const minute = Number(map.minute);
  const second = Number(map.second);

  const etAsUtcMs = Date.UTC(year, month - 1, day, hour, minute, second);
  const utcWholeSecondsMs = Math.floor(dateObj.getTime() / 1_000) * 1_000;
  const utcOffsetMinutes = Math.round((etAsUtcMs - utcWholeSecondsMs) / 60_000);
  const isDst = utcOffsetMinutes === -240;

  const pad = (n: number) => String(n).padStart(2, "0");
  return {
    date: `${year}-${pad(month)}-${pad(day)}`,
    time24: `${pad(hour)}:${pad(minute)}:${pad(second)}`,
    hour,
    minute,
    minutesOfDay: hour * 60 + minute,
    utcOffsetMinutes,
    isDst,
  };
}

export function isEasternDst(nowUtc: string | Date): boolean {
  return getEasternClock(nowUtc).isDst;
}

function resolveFixtureKeySafe(fixture: ScheduledFixture): string {
  if (fixture.fixtureKey) {
    return fixture.fixtureKey;
  }
  return buildFixtureKey({
    league: fixture.league,
    startTimeUtc: fixture.startTimeUtc,
    awayTeam: fixture.awayTeam,
    homeTeam: fixture.homeTeam,
  });
}

/**
 * Evaluates whether live pricing polling should accelerate to sub-5s cadence.
 *
 * Hot triggers:
 *   1. T-90m NFL pre-kickoff inactive list window (0 <= kickoff - now <= 90m)
 *   2. 5:30 PM ET NBA official injury report window (22:30 UTC EST / 21:30 UTC EDT)
 *   3. Explicit breaking-news injury alerts within their active TTL
 */
export function evaluatePollingWindow(
  nowUtc: string | Date,
  fixtures: ScheduledFixture[],
  alerts: BreakingInjuryAlert[] = [],
  options?: PollingWindowOptions,
): PollingWindowEvaluation {
  const nowDate = toDate(nowUtc, "nowUtc");
  const nowMs = nowDate.getTime();
  const etClock = getEasternClock(nowDate);

  const baselineIntervalMs =
    options?.baselineIntervalMs ?? BASELINE_POLL_INTERVAL_MS;
  const hotIntervalMs = Math.min(
    4_000,
    options?.hotIntervalMs ?? HOT_POLL_INTERVAL_MS,
  );
  const nflWindowMinutes =
    options?.nflWindowMinutes ?? NFL_INACTIVE_WINDOW_MINUTES;
  const nbaStartEt =
    options?.nbaWindowStartMinutesEt ?? DEFAULT_NBA_REPORT_WINDOW_START_MINUTES;
  const nbaEndEt =
    options?.nbaWindowEndMinutesEt ?? DEFAULT_NBA_REPORT_WINDOW_END_MINUTES;

  const triggers = new Set<PollingTriggerReason>();
  const activeFixtureKeys = new Set<string>();
  const activeAlertIds: string[] = [];

  let hasActiveNbaSlate = false;
  const nbaKeysForSlate: string[] = [];

  for (const fixture of fixtures) {
    const league = normalizeLeague(fixture.league);
    const startMs = toDate(fixture.startTimeUtc, "fixture.startTimeUtc").getTime();
    const diffMinutes = (startMs - nowMs) / 60_000;
    const fKey = resolveFixtureKeySafe(fixture);

    if (league === "NFL" && diffMinutes >= 0 && diffMinutes <= nflWindowMinutes) {
      triggers.add("NFL_T_MINUS_90M");
      activeFixtureKeys.add(fKey);
    }

    if (league === "NBA") {
      const fixtureEtDate = getEasternClock(startMs === 0 ? nowDate : new Date(startMs)).date;
      const withinSlateHorizon = diffMinutes >= -60 && diffMinutes <= 18 * 60;
      if (fixtureEtDate === etClock.date || withinSlateHorizon) {
        hasActiveNbaSlate = true;
        nbaKeysForSlate.push(fKey);
      }
    }
  }

  if (
    hasActiveNbaSlate &&
    etClock.minutesOfDay >= nbaStartEt &&
    etClock.minutesOfDay <= nbaEndEt
  ) {
    triggers.add("NBA_INJURY_REPORT_1730_ET");
    for (const key of nbaKeysForSlate) {
      activeFixtureKeys.add(key);
    }
  }

  for (let i = 0; i < alerts.length; i++) {
    const alert = alerts[i];
    if (!alert) continue;
    const reportedMs = toDate(alert.reportedAtUtc, "alert.reportedAtUtc").getTime();
    const ttlMs = alert.ttlMs ?? DEFAULT_ALERT_TTL_MS;
    const ageMs = nowMs - reportedMs;
    if (ageMs >= 0 && ageMs <= ttlMs) {
      triggers.add("BREAKING_INJURY_ALERT");
      activeAlertIds.push(alert.id ?? `alert-${i}`);
      if (alert.fixtureKey) {
        activeFixtureKeys.add(alert.fixtureKey);
      }
    }
  }

  const triggerList = Array.from(triggers);
  const mode = triggerList.length > 0 ? "hot" : "baseline";

  return {
    evaluatedAtUtc: nowDate.toISOString(),
    mode,
    pollIntervalMs: mode === "hot" ? hotIntervalMs : baselineIntervalMs,
    triggers: triggerList,
    activeFixtureKeys: Array.from(activeFixtureKeys),
    activeAlertIds,
    etClock,
  };
}
