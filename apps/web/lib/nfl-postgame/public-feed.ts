import { db, isStubMode } from "@sports/db";
import {
  isNeonSleepWindow as isSharedNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import { NFL_2026_SCHEDULE_WINDOWS, resolveActiveNflSlate } from "../packages/current-slate-meta";

export interface StandingsTeamRow {
  readonly team: string;
  readonly division: string;
  readonly conference: "AFC" | "NFC";
  readonly wins: number;
  readonly losses: number;
  readonly ties: number;
  readonly winPct: string;
  readonly winPctNum: number;
  readonly pf: number;
  readonly pa: number;
  readonly pd: number;
}

export interface Week11GameRow {
  readonly week: number;
  readonly day: string;
  readonly date: string;
  readonly timeEt: string;
  readonly status: string;
  readonly visitor: string;
  readonly visitorPts: number | null;
  readonly home: string;
  readonly homePts: number | null;
  readonly resultMargin: string;
}

export interface SlateGameItem {
  readonly day: string;
  readonly date: string;
  readonly timeEt: string;
  readonly matchup: string;
  readonly away: string;
  readonly home: string;
  readonly label: string;
  /** UTC kickoff. Only present when the row came from a verified schedule. */
  readonly kickoffIso?: string;
}

export interface ActiveNflSlateBanner {
  readonly phase: "WEEK_11_MNF" | "WEEK_12_THANKSGIVING" | "WEEK_12_SUNDAY" | "WEEK_13" | "FUTURE_SLATE";
  readonly week: number;
  readonly eyebrow: string;
  readonly headline: string;
  readonly summary: string;
  readonly games: readonly SlateGameItem[];
}

export interface CompletedGameScoreSummary {
  readonly scoreLine: string;
  readonly margin: string;
}

export interface PublicNflPostgameFeed {
  readonly schemaVersion: string;
  readonly generatedAtUtc: string;
  readonly asOf: string;
  readonly season: number;
  readonly activeWeek: number;
  readonly sourceMode: "neon-live" | "remote-feed" | "sleep-window-fallback" | "static-fallback";
  readonly afcStandings: readonly StandingsTeamRow[];
  readonly nfcStandings: readonly StandingsTeamRow[];
  readonly week11Games: readonly Week11GameRow[];
  readonly week12HolidayGames: readonly SlateGameItem[];
  readonly week12SundayGames: readonly SlateGameItem[];
  readonly activeSlate: ActiveNflSlateBanner;
  readonly completedResultsByMatchup?: Readonly<Record<string, CompletedGameScoreSummary>>;
}

export const DEFAULT_PUBLIC_NFL_FEED_URL =
  "https://raw.githubusercontent.com/Beexly/gse-public-nfl-feed/main/data/2026/latest/master_dataset.json";

export const WEEK12_TRANSITION_UTC_MS = Date.parse("2026-11-24T05:00:00Z");

export const WEEK11_MNF_GAME: SlateGameItem = {
  day: "Mon",
  date: "2026-11-23",
  timeEt: "8:15 PM ET",
  matchup: "CIN @ WAS",
  away: "Cincinnati Bengals",
  home: "Washington Commanders",
  label: "Monday Night Football",
};

export const WEEK12_HOLIDAY_SCHEDULE: readonly SlateGameItem[] = [
  {
    day: "Wed",
    date: "2026-11-25",
    timeEt: "8:15 PM ET",
    matchup: "GB @ LAR",
    away: "Green Bay Packers",
    home: "Los Angeles Rams",
    label: "Holiday Opener",
  },
  {
    day: "Thu",
    date: "2026-11-26",
    timeEt: "12:30 PM ET",
    matchup: "CHI @ DET",
    away: "Chicago Bears",
    home: "Detroit Lions",
    label: "Thanksgiving Early",
  },
  {
    day: "Thu",
    date: "2026-11-26",
    timeEt: "4:30 PM ET",
    matchup: "PHI @ DAL",
    away: "Philadelphia Eagles",
    home: "Dallas Cowboys",
    label: "Thanksgiving Late",
  },
  {
    day: "Thu",
    date: "2026-11-26",
    timeEt: "8:20 PM ET",
    matchup: "KC @ BUF",
    away: "Kansas City Chiefs",
    home: "Buffalo Bills",
    label: "Thanksgiving Primetime",
  },
  {
    day: "Fri",
    date: "2026-11-27",
    timeEt: "3:00 PM ET",
    matchup: "DEN @ PIT",
    away: "Denver Broncos",
    home: "Pittsburgh Steelers",
    label: "Black Friday Matchup",
  },
] as const;

export interface Week12FinalResult {
  readonly scoreLine: string;
  readonly margin: string;
}

/**
 * Completed Week 12 holiday-slate finals, verified against the committed ESPN
 * scoreboard artifact `data/engine/espn_2026_week12_scoreboard.json`
 * (STATUS_FINAL + completed=true) on 2026-11-27. Values are the real game
 * scores, not projections; adding a game here requires a final score.
 */
export const WEEK12_FINAL_RESULTS: Readonly<Record<string, Week12FinalResult>> = {
  "GB @ LAR": { scoreLine: "GB 13 @ LAR 26", margin: "Los Angeles Rams +13" },
  "CHI @ DET": { scoreLine: "CHI 39 @ DET 35", margin: "Chicago Bears +4" },
  "PHI @ DAL": { scoreLine: "PHI 39 @ DAL 38", margin: "Philadelphia Eagles +1" },
  "KC @ BUF": { scoreLine: "KC 10 @ BUF 13", margin: "Buffalo Bills +3" },
  "DEN @ PIT": { scoreLine: "DEN 5 @ PIT 27", margin: "Pittsburgh Steelers +22" },
};

/**
 * Completed Week 13 finals recorded after game settlement.
 * Week 13 TNF KC @ LAR closed 2026-12-03: KC 17 @ LAR 10.
 * Sunday Week 13 (12 games) verified against ESPN 2026 Week 13 scoreboard
 * and post-Sunday Week 13 delta (DAL @ SEA MNF remains scheduled for 2026-12-08T01:15Z).
 */
export const WEEK13_FINAL_RESULTS: Readonly<Record<string, Week12FinalResult>> = {
  "KC @ LAR": { scoreLine: "KC 17 @ LAR 10", margin: "Kansas City Chiefs +7" },
  "KC @ LA": { scoreLine: "KC 17 @ LAR 10", margin: "Kansas City Chiefs +7" },
  "CIN @ CLE": { scoreLine: "CIN 10 @ CLE 27", margin: "Cleveland Browns +17" },
  "DET @ ATL": { scoreLine: "DET 20 @ ATL 12", margin: "Detroit Lions +8" },
  "LAC @ TB": { scoreLine: "LAC 12 @ TB 20", margin: "Tampa Bay Buccaneers +8" },
  "GB @ NO": { scoreLine: "GB 33 @ NO 20", margin: "Green Bay Packers +13" },
  "JAX @ CHI": { scoreLine: "JAX 9 @ CHI 27", margin: "Chicago Bears +18" },
  "WAS @ TEN": { scoreLine: "WAS 20 @ TEN 27", margin: "Tennessee Titans +7" },
  "SF @ NYG": { scoreLine: "SF 33 @ NYG 23", margin: "San Francisco 49ers +10" },
  "PHI @ ARI": { scoreLine: "PHI 38 @ ARI 39", margin: "Arizona Cardinals +1" },
  "MIA @ DEN": { scoreLine: "MIA 10 @ DEN 41", margin: "Denver Broncos +31" },
  "BUF @ NE": { scoreLine: "BUF 24 @ NE 26", margin: "New England Patriots +2" },
  "CAR @ MIN": { scoreLine: "CAR 17 @ MIN 30", margin: "Minnesota Vikings +13" },
  "HOU @ PIT": { scoreLine: "HOU 10 @ PIT 13", margin: "Pittsburgh Steelers +3" },
};

/**
 * Week 12 Sunday + Monday Night Football schedule, the games that follow the
 * holiday slate. Kickoffs are taken from the same ESPN artifact
 * (`data/engine/espn_2026_week12_scoreboard.json`), which reports them in UTC;
 * 18:00Z = 1:00 PM ET in late November.
 */
export const WEEK12_SUNDAY_SCHEDULE: readonly SlateGameItem[] = [
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "NYJ @ MIA", away: "New York Jets", home: "Miami Dolphins", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "NO @ CIN", away: "New Orleans Saints", home: "Cincinnati Bengals", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "NYG @ IND", away: "New York Giants", home: "Indianapolis Colts", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "TEN @ JAX", away: "Tennessee Titans", home: "Jacksonville Jaguars", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "BAL @ HOU", away: "Baltimore Ravens", home: "Houston Texans", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "1:00 PM ET", matchup: "ATL @ MIN", away: "Atlanta Falcons", home: "Minnesota Vikings", label: "Sunday Early", kickoffIso: "2026-11-29T18:00:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "4:05 PM ET", matchup: "NE @ LAC", away: "New England Patriots", home: "Los Angeles Chargers", label: "Sunday Late", kickoffIso: "2026-11-29T21:05:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "4:25 PM ET", matchup: "WAS @ ARI", away: "Washington Commanders", home: "Arizona Cardinals", label: "Sunday Late", kickoffIso: "2026-11-29T21:25:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "4:25 PM ET", matchup: "SEA @ SF", away: "Seattle Seahawks", home: "San Francisco 49ers", label: "Sunday Late", kickoffIso: "2026-11-29T21:25:00Z" },
  { day: "Sun", date: "2026-11-29", timeEt: "8:20 PM ET", matchup: "LV @ CLE", away: "Las Vegas Raiders", home: "Cleveland Browns", label: "Sunday Night", kickoffIso: "2026-11-30T01:20:00Z" },
  { day: "Mon", date: "2026-11-30", timeEt: "8:15 PM ET", matchup: "CAR @ TB", away: "Carolina Panthers", home: "Tampa Bay Buccaneers", label: "Monday Night Football", kickoffIso: "2026-12-01T01:15:00Z" },
] as const;

/**
 * Sunday-only slice of the Week 12 window. The schedule array also carries the
 * Monday night game, so counting it as "Sunday" is how the page header came to
 * say 11 Sunday games while the summary line six inches below said 10. One
 * array, one count, derived rather than retyped.
 */
export const WEEK12_SUNDAY_ONLY_GAMES: readonly SlateGameItem[] = WEEK12_SUNDAY_SCHEDULE.filter(
  (game) => game.day === "Sun",
);

type RawStandingsTuple = readonly [
  string,
  string,
  string,
  string,
  string,
  string,
  string,
  string,
  string,
];

const STATIC_AFC_ROWS: readonly RawStandingsTuple[] = [
  ["Buffalo Bills*", "AFC East", "9", "1", "0", ".900", "313", "208", "105"],
  ["New England Patriots", "AFC East", "5", "5", "0", ".500", "221", "242", "-21"],
  ["New York Jets", "AFC East", "3", "8", "0", ".273", "221", "278", "-57"],
  ["Miami Dolphins", "AFC East", "1", "9", "0", ".100", "157", "250", "-93"],
  ["Cincinnati Bengals*", "AFC North", "7", "2", "0", ".778", "278", "193", "85"],
  ["Cleveland Browns+", "AFC North", "6", "4", "0", ".600", "188", "220", "-32"],
  ["Pittsburgh Steelers+", "AFC North", "6", "4", "0", ".600", "214", "201", "13"],
  ["Baltimore Ravens", "AFC North", "4", "7", "0", ".364", "242", "294", "-52"],
  ["Jacksonville Jaguars*", "AFC South", "7", "3", "0", ".700", "287", "167", "120"],
  ["Houston Texans", "AFC South", "4", "6", "0", ".400", "259", "222", "37"],
  ["Indianapolis Colts", "AFC South", "3", "8", "0", ".273", "211", "297", "-86"],
  ["Tennessee Titans", "AFC South", "1", "9", "0", ".100", "197", "290", "-93"],
  ["Denver Broncos*", "AFC West", "8", "2", "0", ".800", "236", "210", "26"],
  ["Kansas City Chiefs*", "AFC West", "8", "2", "0", ".800", "271", "163", "108"],
  ["Las Vegas Raiders", "AFC West", "4", "7", "0", ".364", "275", "327", "-52"],
  ["Los Angeles Chargers", "AFC West", "1", "9", "0", ".100", "168", "266", "-98"],
] as const;

const STATIC_NFC_ROWS: readonly RawStandingsTuple[] = [
  ["New York Giants*", "NFC East", "6", "3", "1", ".650", "226", "214", "12"],
  ["Dallas Cowboys", "NFC East", "5", "6", "0", ".455", "337", "312", "25"],
  ["Washington Commanders", "NFC East", "3", "5", "1", ".389", "196", "223", "-27"],
  ["Philadelphia Eagles", "NFC East", "3", "7", "0", ".300", "167", "237", "-70"],
  ["Detroit Lions*", "NFC North", "8", "2", "0", ".800", "288", "220", "68"],
  ["Chicago Bears*", "NFC North", "8", "2", "0", ".800", "262", "197", "65"],
  ["Minnesota Vikings+", "NFC North", "7", "3", "0", ".700", "186", "161", "25"],
  ["Green Bay Packers+", "NFC North", "6", "4", "0", ".600", "226", "221", "5"],
  ["Carolina Panthers*", "NFC South", "5", "5", "0", ".500", "254", "269", "-15"],
  ["Tampa Bay Buccaneers", "NFC South", "3", "7", "0", ".300", "223", "209", "14"],
  ["Atlanta Falcons", "NFC South", "3", "7", "0", ".300", "201", "258", "-57"],
  ["New Orleans Saints", "NFC South", "3", "7", "0", ".300", "215", "257", "-42"],
  ["San Francisco 49ers*", "NFC West", "9", "1", "0", ".900", "316", "206", "110"],
  ["Seattle Seahawks", "NFC West", "6", "4", "0", ".600", "223", "175", "48"],
  ["Los Angeles Rams", "NFC West", "6", "4", "0", ".600", "248", "187", "61"],
  ["Arizona Cardinals", "NFC West", "3", "8", "0", ".273", "191", "323", "-132"],
] as const;

export const POST_WEEK13_SUNDAY_STANDINGS_AS_OF = "2026-12-07T05:20:00Z";

const POST_WEEK13_SUNDAY_AFC_ROWS: readonly RawStandingsTuple[] = [
  ["Buffalo Bills", "AFC East", "10", "2", "0", ".833", "350", "244", "106"],
  ["New England Patriots", "AFC East", "7", "5", "0", ".583", "282", "276", "6"],
  ["New York Jets", "AFC East", "4", "8", "0", ".333", "244", "290", "-46"],
  ["Miami Dolphins", "AFC East", "1", "11", "0", ".083", "179", "314", "-135"],
  ["Cincinnati Bengals", "AFC North", "8", "4", "0", ".667", "327", "251", "76"],
  ["Pittsburgh Steelers", "AFC North", "8", "4", "0", ".667", "254", "216", "38"],
  ["Cleveland Browns", "AFC North", "7", "5", "0", ".583", "228", "246", "-18"],
  ["Baltimore Ravens", "AFC North", "4", "8", "0", ".333", "265", "320", "-55"],
  ["Jacksonville Jaguars", "AFC South", "8", "4", "0", ".667", "333", "214", "119"],
  ["Houston Texans", "AFC South", "5", "7", "0", ".417", "295", "258", "37"],
  ["Indianapolis Colts", "AFC South", "3", "9", "0", ".250", "241", "331", "-90"],
  ["Tennessee Titans", "AFC South", "2", "10", "0", ".167", "244", "347", "-103"],
  ["Kansas City Chiefs", "AFC West", "9", "3", "0", ".750", "298", "186", "112"],
  ["Denver Broncos", "AFC West", "9", "3", "0", ".750", "282", "247", "35"],
  ["Las Vegas Raiders", "AFC West", "5", "7", "0", ".417", "291", "340", "-49"],
  ["Los Angeles Chargers", "AFC West", "1", "11", "0", ".083", "190", "321", "-131"],
] as const;

const POST_WEEK13_SUNDAY_NFC_ROWS: readonly RawStandingsTuple[] = [
  ["New York Giants", "NFC East", "7", "4", "1", ".625", "283", "277", "6"],
  ["Washington Commanders", "NFC East", "5", "6", "1", ".458", "265", "287", "-22"],
  ["Dallas Cowboys", "NFC East", "5", "7", "0", ".417", "375", "351", "24"],
  ["Philadelphia Eagles", "NFC East", "4", "8", "0", ".333", "244", "314", "-70"],
  ["Chicago Bears", "NFC North", "10", "2", "0", ".833", "328", "241", "87"],
  ["Detroit Lions", "NFC North", "9", "3", "0", ".750", "343", "271", "72"],
  ["Minnesota Vikings", "NFC North", "9", "3", "0", ".750", "244", "192", "52"],
  ["Green Bay Packers", "NFC North", "7", "5", "0", ".583", "272", "267", "5"],
  ["Carolina Panthers", "NFC South", "6", "6", "0", ".500", "309", "319", "-10"],
  ["Tampa Bay Buccaneers", "NFC South", "4", "8", "0", ".333", "263", "259", "4"],
  ["New Orleans Saints", "NFC South", "3", "9", "0", ".250", "244", "309", "-65"],
  ["Atlanta Falcons", "NFC South", "3", "9", "0", ".250", "227", "306", "-79"],
  ["San Francisco 49ers", "NFC West", "11", "1", "0", ".917", "369", "246", "123"],
  ["Los Angeles Rams", "NFC West", "7", "5", "0", ".583", "284", "217", "67"],
  ["Seattle Seahawks", "NFC West", "6", "5", "0", ".545", "240", "195", "45"],
  ["Arizona Cardinals", "NFC West", "4", "9", "0", ".308", "247", "388", "-141"],
] as const;

type RawWeek11Tuple = readonly [
  string,
  string,
  string,
  string,
  string,
  string,
  string,
  string,
  string,
  string,
];

const STATIC_WEEK11_ROWS: readonly RawWeek11Tuple[] = [
  ["11", "Thu", "2026-11-19", "8:15PM", "FINAL", "Indianapolis Colts", "3", "Houston Texans", "26", "Houston Texans +23"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Miami Dolphins", "9", "Buffalo Bills", "26", "Buffalo Bills +17"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Baltimore Ravens", "33", "Carolina Panthers", "35", "Carolina Panthers +2"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "New Orleans Saints", "13", "Chicago Bears", "21", "Chicago Bears +8"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Tennessee Titans", "30", "Dallas Cowboys", "51", "Dallas Cowboys +21"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Tampa Bay Buccaneers", "21", "Detroit Lions", "31", "Detroit Lions +10"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Arizona Cardinals", "7", "Kansas City Chiefs", "34", "Kansas City Chiefs +27"],
  ["11", "Sun", "2026-11-22", "1:00PM", "FINAL", "Pittsburgh Steelers", "16", "Philadelphia Eagles", "19", "Philadelphia Eagles +3"],
  ["11", "Sun", "2026-11-22", "4:05PM", "FINAL", "New York Jets", "27", "Los Angeles Chargers", "24", "New York Jets +3"],
  ["11", "Sun", "2026-11-22", "4:25PM", "FINAL", "Las Vegas Raiders", "24", "Denver Broncos", "38", "Denver Broncos +14"],
  ["11", "Sun", "2026-11-22", "4:25PM", "FINAL", "Jacksonville Jaguars", "18", "New York Giants", "23", "New York Giants +5"],
  ["11", "Sun", "2026-11-22", "8:20PM", "FINAL", "Minnesota Vikings", "10", "San Francisco 49ers", "35", "San Francisco 49ers +25"],
  ["11", "Mon", "2026-11-23", "8:15PM", "MNF_TONIGHT", "Cincinnati Bengals", "", "Washington Commanders", "", "CIN (7-2) @ WAS (3-5-1)"],
] as const;

function parseNum(value: unknown, fallback = 0): number {
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function parseNullableInt(value: unknown): number | null {
  if (value === null || value === undefined) return null;
  const trimmed = String(value).trim();
  if (!trimmed) return null;
  const parsed = Number.parseInt(trimmed, 10);
  return Number.isFinite(parsed) ? parsed : null;
}

function cleanTeamName(value: unknown): string {
  return String(value ?? "")
    .replace(/[\s*+]+$/, "")
    .trim();
}

function compareStandings(a: StandingsTeamRow, b: StandingsTeamRow): number {
  if (b.winPctNum !== a.winPctNum) return b.winPctNum - a.winPctNum;
  if (b.pd !== a.pd) return b.pd - a.pd;
  return a.team.localeCompare(b.team);
}

function formatWinPct(wins: number, losses: number, ties: number): string {
  const games = wins + losses + ties;
  const pct = games > 0 ? (wins + ties / 2) / games : 0;
  const fixed = pct.toFixed(3);
  return fixed.startsWith("0.") ? fixed.slice(1) : fixed;
}

/**
 * Maps legacy table rows. Only the factual columns are read:
 * Tm, Division, W, L, T, W-L%, PF, PA, PD (indexes 0-8).
 */
function mapStandingsRows(
  rows: readonly (readonly string[])[],
  conference: "AFC" | "NFC",
): StandingsTeamRow[] {
  return rows
    .filter((r) => r.length >= 9)
    .map((r) => {
      const winPct = String(r[5] ?? ".000");
      return {
        team: cleanTeamName(r[0]),
        division: String(r[1] ?? ""),
        conference,
        wins: parseNum(r[2]),
        losses: parseNum(r[3]),
        ties: parseNum(r[4]),
        winPct,
        winPctNum: parseNum(winPct),
        pf: parseNum(r[6]),
        pa: parseNum(r[7]),
        pd: parseNum(r[8]),
      };
    })
    .sort(compareStandings);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function pickString(record: Record<string, unknown>, keys: readonly string[]): string | null {
  for (const key of keys) {
    const v = record[key];
    if (typeof v === "string" && v.trim()) return v.trim();
  }
  return null;
}

function pickNumber(record: Record<string, unknown>, keys: readonly string[]): number | null {
  for (const key of keys) {
    const v = record[key];
    if (typeof v === "number" && Number.isFinite(v)) return v;
    if (typeof v === "string" && v.trim() !== "") {
      const n = Number(v);
      if (Number.isFinite(n)) return n;
    }
  }
  return null;
}

function pickNullableInt(record: Record<string, unknown>, keys: readonly string[]): number | null {
  const n = pickNumber(record, keys);
  return n === null ? null : Math.trunc(n);
}

function parseFactualStandingsRow(value: unknown): StandingsTeamRow | null {
  if (!isRecord(value)) return null;
  const teamRaw = pickString(value, ["team"]);
  const division = pickString(value, ["division"]);
  const wins = pickNumber(value, ["wins"]);
  const losses = pickNumber(value, ["losses"]);
  const ties = pickNumber(value, ["ties"]);
  const pf = pickNumber(value, ["pf"]);
  const pa = pickNumber(value, ["pa"]);
  const pd = pickNumber(value, ["pd"]);
  if (
    teamRaw === null ||
    division === null ||
    wins === null ||
    losses === null ||
    ties === null ||
    pf === null ||
    pa === null ||
    pd === null
  ) {
    return null;
  }
  const confRaw = (pickString(value, ["conference"]) ?? division).toUpperCase();
  const conference: "AFC" | "NFC" | null = confRaw.startsWith("AFC")
    ? "AFC"
    : confRaw.startsWith("NFC")
      ? "NFC"
      : null;
  if (conference === null) return null;
  const pctText = pickString(value, ["win_pct", "winPct"]);
  const pctNum = pickNumber(value, ["win_pct", "winPct"]);
  const winPctNum = pctNum ?? parseNum(pctText);
  const winPct =
    pctText !== null && pctText.startsWith(".")
      ? pctText
      : pctNum !== null && pctNum >= 0 && pctNum <= 1
        ? pctNum.toFixed(3).replace(/^0/, "")
        : formatWinPct(wins, losses, ties);
  return {
    team: cleanTeamName(teamRaw),
    division,
    conference,
    wins,
    losses,
    ties,
    winPct,
    winPctNum,
    pf,
    pa,
    pd,
  };
}

function parseFactualStandings(
  value: unknown,
): { afc: StandingsTeamRow[]; nfc: StandingsTeamRow[] } | null {
  if (!Array.isArray(value)) return null;
  const rows: StandingsTeamRow[] = [];
  for (const item of value) {
    const row = parseFactualStandingsRow(item);
    if (row === null) return null;
    rows.push(row);
  }
  const afc = rows.filter((r) => r.conference === "AFC").sort(compareStandings);
  const nfc = rows.filter((r) => r.conference === "NFC").sort(compareStandings);
  if (afc.length !== 16 || nfc.length !== 16) return null;
  return { afc, nfc };
}

function parseFactualWeek11(value: unknown): Week11GameRow[] | null {
  if (!Array.isArray(value) || value.length === 0) return null;
  const games: Week11GameRow[] = [];
  for (const item of value) {
    if (!isRecord(item)) return null;
    const visitor = pickString(item, ["visitor", "away"]);
    const home = pickString(item, ["home"]);
    const date = pickString(item, ["date"]);
    if (visitor === null || home === null || date === null) return null;
    games.push({
      week: pickNumber(item, ["week"]) ?? 11,
      day: pickString(item, ["day"]) ?? "",
      date,
      timeEt: pickString(item, ["time_et", "timeEt"]) ?? "",
      status: pickString(item, ["status"]) ?? "",
      visitor,
      visitorPts: pickNullableInt(item, ["visitor_pts", "away_pts"]),
      home,
      homePts: pickNullableInt(item, ["home_pts"]),
      resultMargin: pickString(item, ["result_margin", "resultMargin", "note"]) ?? "",
    });
  }
  return games;
}

function parseFactualWeek12(value: unknown): SlateGameItem[] | null {
  if (!Array.isArray(value) || value.length === 0) return null;
  const games: SlateGameItem[] = [];
  for (const item of value) {
    if (!isRecord(item)) return null;
    const away = pickString(item, ["away", "visitor"]);
    const home = pickString(item, ["home"]);
    const date = pickString(item, ["date"]);
    const matchup = pickString(item, ["matchup"]);
    if (away === null || home === null || date === null || matchup === null) return null;
    games.push({
      day: pickString(item, ["day"]) ?? "",
      date,
      timeEt: pickString(item, ["time_et", "timeEt"]) ?? "",
      matchup,
      away,
      home,
      label: pickString(item, ["label"]) ?? "",
    });
  }
  return games;
}

function mapWeek11Rows(rows: readonly (readonly string[])[]): Week11GameRow[] {
  return rows
    .filter((r) => r.length >= 10)
    .map((r) => ({
      week: parseNum(r[0], 11),
      day: String(r[1] ?? ""),
      date: String(r[2] ?? ""),
      timeEt: String(r[3] ?? ""),
      status: String(r[4] ?? ""),
      visitor: String(r[5] ?? ""),
      visitorPts: parseNullableInt(r[6]),
      home: String(r[7] ?? ""),
      homePts: parseNullableInt(r[8]),
      resultMargin: String(r[9] ?? ""),
    }));
}

function isMnfComplete(games: readonly Week11GameRow[]): boolean {
  const mnf = games.find(
    (g) =>
      g.day.toLowerCase() === "mon" ||
      (g.visitor.includes("Cincinnati") && g.home.includes("Washington")),
  );
  if (!mnf) return false;
  const upper = mnf.status.trim().toUpperCase();
  return upper === "FINAL" || upper === "STATUS_FINAL";
}

/**
 * Returns true during the Neon database zero-wake maintenance window:
 * 02:30 through 06:30 America/Chicago (inclusive of 02:30, exclusive of 06:30).
 */
export function inNeonSleepWindow(now: Date = new Date()): boolean {
  const parts = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Chicago",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(now);

  const hourStr = parts.find((p) => p.type === "hour")?.value ?? "0";
  const minuteStr = parts.find((p) => p.type === "minute")?.value ?? "0";
  const hour = Number.parseInt(hourStr, 10) % 24;
  const minute = Number.parseInt(minuteStr, 10);
  const totalMinutes = hour * 60 + minute;

  return totalMinutes >= 150 && totalMinutes < 390;
}

/**
 * Resolves the active NFL slate banner.
 * Shows Week 11 MNF (`Cincinnati Bengals @ Washington Commanders`, Nov 23 8:15 PM ET)
 * until MNF finishes or `now >= 2026-11-24T05:00:00Z`, then auto-advances to the
 * Week 12 Holiday & Thanksgiving Slate.
 */
export const BLACK_FRIDAY_BANNER_UTC_MS = Date.parse("2026-11-27T06:00:00Z");
export const BLACK_FRIDAY_KICKOFF_UTC_MS = Date.parse("2026-11-27T20:00:00Z");
/** Kickoff + 4h30m: past this the banner stops calling the game live (covers overtime). */
export const BLACK_FRIDAY_FINAL_UTC_MS = Date.parse("2026-11-28T00:30:00Z");
/** Transition to the Week 12 Sunday & MNF slate banner once Black Friday has settled. */
export const WEEK12_SUNDAY_BANNER_UTC_MS = Date.parse("2026-11-28T12:00:00Z");

const BLACK_FRIDAY_TEAMS = "Denver Broncos @ Pittsburgh Steelers";
const BLACK_FRIDAY_THANKSGIVING_FINALS =
  "Thanksgiving Finals: CHI 39 @ DET 35, PHI 39 @ DAL 38, BUF 13 vs KC 10, LAR 26 vs GB 13.";

/**
 * WEEK 12 SUNDAY LIVE-SCHEDULE LAW (named 2026-11-29).
 *
 * Read on the live /matchups page at 3:47 PM ET on Sunday Nov 29: the banner
 * said "Week 12 Sunday (10 games) kicks off Sun Nov 29 at 1:00 PM ET" while all
 * six 1:00 games were in the third quarter. The banner knew time (it already
 * distinguished "Today" / "Live" / "Final" for Black Friday) but not this
 * slate, so it repeated a future tense all afternoon. A public page may not
 * describe a kicked-off window as upcoming, the same law ./pregame-lane.ts
 * enforces on the board lanes.
 *
 * Windows are derived from the verified kickoff times in
 * `WEEK12_SUNDAY_SCHEDULE` (ESPN artifact, UTC): 18:00Z = 1:00 PM ET.
 */
export const WEEK12_EARLY_KICKOFF_UTC_MS = Date.parse("2026-11-29T18:00:00Z");
export const WEEK12_LATE_KICKOFF_UTC_MS = Date.parse("2026-11-29T21:05:00Z");
export const WEEK12_SNF_KICKOFF_UTC_MS = Date.parse("2026-11-30T01:20:00Z");
/** Kickoff + 4h: past this Sunday Night Football has closed and only MNF remains. */
export const WEEK12_SNF_FINAL_UTC_MS = Date.parse("2026-11-30T05:20:00Z");
export const WEEK12_MNF_KICKOFF_UTC_MS = Date.parse("2026-12-01T01:15:00Z");
export const WEEK12_WINDOW_CLOSE_UTC_MS = Date.parse("2026-12-01T04:30:00Z");

/**
 * WEEK 13 OPENER DATE LAW (named 2026-12-01).
 *
 * The CLOSED branch printed "Week 13 opens Thu Dec 4" - but the single-source
 * slate calendar's Week 13 `tnfKickoffIso` (`lib/packages/current-slate-meta.ts`)
 * is `2026-12-04T01:15:00Z`, i.e. 8:15 PM ET on Thursday Dec 3. Dec 4 is a
 * Friday. Every other sentence in this file renders the ET calendar day (MNF
 * `2026-12-01T01:15:00Z` -> "Mon Nov 30"), so "Thu Dec 4" was a UTC/ET slip, not
 * a schedule change. Keep this on the ET day; a test cross-checks it against the
 * calendar so the copy and the schedule cannot drift apart silently.
 */
export const WEEK13_TNF_OPENER_ET_LABEL = "Thu Dec 3";
export const WEEK13_TNF_MATCHUP = "KC @ LA";

/**
 * WEEK 12 MNF FINAL LAW (named 2026-12-01).
 *
 * Monday Night Football CAR @ TB closed Week 12 on 2026-11-30 (8:15 PM ET).
 * The game is final: Carolina 38 @ Tampa Bay 20 (ESPN NFL scoreboard, captured
 * 2026-12-01, consistent with the post-Week-12 records the public feed already
 * serves - Carolina 5-5, Tampa Bay 3-7). After the MNF window closes the WEEK_12
 * copy must name that result and must never call the game pending. Shared so
 * /matchups and /record cannot drift apart.
 */
export const WEEK12_MNF_FINAL_SCORELINE = "CAR 38 @ TB 20";

/**
 * WEEK 13 SLATE LAW (named 2026-12-01).
 *
 * Week 12 closed on Monday Night Football and the banner had nowhere to go: the
 * Week-12 CLOSED clause repeated for every later day, so a public page kept
 * describing a closed week while Week 13 was live. The fixtures below are the
 * 14 games ESPN's 2026 regular-season Week 13 scoreboard returned at capture
 * (2026-12-01, all status `pre`), committed verbatim as
 * `data/engine/espn_2026_week13_scoreboard.json`. Kickoffs stay in UTC and every
 * ET label is derived from them, so a wrong local time fails a test instead of
 * printing a wrong sentence. TNF/MNF boundaries come from the single-source
 * slate calendar (`NFL_2026_SCHEDULE_WINDOWS` week 13); the Sunday Night row is
 * ESPN's own 8:20 PM ET Sunday game.
 */
export const WEEK13_SCHEDULE: readonly SlateGameItem[] = [
  { day: "Thu", date: "2026-12-03", timeEt: "8:15 PM ET", matchup: "KC @ LAR", away: "Kansas City Chiefs", home: "Los Angeles Rams", label: "Thursday Night Football", kickoffIso: "2026-12-04T01:15:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "DET @ ATL", away: "Detroit Lions", home: "Atlanta Falcons", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "JAX @ CHI", away: "Jacksonville Jaguars", home: "Chicago Bears", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "CIN @ CLE", away: "Cincinnati Bengals", home: "Cleveland Browns", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "WAS @ TEN", away: "Washington Commanders", home: "Tennessee Titans", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "GB @ NO", away: "Green Bay Packers", home: "New Orleans Saints", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "SF @ NYG", away: "San Francisco 49ers", home: "New York Giants", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "1:00 PM ET", matchup: "LAC @ TB", away: "Los Angeles Chargers", home: "Tampa Bay Buccaneers", label: "Sunday Early", kickoffIso: "2026-12-06T18:00:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "4:05 PM ET", matchup: "MIA @ DEN", away: "Miami Dolphins", home: "Denver Broncos", label: "Sunday Late", kickoffIso: "2026-12-06T21:05:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "4:05 PM ET", matchup: "PHI @ ARI", away: "Philadelphia Eagles", home: "Arizona Cardinals", label: "Sunday Late", kickoffIso: "2026-12-06T21:05:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "4:25 PM ET", matchup: "CAR @ MIN", away: "Carolina Panthers", home: "Minnesota Vikings", label: "Sunday Late", kickoffIso: "2026-12-06T21:25:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "4:25 PM ET", matchup: "BUF @ NE", away: "Buffalo Bills", home: "New England Patriots", label: "Sunday Late", kickoffIso: "2026-12-06T21:25:00Z" },
  { day: "Sun", date: "2026-12-06", timeEt: "8:20 PM ET", matchup: "HOU @ PIT", away: "Houston Texans", home: "Pittsburgh Steelers", label: "Sunday Night", kickoffIso: "2026-12-07T01:20:00Z" },
  { day: "Mon", date: "2026-12-07", timeEt: "8:15 PM ET", matchup: "DAL @ SEA", away: "Dallas Cowboys", home: "Seattle Seahawks", label: "Monday Night Football", kickoffIso: "2026-12-08T01:15:00Z" },
] as const;

export const WEEK13_SUNDAY_ONLY_GAMES: readonly SlateGameItem[] = WEEK13_SCHEDULE.filter(
  (game) => game.day === "Sun",
);

const WEEK13_SNF_ROW = WEEK13_SCHEDULE.find((game) => game.label === "Sunday Night");
export const WEEK13_SNF_MATCHUP = WEEK13_SNF_ROW?.matchup ?? "HOU @ PIT";
export const WEEK13_MNF_MATCHUP = "DAL @ SEA";

const WEEK13_CALENDAR_WINDOW = NFL_2026_SCHEDULE_WINDOWS.find((window) => window.week === 13);
const FOUR_HOURS_MS = 4 * 60 * 60 * 1000;

export const WEEK13_TNF_KICKOFF_UTC_MS = Date.parse(
  WEEK13_CALENDAR_WINDOW?.tnfKickoffIso ?? "2026-12-04T01:15:00Z",
);
export const WEEK13_TNF_FINAL_UTC_MS = WEEK13_TNF_KICKOFF_UTC_MS + FOUR_HOURS_MS;
export const WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS = Date.parse(
  WEEK13_SCHEDULE.find((game) => game.matchup === "JAX @ CHI")?.kickoffIso ?? "2026-12-06T18:00:00Z",
);
export const WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS = Date.parse(
  WEEK13_SCHEDULE.find((game) => game.matchup === "MIA @ DEN")?.kickoffIso ?? "2026-12-06T21:05:00Z",
);
/** The 4:25 PM ET window opens separately from the 4:05 one; both are Sunday late. */
export const WEEK13_SUNDAY_LATE2_KICKOFF_UTC_MS = Date.parse(
  WEEK13_SCHEDULE.find((game) => game.matchup === "CAR @ MIN")?.kickoffIso ?? "2026-12-06T21:25:00Z",
);
export const WEEK13_SNF_KICKOFF_UTC_MS = Date.parse(
  WEEK13_SNF_ROW?.kickoffIso ?? "2026-12-07T01:20:00Z",
);
export const WEEK13_SNF_FINAL_UTC_MS = WEEK13_SNF_KICKOFF_UTC_MS + FOUR_HOURS_MS;
export const WEEK13_MNF_KICKOFF_UTC_MS = Date.parse(
  WEEK13_CALENDAR_WINDOW?.mnfKickoffIso ?? "2026-12-08T01:15:00Z",
);
export const WEEK13_WINDOW_CLOSE_UTC_MS = Date.parse(
  WEEK13_CALENDAR_WINDOW?.mnfCutoffIso ?? "2026-12-08T04:30:00Z",
);

/**
 * Handoff from the Week-12 close copy to the Week-13 banner. Monday Night
 * Football ends ~04:30Z; the Week-12 final sentence keeps the Tuesday-morning
 * window (as the Monday-morning law already did for SNF), and the page rolls
 * forward at 6:00 AM CT rather than stranding Week-12 copy for the rest of the
 * month.
 */
export const WEEK13_BANNER_UTC_MS = Date.parse("2026-12-01T12:00:00Z");

const ET_DAY_FORMATTER = new Intl.DateTimeFormat("en-US", {
  weekday: "short",
  month: "short",
  day: "numeric",
  timeZone: "America/New_York",
});
const ET_TIME_FORMATTER = new Intl.DateTimeFormat("en-US", {
  hour: "numeric",
  minute: "2-digit",
  timeZone: "America/New_York",
});

/** ET calendar day, e.g. `Thu Dec 3`. Never the UTC day (WEEK 13 OPENER DATE LAW). */
export function etDayLabel(date: Date): string {
  return ET_DAY_FORMATTER.format(date).replace(",", "");
}

/** ET clock with the plain `ET` suffix the storefront copy uses. */
export function etTimeLabel(date: Date): string {
  return `${ET_TIME_FORMATTER.format(date)} ET`;
}

const WEEK14_CALENDAR_WINDOW = NFL_2026_SCHEDULE_WINDOWS.find((window) => window.week === 14);
export const WEEK14_TNF_KICKOFF_UTC_MS = Date.parse(
  WEEK14_CALENDAR_WINDOW?.tnfKickoffIso ?? "2026-12-11T01:15:00Z",
);

export type Week12SundayWindow = "PRE_KICKOFF" | "EARLY" | "LATE" | "SNF" | "MNF" | "CLOSED";

export function resolveWeek12SundayWindow(now: Date): Week12SundayWindow {
  const ms = now.getTime();
  if (ms < WEEK12_EARLY_KICKOFF_UTC_MS) return "PRE_KICKOFF";
  if (ms < WEEK12_LATE_KICKOFF_UTC_MS) return "EARLY";
  if (ms < WEEK12_SNF_KICKOFF_UTC_MS) return "LATE";
  if (ms < WEEK12_MNF_KICKOFF_UTC_MS) return "SNF";
  if (ms < WEEK12_WINDOW_CLOSE_UTC_MS) return "MNF";
  return "CLOSED";
}

/** True once a schedule row's verified kickoff has passed. Unknown kickoff -> false. */
export function isSlateGameKickedOff(game: SlateGameItem, now: Date): boolean {
  if (game.kickoffIso === undefined) return false;
  const ms = Date.parse(game.kickoffIso);
  return Number.isFinite(ms) && now.getTime() >= ms;
}

function week12SundayStatusClause(window: Week12SundayWindow, now: Date): string {
  switch (window) {
    case "PRE_KICKOFF":
      return `Week 12 Sunday (${WEEK12_SUNDAY_ONLY_GAMES.length} games) kicks off Sun Nov 29 at 1:00 PM ET; MNF CAR @ TB follows Mon Nov 30 at 8:15 PM ET.`;
    case "EARLY":
      return "Week 12 Sunday is under way: the 1:00 PM ET window has kicked off; NE @ LAC at 4:05 PM ET and WAS @ ARI plus SEA @ SF at 4:25 PM ET follow, then LV @ CLE at 8:20 PM ET and MNF CAR @ TB Mon at 8:15 PM ET.";
    case "LATE":
      return "Week 12 Sunday late window is under way: NE @ LAC (4:05 PM ET) and WAS @ ARI plus SEA @ SF (4:25 PM ET); Sunday Night Football LV @ CLE at 8:20 PM ET, then MNF CAR @ TB Mon at 8:15 PM ET.";
    case "SNF":
      // MONDAY-MORNING LAW: the SNF window runs from its kickoff until the MNF
      // kickoff, so a single "SNF at 8:20 PM ET" sentence printed on Monday
      // afternoon described a finished game as upcoming. Split on SNF final.
      return now.getTime() >= WEEK12_SNF_FINAL_UTC_MS
        ? "Sunday Night Football LV @ CLE has closed; Monday Night Football CAR @ TB kicks off tonight at 8:15 PM ET and closes Week 12."
        : "Week 12 Sunday has kicked off through both afternoon windows; Sunday Night Football LV @ CLE is under way at 8:20 PM ET, then MNF CAR @ TB Mon at 8:15 PM ET.";
    case "MNF":
      return "Monday Night Football CAR @ TB kicked off at 8:15 PM ET; it closes Week 12.";
    case "CLOSED":
      // The game is final now (WEEK12_MNF_FINAL_SCORELINE); name the result
      // instead of restating the matchup with no score, the way the holiday
      // finals are rendered above.
      return `Week 12 closed with Monday Night Football: ${WEEK12_MNF_FINAL_SCORELINE}; Week 13 opens ${WEEK13_TNF_OPENER_ET_LABEL} with ${WEEK13_TNF_MATCHUP}.`;
  }
}

function week12SundayHeadline(window: Week12SundayWindow, blackFridayFinal: string, now: Date): string {
  switch (window) {
    case "PRE_KICKOFF":
      return `Black Friday Final: ${blackFridayFinal}`;
    case "EARLY":
      return "Week 12 Sunday: the 1:00 PM ET window is under way";
    case "LATE":
      return "Week 12 Sunday: the late window is under way";
    case "SNF":
      return now.getTime() >= WEEK12_SNF_FINAL_UTC_MS
        ? "Monday Night Football tonight: CAR @ TB"
        : "Week 12 Sunday: Sunday Night Football LV @ CLE";
    case "MNF":
      return "Monday Night Football: CAR @ TB";
    case "CLOSED":
      return `Week 12 complete: Week 13 opens ${WEEK13_TNF_OPENER_ET_LABEL}`;
  }
}

export type Week13SlateWindow =
  | "PRE_KICKOFF"
  | "TNF"
  | "TNF_CLOSED"
  | "SUNDAY_EARLY"
  | "SUNDAY_LATE"
  | "SNF"
  | "MNF"
  | "CLOSED";

/**
 * Week 13 tracks its own windows for the same reason Week 12 does: a public
 * banner may not describe a kicked-off window as upcoming. Boundaries are the
 * verified UTC kickoffs above; TNF gets its own closed window so Wednesday's
 * copy never says a played game is "under way".
 */
export function resolveWeek13SlateWindow(now: Date): Week13SlateWindow {
  const ms = now.getTime();
  if (ms < WEEK13_TNF_KICKOFF_UTC_MS) return "PRE_KICKOFF";
  if (ms < WEEK13_TNF_FINAL_UTC_MS) return "TNF";
  if (ms < WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS) return "TNF_CLOSED";
  if (ms < WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS) return "SUNDAY_EARLY";
  if (ms < WEEK13_SNF_KICKOFF_UTC_MS) return "SUNDAY_LATE";
  if (ms < WEEK13_MNF_KICKOFF_UTC_MS) return "SNF";
  if (ms < WEEK13_WINDOW_CLOSE_UTC_MS) return "MNF";
  return "CLOSED";
}

function week13StatusClause(window: Week13SlateWindow, now: Date): string {
  const sundayCount = WEEK13_SUNDAY_ONLY_GAMES.length;
  const sundayLabel = etDayLabel(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS));
  const tnfTime = etTimeLabel(new Date(WEEK13_TNF_KICKOFF_UTC_MS));
  const earlyTime = etTimeLabel(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS));
  const lateTime = etTimeLabel(new Date(WEEK13_SUNDAY_LATE_KICKOFF_UTC_MS));
  const late2Time = etTimeLabel(new Date(WEEK13_SUNDAY_LATE2_KICKOFF_UTC_MS));
  const snfTime = etTimeLabel(new Date(WEEK13_SNF_KICKOFF_UTC_MS));
  const mnfTime = etTimeLabel(new Date(WEEK13_MNF_KICKOFF_UTC_MS));
  const mnfDay = etDayLabel(new Date(WEEK13_MNF_KICKOFF_UTC_MS));
  const week14Opener = `${etDayLabel(new Date(WEEK14_TNF_KICKOFF_UTC_MS))} at ${etTimeLabel(new Date(WEEK14_TNF_KICKOFF_UTC_MS))}`;
  switch (window) {
    case "PRE_KICKOFF":
      return `Week 13 opens ${WEEK13_TNF_OPENER_ET_LABEL} with TNF ${WEEK13_TNF_MATCHUP} at ${tnfTime}; the ${sundayLabel} main slate (${sundayCount} games) follows, then SNF ${WEEK13_SNF_MATCHUP} and MNF ${WEEK13_MNF_MATCHUP}.`;
    case "TNF":
      return `Week 13 is under way: TNF ${WEEK13_TNF_MATCHUP} kicked off at ${tnfTime}; the ${sundayLabel} main slate (${sundayCount} games), SNF ${WEEK13_SNF_MATCHUP}, and MNF ${WEEK13_MNF_MATCHUP} follow.`;
    case "TNF_CLOSED":
      return `TNF ${WEEK13_TNF_MATCHUP} has closed; Week 13 continues ${sundayLabel} with ${sundayCount} games from the ${earlyTime} window on, then SNF ${WEEK13_SNF_MATCHUP} and MNF ${WEEK13_MNF_MATCHUP}.`;
    case "SUNDAY_EARLY":
      return `Week 13 Sunday is under way: the ${earlyTime} window has kicked off; the ${lateTime} and ${late2Time} windows follow, then SNF ${WEEK13_SNF_MATCHUP} at ${snfTime} and MNF ${WEEK13_MNF_MATCHUP} ${mnfDay} at ${mnfTime}.`;
    case "SUNDAY_LATE":
      return now.getTime() >= WEEK13_SUNDAY_LATE2_KICKOFF_UTC_MS
        ? `Week 13 Sunday late window is under way through the ${late2Time} kickoffs; SNF ${WEEK13_SNF_MATCHUP} at ${snfTime} follows, then MNF ${WEEK13_MNF_MATCHUP} ${mnfDay} at ${mnfTime}.`
        : `Week 13 Sunday late window is under way with the ${lateTime} kickoffs; the ${late2Time} window follows, then SNF ${WEEK13_SNF_MATCHUP} at ${snfTime} and MNF ${WEEK13_MNF_MATCHUP} ${mnfDay} at ${mnfTime}.`;
    case "SNF":
      return now.getTime() >= WEEK13_SNF_FINAL_UTC_MS
        ? `Sunday Night Football ${WEEK13_SNF_MATCHUP} has closed; Monday Night Football ${WEEK13_MNF_MATCHUP} kicks off tonight at ${mnfTime} and closes Week 13.`
        : `Week 13 Sunday has kicked off through both afternoon windows; Sunday Night Football ${WEEK13_SNF_MATCHUP} is under way at ${snfTime}, then MNF ${WEEK13_MNF_MATCHUP} ${mnfDay} at ${mnfTime}.`;
    case "MNF":
      return `Monday Night Football ${WEEK13_MNF_MATCHUP} kicked off at ${mnfTime}; it closes Week 13.`;
    case "CLOSED":
      return `Week 13 closed with Monday Night Football ${WEEK13_MNF_MATCHUP}; Week 14 opens ${week14Opener}.`;
  }
}

function week13Headline(window: Week13SlateWindow, now: Date): string {
  const sundayLabel = etDayLabel(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS));
  const earlyTime = etTimeLabel(new Date(WEEK13_SUNDAY_EARLY_KICKOFF_UTC_MS));
  switch (window) {
    case "PRE_KICKOFF":
      return `Week 13 opens ${WEEK13_TNF_OPENER_ET_LABEL}: TNF ${WEEK13_TNF_MATCHUP}`;
    case "TNF":
      return `Week 13: TNF ${WEEK13_TNF_MATCHUP} under way`;
    case "TNF_CLOSED":
      return `Week 13 continues ${sundayLabel}`;
    case "SUNDAY_EARLY":
      return `Week 13 Sunday: the ${earlyTime} window is under way`;
    case "SUNDAY_LATE":
      return "Week 13 Sunday: the late window is under way";
    case "SNF":
      return now.getTime() >= WEEK13_SNF_FINAL_UTC_MS
        ? `Monday Night Football tonight: ${WEEK13_MNF_MATCHUP}`
        : `Week 13 Sunday: Sunday Night Football ${WEEK13_SNF_MATCHUP}`;
    case "MNF":
      return `Monday Night Football: ${WEEK13_MNF_MATCHUP}`;
    case "CLOSED":
      return "Week 13 complete";
  }
}

/**
 * After the Week-13 window closes the calendar is the only verified source, and
 * later weeks still carry placeholder matchup labels there ("Week 14 TNF").
 * Render the calendar's own dates and never a placeholder nickname, with an
 * empty game grid rather than Week-13 fixtures wearing a Week-14 header.
 */
function resolveFutureSlateBanner(now: Date): ActiveNflSlateBanner {
  const active = resolveActiveNflSlate(now);
  const openerMs = Date.parse(active.tnfKickoffIso);
  const hasOpener = Number.isFinite(openerMs);
  const openerDay = hasOpener ? etDayLabel(new Date(openerMs)) : active.sundayMainDateLabel;
  const openerTime = hasOpener ? etTimeLabel(new Date(openerMs)) : "";
  const kickedOff = hasOpener && now.getTime() >= openerMs;
  return {
    phase: "FUTURE_SLATE",
    week: active.week,
    eyebrow: `Active NFL Slate | ${active.slateLabel}`,
    headline: kickedOff
      ? `${active.slateLabel}: opener kicked off ${openerDay}`
      : `${active.slateLabel}: opens ${openerDay} at ${openerTime}`,
    summary: kickedOff
      ? `${active.slateLabel} is under way after the ${openerDay} opener; the ${active.sundayMainDateLabel} main slate follows. Verified kickoff times post here as soon as ESPN confirms the slate.`
      : `${active.slateLabel} opens ${openerDay} at ${openerTime}; the ${active.sundayMainDateLabel} main slate follows. Verified kickoff times post here once ESPN confirms the slate.`,
    games: [],
  };
}

export function resolveActiveNflSlateBanner(
  now: Date = new Date(),
  mnfFinal = false,
): ActiveNflSlateBanner {
  if (now.getTime() >= WEEK13_BANNER_UTC_MS) {
    if (now.getTime() >= WEEK13_WINDOW_CLOSE_UTC_MS) {
      return resolveFutureSlateBanner(now);
    }
    const week13Window = resolveWeek13SlateWindow(now);
    const sundayPhase =
      week13Window === "SUNDAY_EARLY" ||
      week13Window === "SUNDAY_LATE" ||
      week13Window === "SNF" ||
      week13Window === "MNF";
    return {
      phase: "WEEK_13",
      week: 13,
      eyebrow: sundayPhase ? "Active NFL Slate | Week 13 Sunday & MNF" : "Active NFL Slate | Week 13",
      headline: week13Headline(week13Window, now),
      summary: `Week 12 closed with Monday Night Football: ${WEEK12_MNF_FINAL_SCORELINE}. ${week13StatusClause(week13Window, now)}`,
      games: WEEK13_SCHEDULE,
    };
  }
  if (now.getTime() >= WEEK12_SUNDAY_BANNER_UTC_MS) {
    const blackFridayFinal = WEEK12_FINAL_RESULTS["DEN @ PIT"]?.scoreLine ?? "DEN 5 @ PIT 27";
    // WEEK 12 SUNDAY LIVE-SCHEDULE LAW: this branch used to print one static
    // "kicks off Sun Nov 29 at 1:00 PM ET" sentence for the whole weekend. Live
    // 2026-11-29 20:47Z (3:47 PM ET) it was still saying that with every 1:00
    // game in the third quarter. Track the window instead.
    const sundayWindow = resolveWeek12SundayWindow(now);
    const snfClosed = now.getTime() >= WEEK12_SNF_FINAL_UTC_MS;
    return {
      phase: "WEEK_12_SUNDAY",
      week: 12,
      eyebrow:
        sundayWindow === "PRE_KICKOFF" || snfClosed || sundayWindow === "MNF"
          ? "Active NFL Slate | Week 12 Sunday & MNF"
          : "Active NFL Slate | Week 12 Sunday",
      headline: week12SundayHeadline(sundayWindow, blackFridayFinal, now),
      summary: `${BLACK_FRIDAY_THANKSGIVING_FINALS} Black Friday final: ${blackFridayFinal}. ${week12SundayStatusClause(sundayWindow, now)}`,
      games: WEEK12_SUNDAY_SCHEDULE,
    };
  }
  if (now.getTime() >= BLACK_FRIDAY_BANNER_UTC_MS) {
    // Never call a kicked-off game "Today" or a finished game "Live": the
    // banner is read on the public /matchups page for the rest of the weekend.
    const kickedOff = now.getTime() >= BLACK_FRIDAY_KICKOFF_UTC_MS;
    const finished = now.getTime() >= BLACK_FRIDAY_FINAL_UTC_MS;
    const blackFridayFinal = WEEK12_FINAL_RESULTS["DEN @ PIT"]?.scoreLine ?? `${BLACK_FRIDAY_TEAMS}`;
    const headline = finished
      ? `Black Friday Final: ${blackFridayFinal}`
      : kickedOff
        ? `Black Friday Live: ${BLACK_FRIDAY_TEAMS}`
        : `Black Friday Today: ${BLACK_FRIDAY_TEAMS} (3:00 PM ET)`;
    const summary = finished
      ? `${BLACK_FRIDAY_THANKSGIVING_FINALS} Black Friday final: ${blackFridayFinal}. Week 12 Sunday (${WEEK12_SUNDAY_ONLY_GAMES.length} games) kicks off Sun Nov 29 at 1:00 PM ET; MNF CAR @ TB follows Mon Nov 30 at 8:15 PM ET.`
      : kickedOff
        ? `${BLACK_FRIDAY_THANKSGIVING_FINALS} Denver (8-2) @ Pittsburgh (6-4) kicked off at 3:00 PM ET on Prime Video; Week 12 Sunday follows.`
        : `${BLACK_FRIDAY_THANKSGIVING_FINALS} Today 3:00 PM ET Prime Video: DEN (8-2) @ PIT (6-4), followed by Sunday Week 12.`;
    return {
      phase: "WEEK_12_THANKSGIVING",
      week: 12,
      eyebrow: "Active NFL Slate · Week 12 Black Friday & Sunday",
      headline,
      summary,
      games: WEEK12_HOLIDAY_SCHEDULE,
    };
  }
  if (mnfFinal || now.getTime() >= WEEK12_TRANSITION_UTC_MS) {
    return {
      phase: "WEEK_12_THANKSGIVING",
      week: 12,
      eyebrow: "Active NFL Slate · Week 12 Holiday & Thanksgiving",
      headline: "Week 12 Holiday & Thanksgiving Slate",
      summary:
        "Holiday slate opens Wed Nov 25 (GB @ LAR), continues Thanksgiving Thu Nov 26 (CHI @ DET, PHI @ DAL, KC @ BUF), and closes Fri Nov 27 (DEN @ PIT).",
      games: WEEK12_HOLIDAY_SCHEDULE,
    };
  }

  return {
    phase: "WEEK_11_MNF",
    week: 11,
    eyebrow: "Active NFL Slate · Week 11 Monday Night Football",
    headline: "Week 11 MNF: Cincinnati Bengals @ Washington Commanders",
    summary:
      "Mon Nov 23, 8:15 PM ET · Week 12 Holiday & Thanksgiving Slate opens Wed Nov 25 (GB @ LAR) followed by Thu Nov 26 (CHI @ DET, PHI @ DAL, KC @ BUF) and Fri Nov 27 (DEN @ PIT).",
    games: [WEEK11_MNF_GAME],
  };
}

interface RawMasterDataset {
  readonly schema_version?: unknown;
  readonly generated_at_utc?: unknown;
  readonly nfl_season?: unknown;
  readonly active_nfl_week?: unknown;
  readonly factual_nfl_postgame?: unknown;
  readonly tables?: {
    readonly pfr_2026_afc_standings_post_wk11_sun?: {
      readonly as_of?: unknown;
      readonly rows?: unknown;
    };
    readonly pfr_2026_nfc_standings_post_wk11_sun?: {
      readonly as_of?: unknown;
      readonly rows?: unknown;
    };
    readonly pfr_2026_week11_scores_and_mnf?: {
      readonly as_of?: unknown;
      readonly rows?: unknown;
    };
  };
}

function isStringRowMatrix(value: unknown): value is string[][] {
  return (
    Array.isArray(value) &&
    value.length > 0 &&
    value.every((row) => Array.isArray(row) && row.every((cell) => typeof cell === "string"))
  );
}

/**
 * Once the Week 12 transition has passed (or MNF is final) a lingering
 * "MNF_TONIGHT" status must never render as a live "tonight" badge.
 */
export function normaliseWeek11Games(
  games: readonly Week11GameRow[],
  now: Date,
  mnfFinal: boolean,
): Week11GameRow[] {
  const transitioned = mnfFinal || now.getTime() >= WEEK12_TRANSITION_UTC_MS;
  return games.map((g) =>
    transitioned && g.status.trim().toUpperCase() === "MNF_TONIGHT"
      ? { ...g, status: "COMPLETED_WINDOW" }
      : { ...g },
  );
}

function buildStaticFeed(
  now: Date,
  sourceMode: "sleep-window-fallback" | "static-fallback",
): PublicNflPostgameFeed {
  const rawGames = mapWeek11Rows(STATIC_WEEK11_ROWS);
  const mnfFinal = isMnfComplete(rawGames);
  const week11Games = normaliseWeek11Games(rawGames, now, mnfFinal);
  const activeSlate = resolveActiveNflSlateBanner(now, mnfFinal);
  const usePostW13Sun = now.getTime() >= WEEK13_SNF_FINAL_UTC_MS;
  return {
    schemaVersion: usePostW13Sun ? "2026.12.07-post-wk13-sunday-v1" : "2026.11.23-post-wk11-sunday-v2",
    generatedAtUtc: usePostW13Sun ? POST_WEEK13_SUNDAY_STANDINGS_AS_OF : "2026-11-23T16:30:00Z",
    asOf: usePostW13Sun ? POST_WEEK13_SUNDAY_STANDINGS_AS_OF : "2026-11-23T09:01:00-05:00",
    season: 2026,
    activeWeek: activeSlate.week,
    sourceMode,
    afcStandings: mapStandingsRows(
      usePostW13Sun ? POST_WEEK13_SUNDAY_AFC_ROWS : STATIC_AFC_ROWS,
      "AFC",
    ),
    nfcStandings: mapStandingsRows(
      usePostW13Sun ? POST_WEEK13_SUNDAY_NFC_ROWS : STATIC_NFC_ROWS,
      "NFC",
    ),
    week11Games,
    week12HolidayGames: WEEK12_HOLIDAY_SCHEDULE,
    week12SundayGames: WEEK12_SUNDAY_SCHEDULE,
    activeSlate,
  };
}

interface ResolvedRemoteTables {
  readonly afc: StandingsTeamRow[];
  readonly nfc: StandingsTeamRow[];
  readonly week11Games: Week11GameRow[];
  readonly week12Games: readonly SlateGameItem[];
  readonly asOf: string;
}

const DEFAULT_AS_OF = "2026-11-23T09:01:00-05:00";

/**
 * Resolves remote tables, preferring `factual_nfl_postgame` and falling back to
 * the legacy `pfr_2026_*` tables (factual columns only). Returns null when
 * neither shape validates so the caller can use the built-in snapshot.
 */
function resolveRemoteTables(parsed: RawMasterDataset): ResolvedRemoteTables | null {
  const factual = isRecord(parsed.factual_nfl_postgame) ? parsed.factual_nfl_postgame : null;
  if (factual !== null) {
    const standings = parseFactualStandings(factual["standings"]);
    const week11 = parseFactualWeek11(factual["week11_scores"]);
    if (standings !== null && week11 !== null) {
      return {
        afc: standings.afc,
        nfc: standings.nfc,
        week11Games: week11,
        week12Games: parseFactualWeek12(factual["week12_holiday_slate"] ?? factual["week12_slate"]) ?? WEEK12_HOLIDAY_SCHEDULE,
        asOf: pickString(factual, ["as_of", "asOf"]) ?? DEFAULT_AS_OF,
      };
    }
  }

  const afcTable = parsed.tables?.pfr_2026_afc_standings_post_wk11_sun;
  const nfcRows = parsed.tables?.pfr_2026_nfc_standings_post_wk11_sun?.rows;
  const wk11Rows = parsed.tables?.pfr_2026_week11_scores_and_mnf?.rows;
  const afcRows = afcTable?.rows;
  if (isStringRowMatrix(afcRows) && isStringRowMatrix(nfcRows) && isStringRowMatrix(wk11Rows)) {
    const afc = mapStandingsRows(afcRows, "AFC");
    const nfc = mapStandingsRows(nfcRows, "NFC");
    if (afc.length === 16 && nfc.length === 16) {
      return {
        afc,
        nfc,
        week11Games: mapWeek11Rows(wk11Rows),
        week12Games: WEEK12_HOLIDAY_SCHEDULE,
        asOf: typeof afcTable?.as_of === "string" ? afcTable.as_of : DEFAULT_AS_OF,
      };
    }
  }
  return null;
}

export const NFL_LIVE_SCHEDULE_STANDINGS_PACKET_ID = "nfl_live_schedule_standings_v1_latest";

interface NeonScheduleStandingsOverlay {
  readonly schemaVersion: string;
  readonly generatedAtUtc: string;
  readonly asOf: string;
  readonly season: number;
  readonly activeWeek: number;
  readonly eyebrow: string;
  readonly headline: string;
  readonly summary: string;
  readonly games: readonly SlateGameItem[];
  readonly afcStandings: readonly StandingsTeamRow[];
  readonly nfcStandings: readonly StandingsTeamRow[];
  readonly completedResultsByMatchup?: Readonly<Record<string, CompletedGameScoreSummary>>;
}

let lastWarmNeonOverlay: NeonScheduleStandingsOverlay | null = null;

export function resetPublicFeedNeonOverlayCacheForTests(): void {
  lastWarmNeonOverlay = null;
}

function parseNeonScheduleStandingsOverlay(
  raw: unknown,
): NeonScheduleStandingsOverlay | null {
  if (!isRecord(raw)) return null;
  const week = typeof raw.activeWeek === "number" ? raw.activeWeek : 0;
  const season = typeof raw.season === "number" ? raw.season : 2026;
  const gamesRaw = Array.isArray(raw.games) ? raw.games : [];
  const games: SlateGameItem[] = [];
  for (const item of gamesRaw) {
    if (!isRecord(item)) continue;
    const matchup = typeof item.matchup === "string" ? item.matchup : "";
    const away = typeof item.away === "string" ? item.away : "";
    const home = typeof item.home === "string" ? item.home : "";
    if (!matchup || !away || !home) continue;
    games.push({
      day: typeof item.day === "string" ? item.day : "Sun",
      date: typeof item.date === "string" ? item.date : "",
      timeEt: typeof item.timeEt === "string" ? item.timeEt : "",
      matchup,
      away,
      home,
      label: typeof item.label === "string" ? item.label : "NFL Slate",
      kickoffIso: typeof item.kickoffIso === "string" ? item.kickoffIso : undefined,
    });
  }
  if (week < 1 || games.length === 0) return null;

  const parseStandingsArr = (
    val: unknown,
    conf: "AFC" | "NFC",
  ): StandingsTeamRow[] => {
    if (!Array.isArray(val)) return [];
    const out: StandingsTeamRow[] = [];
    for (const r of val) {
      if (!isRecord(r) || typeof r.team !== "string") continue;
      out.push({
        team: r.team,
        division: typeof r.division === "string" ? r.division : `${conf}`,
        conference: conf,
        wins: Number(r.wins ?? 0),
        losses: Number(r.losses ?? 0),
        ties: Number(r.ties ?? 0),
        winPct: typeof r.winPct === "string" ? r.winPct : ".000",
        winPctNum: Number(r.winPctNum ?? 0),
        pf: Number(r.pf ?? 0),
        pa: Number(r.pa ?? 0),
        pd: Number(r.pd ?? 0),
      });
    }
    return out;
  };

  let completedResultsByMatchup:
    | Record<string, CompletedGameScoreSummary>
    | undefined;
  if (isRecord(raw.completedResults)) {
    completedResultsByMatchup = {};
    for (const [k, v] of Object.entries(raw.completedResults)) {
      if (
        isRecord(v) &&
        typeof v.scoreLine === "string" &&
        typeof v.margin === "string"
      ) {
        completedResultsByMatchup[k] = {
          scoreLine: v.scoreLine,
          margin: v.margin,
        };
      }
    }
  }

  return {
    schemaVersion:
      typeof raw.schema === "string"
        ? raw.schema
        : "gse.nfl_live_schedule_standings.v1",
    generatedAtUtc:
      typeof raw.generatedAtUtc === "string"
        ? raw.generatedAtUtc
        : new Date().toISOString(),
    asOf:
      typeof raw.asOf === "string"
        ? raw.asOf
        : new Date().toISOString(),
    season,
    activeWeek: week,
    eyebrow:
      typeof raw.eyebrow === "string"
        ? raw.eyebrow
        : `Active NFL Slate | Week ${week}`,
    headline:
      typeof raw.headline === "string"
        ? raw.headline
        : `Week ${week} NFL Slate`,
    summary:
      typeof raw.summary === "string"
        ? raw.summary
        : `Live ${season} NFL Week ${week} matchups and standings.`,
    games,
    afcStandings: parseStandingsArr(raw.afcStandings, "AFC"),
    nfcStandings: parseStandingsArr(raw.nfcStandings, "NFC"),
    completedResultsByMatchup,
  };
}

async function loadNeonLiveScheduleAndStandings(
  now: Date,
): Promise<NeonScheduleStandingsOverlay | null> {
  if (
    (shouldEnforceNeonSleepWindow() && isSharedNeonSleepWindow(now)) ||
    inNeonSleepWindow(now)
  ) {
    return lastWarmNeonOverlay;
  }
  if (isStubMode()) return null;

  try {
    const delegate = (
      db as unknown as {
        nbaSealedSlatePacket?: {
          findUnique?: (args: {
            where: { id: string };
            select: { payloadJson: true };
          }) => Promise<{ payloadJson: unknown } | null>;
        };
      }
    ).nbaSealedSlatePacket;

    if (typeof delegate?.findUnique !== "function") {
      return null;
    }
    const packet = await delegate.findUnique({
      where: { id: NFL_LIVE_SCHEDULE_STANDINGS_PACKET_ID },
      select: { payloadJson: true },
    });
    if (!packet) return null;
    const overlay = parseNeonScheduleStandingsOverlay(packet.payloadJson);
    if (overlay) {
      lastWarmNeonOverlay = overlay;
    }
    return overlay;
  } catch (err) {
    console.warn(
      "[public-feed] Neon live schedule/standings lookup failed:",
      err instanceof Error ? err.message : String(err),
    );
    return null;
  }
}

function applyNeonScheduleOverlay(
  baseFeed: PublicNflPostgameFeed,
  overlay: NeonScheduleStandingsOverlay | null,
): PublicNflPostgameFeed {
  if (!overlay || overlay.games.length === 0) {
    return baseFeed;
  }
  if (
    overlay.activeWeek < baseFeed.activeSlate.week &&
    baseFeed.activeSlate.phase !== "FUTURE_SLATE"
  ) {
    return baseFeed;
  }
  const hasFullStandings =
    overlay.afcStandings.length === 16 && overlay.nfcStandings.length === 16;
  const resolvedPhase: ActiveNflSlateBanner["phase"] =
    overlay.activeWeek === 13 ? "WEEK_13" : "FUTURE_SLATE";

  return {
    ...baseFeed,
    schemaVersion: overlay.schemaVersion,
    generatedAtUtc: overlay.generatedAtUtc,
    asOf: overlay.asOf,
    season: overlay.season,
    activeWeek: overlay.activeWeek,
    sourceMode:
      baseFeed.sourceMode === "sleep-window-fallback"
        ? "sleep-window-fallback"
        : "neon-live",
    afcStandings: hasFullStandings
      ? overlay.afcStandings
      : baseFeed.afcStandings,
    nfcStandings: hasFullStandings
      ? overlay.nfcStandings
      : baseFeed.nfcStandings,
    activeSlate: {
      phase: resolvedPhase,
      week: overlay.activeWeek,
      eyebrow: overlay.eyebrow,
      headline: overlay.headline,
      summary: overlay.summary,
      games: overlay.games,
    },
    completedResultsByMatchup: overlay.completedResultsByMatchup,
  };
}

/**
 * Loads the public post-game NFL standings, Week 11 finals, and active slate.
 * Uses ISR revalidation tags (`nfl-stats`, `nfl-standings`, `nfl-active-slate`),
 * overlays live Neon weekly schedule/standings outside the 02:30-06:30 CT zero-wake
 * window, and falls back cleanly to static snapshots on error.
 */
export async function loadPublicNflPostgameFeed(options?: {
  readonly now?: Date;
}): Promise<PublicNflPostgameFeed> {
  const now = options?.now ?? new Date();

  if (inNeonSleepWindow(now)) {
    return applyNeonScheduleOverlay(
      buildStaticFeed(now, "sleep-window-fallback"),
      lastWarmNeonOverlay,
    );
  }

  const neonOverlay = await loadNeonLiveScheduleAndStandings(now);
  const feedUrl = process.env["GSE_PUBLIC_NFL_FEED_URL"]?.trim() || DEFAULT_PUBLIC_NFL_FEED_URL;

  try {
    const response = await fetch(feedUrl, {
      next: {
        revalidate: 300,
        tags: ["nfl-stats", "nfl-standings", "nfl-active-slate"],
      },
      signal: AbortSignal.timeout(5000),
    });

    if (!response.ok) {
      return applyNeonScheduleOverlay(
        buildStaticFeed(now, "static-fallback"),
        neonOverlay,
      );
    }

    const parsedJson: unknown = await response.json();
    if (!isRecord(parsedJson)) {
      return applyNeonScheduleOverlay(
        buildStaticFeed(now, "static-fallback"),
        neonOverlay,
      );
    }
    const parsed: RawMasterDataset = parsedJson;
    const resolved = resolveRemoteTables(parsed);
    if (resolved === null) {
      return applyNeonScheduleOverlay(
        buildStaticFeed(now, "static-fallback"),
        neonOverlay,
      );
    }

    const mnfFinal = isMnfComplete(resolved.week11Games);
    const week11Games = normaliseWeek11Games(resolved.week11Games, now, mnfFinal);
    const baseSlate = resolveActiveNflSlateBanner(now, mnfFinal);
    const activeSlate: ActiveNflSlateBanner =
      baseSlate.phase === "WEEK_12_THANKSGIVING"
        ? { ...baseSlate, games: resolved.week12Games }
        : baseSlate;

    const postW13Ms = Date.parse(POST_WEEK13_SUNDAY_STANDINGS_AS_OF);
    const remoteAsOfMs = Date.parse(resolved.asOf);
    const upgradeStandings =
      now.getTime() >= WEEK13_SNF_FINAL_UTC_MS &&
      (!Number.isFinite(remoteAsOfMs) || remoteAsOfMs < postW13Ms);
    const generatedAtFallback =
      typeof parsed.generated_at_utc === "string"
        ? parsed.generated_at_utc
        : "2026-11-23T16:30:00Z";

    return applyNeonScheduleOverlay(
      {
        schemaVersion:
          typeof parsed.schema_version === "string"
            ? parsed.schema_version
            : "2026.11.23-post-wk11-sunday-v2",
        generatedAtUtc: upgradeStandings ? POST_WEEK13_SUNDAY_STANDINGS_AS_OF : generatedAtFallback,
        asOf: upgradeStandings ? POST_WEEK13_SUNDAY_STANDINGS_AS_OF : resolved.asOf,
        season: typeof parsed.nfl_season === "number" ? parsed.nfl_season : 2026,
        activeWeek: activeSlate.week,
        sourceMode: "remote-feed",
        afcStandings: upgradeStandings
          ? mapStandingsRows(POST_WEEK13_SUNDAY_AFC_ROWS, "AFC")
          : resolved.afc,
        nfcStandings: upgradeStandings
          ? mapStandingsRows(POST_WEEK13_SUNDAY_NFC_ROWS, "NFC")
          : resolved.nfc,
        week11Games,
        week12HolidayGames: resolved.week12Games,
        week12SundayGames: WEEK12_SUNDAY_SCHEDULE,
        activeSlate,
      },
      neonOverlay,
    );
  } catch (err) {
    console.warn(
      "[public-feed] Remote NFL feed fetch failed, using Neon/static fallback:",
      err instanceof Error ? err.message : String(err),
    );
    return applyNeonScheduleOverlay(
      buildStaticFeed(now, "static-fallback"),
      neonOverlay,
    );
  }
}
