import fs from "node:fs";
import path from "node:path";
import type { AlertWebhookPayload, DaemonTickSnapshot } from "./daemon";
import {
  assertVenueCleared,
  buildFixtureKey,
  classifyVenue,
  type RawVenueQuote,
} from "./fixture-key";
import type { BreakingInjuryAlert, ScheduledFixture } from "./injury-trigger";
import { americanToImpliedProb } from "./pricing-math";

export const NEON_SLEEP_START_CHICAGO_MINUTES = 2 * 60 + 30; // 02:30 America/Chicago
export const NEON_SLEEP_END_CHICAGO_MINUTES = 6 * 60 + 30; // 06:30 America/Chicago
export const PINNACLE_GUEST_BASE_URL = "https://guest.api.arcadia.pinnacle.com/0.1";
const DEFAULT_PINNACLE_GUEST_KEY = "CmX2KcMrXuFmNg6YFbmTxE0y9CIrOi0R";

const PINNACLE_SPORT_IDS: Record<string, number> = {
  NFL: 15,
  NCAAF: 15,
  NBA: 4,
  NCAAB: 4,
  NHL: 19,
  MLB: 3,
};

export interface FeedAdapterOptions {
  repoRoot?: string;
  nowUtc?: string | Date;
  maxCrossbookRows?: number;
  maxKalshiRows?: number;
  maxInjuryAlerts?: number;
}

export interface PinnacleCsvSummary {
  pinPeriodsRows: number;
  pinPropsRows: number;
  sportsCovered: string[];
  medianPropLimitUsd: number;
}

export interface IngestDispatchResult {
  dispatched: boolean;
  attempted: boolean;
  skippedSleepWindow: boolean;
  payloadCount: number;
  targetUrl?: string;
  statusCode?: number;
  reason?: string;
}

function resolveRepoRoot(explicitRoot?: string): string {
  if (explicitRoot) return path.resolve(explicitRoot);
  return path.resolve(__dirname, "../../..");
}

const CHICAGO_HHMM_FORMATTER = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/Chicago",
  hourCycle: "h23",
  hour: "2-digit",
  minute: "2-digit",
});

/**
 * Enforces AGENTS.md Section 2.6 Neon Sleep Window (`02:30-06:30 America/Chicago`)
 * across both CST (`UTC-6`, `08:30-12:30 UTC`) and CDT (`UTC-5`, `07:30-11:30 UTC`).
 */
export function isNeonSleepWindowChicago(nowUtc: string | Date): boolean {
  const d = nowUtc instanceof Date ? nowUtc : new Date(nowUtc);
  if (Number.isNaN(d.getTime())) {
    throw new Error(`Invalid nowUtc timestamp: ${String(nowUtc)}`);
  }
  const parts = CHICAGO_HHMM_FORMATTER.formatToParts(d);
  const hourStr = parts.find((p) => p.type === "hour")?.value ?? "0";
  const minStr = parts.find((p) => p.type === "minute")?.value ?? "0";
  const chicagoMinutes = (Number(hourStr) % 24) * 60 + Number(minStr);
  return (
    chicagoMinutes >= NEON_SLEEP_START_CHICAGO_MINUTES &&
    chicagoMinutes < NEON_SLEEP_END_CHICAGO_MINUTES
  );
}

/**
 * Backwards-compatible alias delegating to DST-aware `isNeonSleepWindowChicago`.
 */
export function isNeonSleepWindowUtc(nowUtc: string | Date): boolean {
  return isNeonSleepWindowChicago(nowUtc);
}

function parseSimpleCsv(csvText: string): Array<Record<string, string>> {
  const lines = csvText
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l.length > 0);
  if (lines.length < 2) return [];
  const headers = splitCsvRow(lines[0]!);
  const rows: Array<Record<string, string>> = [];
  for (let i = 1; i < lines.length; i++) {
    const vals = splitCsvRow(lines[i]!);
    const obj: Record<string, string> = {};
    for (let c = 0; c < headers.length; c++) {
      obj[headers[c]!] = vals[c] ?? "";
    }
    rows.push(obj);
  }
  return rows;
}

function splitCsvRow(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]!;
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

function parseYyyyMmDdToIsoUtc(rawDate: string): string {
  const s = rawDate.trim();
  if (/^\d{8}$/.test(s)) {
    return `${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)}T18:00:00Z`;
  }
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
    return `${s}T18:00:00Z`;
  }
  return s || "2026-11-28T18:00:00Z";
}

function splitAwayAtHome(eventText: string): { away: string; home: string } | null {
  const match = eventText.split(/\s+at\s+|\s+@\s+/i);
  if (match.length !== 2) return null;
  const away = match[0]?.trim() ?? "";
  const home = match[1]?.trim() ?? "";
  if (!away || !home) return null;
  return { away, home };
}

function parseKalshiTickerDateAndTeams(
  ticker: string,
): { dateIso: string; awayCode: string; homeCode: string } | null {
  const m = ticker.match(/-(\d{2})([A-Z]{3})(\d{2})([A-Z]{2,3}?)([A-Z]{2,3})(?:-|$)/);
  if (!m) return null;
  const yy = Number(m[1]);
  const monStr = m[2]!;
  const dd = m[3]!.padStart(2, "0");
  const months: Record<string, string> = {
    JAN: "01",
    FEB: "02",
    MAR: "03",
    APR: "04",
    MAY: "05",
    JUN: "06",
    JUL: "07",
    AUG: "08",
    SEP: "09",
    OCT: "10",
    NOV: "11",
    DEC: "12",
  };
  const mm = months[monStr] ?? "11";
  return {
    dateIso: `20${String(yy).padStart(2, "0")}-${mm}-${dd}T18:00:00Z`,
    awayCode: m[4]!,
    homeCode: m[5]!,
  };
}

/**
 * Summarizes Pinnacle period (`pin_periods.csv`) and player prop (`pin_props.csv`) sharp feeds on disk.
 */
export function loadPinnacleCsvSummaries(repoRoot?: string): PinnacleCsvSummary {
  const root = resolveRepoRoot(repoRoot);
  const periodsPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/pin_periods.csv",
  );
  const propsPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/pin_props.csv",
  );

  const sports = new Set<string>();
  let pinPeriodsRows = 0;
  let pinPropsRows = 0;
  const limits: number[] = [];

  if (fs.existsSync(periodsPath)) {
    const rows = parseSimpleCsv(fs.readFileSync(periodsPath, "utf8"));
    pinPeriodsRows = rows.length;
    for (const r of rows) {
      if (r.sport) sports.add(r.sport.toUpperCase());
    }
  }

  if (fs.existsSync(propsPath)) {
    const rows = parseSimpleCsv(fs.readFileSync(propsPath, "utf8"));
    pinPropsRows = rows.length;
    for (const r of rows) {
      if (r.sport) sports.add(r.sport.toUpperCase());
      const lim = Number(r.limit);
      if (Number.isFinite(lim) && lim > 0) limits.push(lim);
    }
  }

  limits.sort((a, b) => a - b);
  const medianPropLimitUsd =
    limits.length > 0 ? limits[Math.floor(limits.length / 2)]! : 250;

  return {
    pinPeriodsRows,
    pinPropsRows,
    sportsCovered: Array.from(sports).sort(),
    medianPropLimitUsd,
  };
}

/**
 * Validates a venue string against `classifyVenue` and `assertVenueCleared`,
 * explicitly blocking Polymarket (`COMPLIANCE_HOLD_POLYMARKET`).
 */
export function verifyVenueClearedOrThrow(venue: string): string {
  const cls = classifyVenue(venue);
  assertVenueCleared(cls);
  return cls.venueNormalized;
}

/**
 * Live Pinnacle Arcadia Guest API client (`/0.1/sports/{id}/matchups` + `/matchups/{mid}/markets/related/straight`).
 * Returns verified sharp `RawVenueQuote`s for full-game (`period === 0`) and 1st-half (`period === 1`) straight markets.
 */
export async function fetchLivePinnacleGuestQuotes(options: {
  league?: "NFL" | "NBA" | "NHL" | "MLB" | "NCAAF" | "NCAAB";
  limitMatchups?: number;
  apiKey?: string;
  fetchImpl?: typeof fetch;
  nowUtc?: string | Date;
} = {}): Promise<RawVenueQuote[]> {
  const league = options.league ?? "NFL";
  const sportId = PINNACLE_SPORT_IDS[league] ?? 15;
  const limitMatchups = options.limitMatchups ?? 8;
  const fetchFn = options.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== "function") return [];

  const apiKey = (
    options.apiKey ??
    process.env.PINNACLE_GUEST_API_KEY ??
    DEFAULT_PINNACLE_GUEST_KEY
  ).trim();
  const headers: Record<string, string> = {
    "X-API-Key": apiKey,
    Accept: "application/json",
    "User-Agent": "Mozilla/5.0 (compatible; GSELivePricingDesk/1.0)",
  };
  const nowIso =
    options.nowUtc instanceof Date
      ? options.nowUtc.toISOString()
      : new Date(options.nowUtc ?? new Date()).toISOString();

  const matchupsRes = await fetchFn(
    `${PINNACLE_GUEST_BASE_URL}/sports/${sportId}/matchups`,
    { headers },
  );
  if (!matchupsRes.ok) return [];
  const rawMatchups = (await matchupsRes.json()) as Array<{
    id?: number;
    type?: string;
    hasMarkets?: boolean;
    startTime?: string;
    league?: { name?: string };
    participants?: Array<{ name?: string; alignment?: string }>;
  }>;

  const leagueFilter =
    league === "NFL"
      ? "nfl"
      : league === "NBA"
        ? "nba"
        : league === "NHL"
          ? "nhl"
          : league === "MLB"
            ? "mlb"
            : "ncaa";

  const selectedMatchups = rawMatchups
    .filter((m) => {
      if (m.type !== "matchup" || !m.hasMarkets || !m.id) return false;
      const lname = (m.league?.name ?? "").toLowerCase();
      if (lname && !lname.includes(leagueFilter)) return false;
      return (m.participants?.length ?? 0) >= 2;
    })
    .slice(0, limitMatchups);

  const out: RawVenueQuote[] = [];
  for (const m of selectedMatchups) {
    const parts = m.participants ?? [];
    const away =
      parts.find((p) => p.alignment === "away")?.name ?? parts[1]?.name ?? "";
    const home =
      parts.find((p) => p.alignment === "home")?.name ?? parts[0]?.name ?? "";
    const startTimeUtc = m.startTime ?? nowIso;
    if (!away || !home) continue;

    try {
      buildFixtureKey({ league, startTimeUtc, awayTeam: away, homeTeam: home });
    } catch {
      continue;
    }

    const mktRes = await fetchFn(
      `${PINNACLE_GUEST_BASE_URL}/matchups/${m.id}/markets/related/straight`,
      { headers },
    );
    if (!mktRes.ok) continue;
    const rawMarkets = (await mktRes.json()) as Array<{
      type?: string;
      period?: number;
      isAlternate?: boolean;
      limits?: Array<{ amount?: number }>;
      prices?: Array<{
        designation?: string;
        points?: number | null;
        price?: number | null;
      }>;
    }>;

    for (const mk of rawMarkets) {
      if (mk.isAlternate || (mk.period !== 0 && mk.period !== 1)) continue;
      if (mk.type !== "moneyline" && mk.type !== "spread" && mk.type !== "total") {
        continue;
      }
      const marketType = mk.period === 1 ? `1h_${mk.type}` : mk.type;
      const limitUsd = Number(mk.limits?.[0]?.amount) || 1_000;
      for (const p of mk.prices ?? []) {
        const am = Number(p.price);
        const desig = String(p.designation ?? "").trim().toLowerCase();
        if (!Number.isFinite(am) || Math.abs(am) < 100 || !desig) continue;
        const pts =
          p.points === null || p.points === undefined ? null : Number(p.points);
        const canonicalLine =
          pts === null || !Number.isFinite(pts)
            ? null
            : mk.type === "spread" && desig === "away"
              ? -pts
              : pts;
        out.push({
          venue: "pinnacle",
          league,
          startTimeUtc,
          awayTeam: away,
          homeTeam: home,
          marketType,
          selection: desig,
          line: canonicalLine,
          americanOdds: am,
          limitUsd,
          timestampUtc: nowIso,
          rawId: `pin_guest_${m.id}_${marketType}_${desig}`,
        });
      }
    }
  }
  return out;
}

/**
 * Loads ESPN NFL injury reports (`data/engine/espn_nfl_injuries_2026-11-25.json` or explicit JSON path)
 * preserving the true upstream report timestamp (`doc.timestamp` / `item.date`) so historical files never
 * falsely lock the daemon into permanent 24/7 hot polling.
 */
export function loadEspnInjuryAlerts(options: {
  repoRoot?: string;
  espnJsonPath?: string;
  maxAlerts?: number;
} = {}): BreakingInjuryAlert[] {
  const root = resolveRepoRoot(options.repoRoot);
  const espnPath =
    options.espnJsonPath ??
    path.join(root, "data/engine/espn_nfl_injuries_2026-11-25.json");
  if (!fs.existsSync(espnPath)) return [];

  const maxAlerts = options.maxAlerts ?? 20;
  const rawDoc = JSON.parse(fs.readFileSync(espnPath, "utf8")) as {
    timestamp?: string;
    injuries?: Array<{
      displayName?: string;
      injuries?: Array<{
        id?: string;
        status?: string;
        date?: string;
        athlete?: {
          displayName?: string;
          position?: { abbreviation?: string };
        };
      }>;
    }>;
  };

  const docTimestamp =
    rawDoc.timestamp && !Number.isNaN(new Date(rawDoc.timestamp).getTime())
      ? new Date(rawDoc.timestamp).toISOString()
      : fs.statSync(espnPath).mtime.toISOString();

  const keyPositions = new Set(["QB", "RB", "WR", "TE", "OT", "LT", "RT", "DE", "EDGE", "CB"]);
  const alerts: BreakingInjuryAlert[] = [];

  for (const teamBlock of rawDoc.injuries ?? []) {
    for (const item of teamBlock.injuries ?? []) {
      if (alerts.length >= maxAlerts) return alerts;
      const status = String(item.status ?? "").trim();
      if (!/^(Out|Doubtful|Questionable)$/i.test(status)) continue;
      const pos = String(item.athlete?.position?.abbreviation ?? "")
        .trim()
        .toUpperCase();
      if (pos && !keyPositions.has(pos)) continue;
      const playerName = String(item.athlete?.displayName ?? "").trim();
      if (!playerName) continue;
      const reportedIso =
        item.date && !Number.isNaN(new Date(item.date).getTime())
          ? new Date(item.date).toISOString()
          : docTimestamp;
      alerts.push({
        id: `espn-nfl-${item.id ?? playerName.replace(/\s+/g, "_")}`,
        league: "NFL",
        player: playerName,
        status,
        severity: status.toUpperCase(),
        reportedAtUtc: reportedIso,
      });
    }
  }
  return alerts;
}

/**
 * Loads real on-disk Pinnacle sharp pairs (`crossbook_edges.csv`, `pin_periods.csv`, and `pin_props.csv`),
 * cleared US sportsbook quotes (`crossbook_edges.csv` + `live_dk_odds_and_props_2026_11_27.json` ML/spread/total/1H/props),
 * Kalshi CFTC-regulated binary contracts (`period_train.jsonl` + `holdout.jsonl`), and NFL/ESPN injury alerts
 * with true file/feed timestamps.
 */
export function loadOnDiskPricingDeskSnapshot(
  options: FeedAdapterOptions = {},
): DaemonTickSnapshot {
  const root = resolveRepoRoot(options.repoRoot);
  const nowDate =
    options.nowUtc instanceof Date
      ? options.nowUtc
      : new Date(options.nowUtc ?? new Date());
  const nowIso = nowDate.toISOString();
  const maxCrossbook = options.maxCrossbookRows ?? 1_000;
  const maxKalshi = options.maxKalshiRows ?? 80;
  const maxInjuries = options.maxInjuryAlerts ?? 25;

  const fixturesByKey = new Map<string, ScheduledFixture>();
  const quotes: RawVenueQuote[] = [];
  const emittedPinSides = new Set<string>();

  // Index DK NFL events first so Pinnacle period/prop CSV rows and Kalshi tickers share exact canonical fixture dates
  interface DkEventMeta {
    awayAbbr: string;
    homeAbbr: string;
    dateUtc: string;
    fixtureKey: string;
    awayImp: number | null;
    rawEvent: Record<string, unknown>;
  }
  const dkEvents: DkEventMeta[] = [];
  const dkByMatchupTeams = new Map<string, DkEventMeta>();
  const playerToDkEvent = new Map<string, DkEventMeta>();

  const dkJsonPath = path.join(
    root,
    "data/engine/live_dk_odds_and_props_2026_11_27.json",
  );
  if (fs.existsSync(dkJsonPath)) {
    const dkDoc = JSON.parse(fs.readFileSync(dkJsonPath, "utf8")) as {
      events?: Array<Record<string, unknown>>;
    };
    for (const ev of dkDoc.events ?? []) {
      const awayAbbr = String(ev.away_abbr ?? "").trim();
      const homeAbbr = String(ev.home_abbr ?? "").trim();
      const dateUtc = String(ev.date_utc ?? "").trim();
      if (!awayAbbr || !homeAbbr || !dateUtc) continue;
      try {
        const fKey = buildFixtureKey({
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
        });
        const parsedParts = fKey.split("|");
        const awayIso = parsedParts[2]!;
        const homeIso = parsedParts[3]!;
        const awayMl = Number(ev.away_ml);
        const meta: DkEventMeta = {
          awayAbbr: awayIso,
          homeAbbr: homeIso,
          dateUtc,
          fixtureKey: fKey,
          awayImp:
            Number.isFinite(awayMl) && Math.abs(awayMl) >= 100
              ? americanToImpliedProb(awayMl)
              : null,
          rawEvent: ev,
        };
        dkEvents.push(meta);
        dkByMatchupTeams.set(`${awayIso}|${homeIso}`, meta);
        fixturesByKey.set(fKey, {
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayIso,
          homeTeam: homeIso,
          fixtureKey: fKey,
        });

        const propsArr = Array.isArray(ev.props)
          ? (ev.props as Array<Record<string, unknown>>)
          : [];
        for (const pr of propsArr) {
          const pname = String(pr.player_name ?? "").trim().toLowerCase();
          if (pname && pname !== "unknown") {
            playerToDkEvent.set(pname, meta);
          }
        }
      } catch {
        continue;
      }
    }
  }

  // 1. Crossbook + Pinnacle sharp matched lines (crossbook_edges.csv)
  const crossbookPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/crossbook_edges.csv",
  );
  if (fs.existsSync(crossbookPath)) {
    const rows = parseSimpleCsv(fs.readFileSync(crossbookPath, "utf8")).slice(
      0,
      maxCrossbook,
    );
    for (const r of rows) {
      const league = (r.sport ?? "").trim().toUpperCase();
      const parsedTeams = splitAwayAtHome(r.event ?? "");
      if (!league || !parsedTeams) continue;

      let startIso = parseYyyyMmDdToIsoUtc(r.date ?? "");
      let fKey: string;
      try {
        const probeKey = buildFixtureKey({
          league,
          startTimeUtc: startIso,
          awayTeam: parsedTeams.away,
          homeTeam: parsedTeams.home,
        });
        if (league === "NFL") {
          const segs = probeKey.split("|");
          const dkMatch = dkByMatchupTeams.get(`${segs[2]}|${segs[3]}`);
          if (dkMatch) {
            startIso = dkMatch.dateUtc;
          }
        }
        fKey = buildFixtureKey({
          league,
          startTimeUtc: startIso,
          awayTeam: parsedTeams.away,
          homeTeam: parsedTeams.home,
        });
      } catch {
        continue;
      }

      if (!fixturesByKey.has(fKey)) {
        fixturesByKey.set(fKey, {
          league,
          startTimeUtc: startIso,
          awayTeam: parsedTeams.away,
          homeTeam: parsedTeams.home,
          fixtureKey: fKey,
        });
      }

      const market = (r.market ?? "moneyline").trim().toLowerCase();
      const side = (r.side ?? "away").trim().toLowerCase();
      const rawLine = r.line !== undefined && r.line !== "" ? Number(r.line) : null;
      const canonicalLine =
        rawLine === null || !Number.isFinite(rawLine)
          ? null
          : market === "spread" && side === "away"
            ? -rawLine
            : rawLine;

      const postedAm = Number(r.posted);
      const pinAm = Number(r.pin_odds);
      const fairSide = Number(r.fair);
      const rawEdgeProb = Number(r.edge);
      const hold = Math.max(0.015, Math.min(0.12, Number(r.hold) || 0.035));
      if (!Number.isFinite(postedAm) || Math.abs(postedAm) < 100) continue;
      if (!Number.isFinite(pinAm) || Math.abs(pinAm) < 100) continue;
      // Enforce AGENTS.md >12% Edge Quarantine against mis-mapped alternate lines (e.g. +390 alt puck line on -1.5)
      if (Number.isFinite(rawEdgeProb) && rawEdgeProb > 0.12) continue;
      const postedImp = americanToImpliedProb(postedAm);
      if (Number.isFinite(fairSide) && fairSide - postedImp > 0.12) continue;

      const oppSelection =
        side === "away"
          ? "home"
          : side === "home"
            ? "away"
            : side === "over"
              ? "under"
              : "over";

      const pinBucketId = `${fKey}|${market}|${canonicalLine ?? "NONE"}`;
      if (!emittedPinSides.has(pinBucketId)) {
        const pinImpSide =
          Number.isFinite(fairSide) && fairSide > 0.02 && fairSide < 0.98
            ? fairSide * (1 + hold)
            : americanToImpliedProb(pinAm);
        const pinImpOpp =
          Number.isFinite(fairSide) && fairSide > 0.02 && fairSide < 0.98
            ? (1 - fairSide) * (1 + hold)
            : Math.max(0.02, Math.min(0.98, 1 + hold - pinImpSide));
        if (pinImpSide + pinImpOpp > 1.001) {
          emittedPinSides.add(pinBucketId);
          quotes.push(
            {
              venue: "pinnacle",
              league,
              startTimeUtc: startIso,
              awayTeam: parsedTeams.away,
              homeTeam: parsedTeams.home,
              marketType: market,
              selection: side,
              line: canonicalLine,
              impliedProb: pinImpSide,
              limitUsd: 1_000,
              timestampUtc: nowIso,
            },
            {
              venue: "pinnacle",
              league,
              startTimeUtc: startIso,
              awayTeam: parsedTeams.away,
              homeTeam: parsedTeams.home,
              marketType: market,
              selection: oppSelection,
              line: canonicalLine,
              impliedProb: pinImpOpp,
              limitUsd: 1_000,
              timestampUtc: nowIso,
            },
          );
        }
      }

      quotes.push({
        venue: r.book ?? "unknown",
        league,
        startTimeUtc: startIso,
        awayTeam: parsedTeams.away,
        homeTeam: parsedTeams.home,
        marketType: market,
        selection: side,
        line: canonicalLine,
        americanOdds: postedAm,
        limitUsd: 250,
        timestampUtc: nowIso,
      });
    }
  }

  const canonicalPropStatSlug = (raw: string): string => {
    const s = raw.trim().toLowerCase();
    if (s.includes("passing plus rushing")) return "pass_rush_yds";
    if (s.includes("rush + rec")) return "rush_rec_yds";
    if (s.includes("passing yards") || s.includes("passyds") || s.includes("pass_yds")) {
      return "pass_yds";
    }
    if (
      s.includes("rushing yards") ||
      s.includes("rshyds") ||
      s.includes("rushyds") ||
      s.includes("rush_yds")
    ) {
      return "rush_yds";
    }
    if (s.includes("receiving yards") || s.includes("rec_yds")) return "rec_yds";
    if (s.includes("receptions") || s === "kxnflrec") return "receptions";
    if (s.includes("completions")) return "pass_comp";
    if (s.includes("passing attempts") || s.includes("pass attempts")) return "pass_att";
    if (s.includes("touchdown passes") || s.includes("passing tds")) return "pass_tds";
    if (s.includes("rush attempts") || s.includes("rushing attempts")) return "rush_att";
    if (s.includes("interceptions")) return "interceptions";
    if (s === "total points" || s === "points" || s === "kxnbapts") return "points";
    if (s.includes("rebounds") || s === "kxnbareb") return "rebounds";
    if (s.includes("assists") || s === "kxnbaast") return "assists";
    if (s.includes("shots on goal")) return "sog";
    if (s.includes("goals") && !s.includes("field goals")) return "goals";
    if (s.includes("saves")) return "saves";
    if (s.includes("threes")) return "threes";
    if (s === "kxnfltd" || s.includes("anytime td")) return "touchdowns";
    return s.replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
  };

  // 2. Real `pin_periods.csv` & `pin_props.csv` sharp Pinnacle quotes mapped to canonical fixtures
  const pinMatchupToFixture = new Map<
    string,
    { league: string; awayTeam: string; homeTeam: string; startTimeUtc: string }
  >();

  const pinPeriodsPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/pin_periods.csv",
  );
  if (fs.existsSync(pinPeriodsPath)) {
    const periodRows = parseSimpleCsv(fs.readFileSync(pinPeriodsPath, "utf8"));
    // Match NFL Pinnacle event IDs to DK events via full-game away moneyline implied probability
    const nflEventAwayMl = new Map<string, number>();
    for (const r of periodRows) {
      if (
        r.sport?.toLowerCase() === "nfl" &&
        r.period === "event" &&
        r.market === "moneyline" &&
        r.side === "away"
      ) {
        const am = Number(r.price);
        if (Number.isFinite(am) && Math.abs(am) >= 100 && r.event) {
          nflEventAwayMl.set(r.event, americanToImpliedProb(am));
        }
      }
    }
    const usedDkKeys = new Set<string>();
    for (const [pinEvId, pinImp] of nflEventAwayMl.entries()) {
      let bestMeta: DkEventMeta | null = null;
      let bestGap = 0.04;
      for (const meta of dkEvents) {
        if (meta.awayImp === null || usedDkKeys.has(meta.fixtureKey)) continue;
        const gap = Math.abs(meta.awayImp - pinImp);
        if (gap < bestGap) {
          bestGap = gap;
          bestMeta = meta;
        }
      }
      if (bestMeta) {
        usedDkKeys.add(bestMeta.fixtureKey);
        pinMatchupToFixture.set(pinEvId, {
          league: "NFL",
          awayTeam: bestMeta.awayAbbr,
          homeTeam: bestMeta.homeAbbr,
          startTimeUtc: bestMeta.dateUtc,
        });
      }
    }

    // Emit Pinnacle `1h` and `event` period quotes for every resolved fixture
    for (const r of periodRows) {
      const fx = pinMatchupToFixture.get(r.event ?? "");
      if (!fx) continue;
      const periodPrefix = r.period === "1h" ? "1h_" : r.period === "event" ? "" : "";
      if (r.period !== "1h" && r.period !== "event") continue;
      const baseMarket = (r.market ?? "").trim().toLowerCase();
      if (baseMarket !== "moneyline" && baseMarket !== "spread" && baseMarket !== "total") {
        continue;
      }
      const marketType = `${periodPrefix}${baseMarket}`;
      const side = (r.side ?? "").trim().toLowerCase();
      const am = Number(r.price);
      if (!Number.isFinite(am) || Math.abs(am) < 100 || !side) continue;
      const rawLine = r.line !== undefined && r.line !== "" ? Number(r.line) : null;
      const canonicalLine =
        rawLine === null || !Number.isFinite(rawLine)
          ? null
          : baseMarket === "spread" && side === "away"
            ? -rawLine
            : rawLine;
      const fKey = buildFixtureKey(fx);
      const bucketId = `${fKey}|${marketType}|${canonicalLine ?? "NONE"}|${side}`;
      if (emittedPinSides.has(bucketId)) continue;
      if (emittedPinSides.has(`${fKey}|${marketType}|${canonicalLine ?? "NONE"}`)) {
        continue;
      }
      emittedPinSides.add(bucketId);
      quotes.push({
        venue: "pinnacle",
        league: fx.league,
        startTimeUtc: fx.startTimeUtc,
        awayTeam: fx.awayTeam,
        homeTeam: fx.homeTeam,
        marketType,
        selection: side,
        line: canonicalLine,
        americanOdds: am,
        limitUsd: 1_000,
        timestampUtc: nowIso,
        rawId: `pin_periods_${r.event}_${marketType}_${side}`,
      });
    }
  }

  // 3. Live DraftKings NFL board (`live_dk_odds_and_props_2026_11_27.json` ML + Spread + Total + 1H + Props)
  for (const meta of dkEvents) {
    const ev = meta.rawEvent;
    const { awayAbbr, homeAbbr, dateUtc } = meta;

    const awayMl = Number(ev.away_ml);
    const homeMl = Number(ev.home_ml);
    if (Number.isFinite(awayMl) && Math.abs(awayMl) >= 100) {
      quotes.push({
        venue: "draftkings",
        league: "NFL",
        startTimeUtc: dateUtc,
        awayTeam: awayAbbr,
        homeTeam: homeAbbr,
        marketType: "moneyline",
        selection: "away",
        line: null,
        americanOdds: awayMl,
        limitUsd: 500,
        timestampUtc: nowIso,
      });
    }
    if (Number.isFinite(homeMl) && Math.abs(homeMl) >= 100) {
      quotes.push({
        venue: "draftkings",
        league: "NFL",
        startTimeUtc: dateUtc,
        awayTeam: awayAbbr,
        homeTeam: homeAbbr,
        marketType: "moneyline",
        selection: "home",
        line: null,
        americanOdds: homeMl,
        limitUsd: 500,
        timestampUtc: nowIso,
      });
    }

    // Spread (`ev.spread` is already home-team spread perspective)
    const homeSpread = Number(ev.spread);
    const awaySpreadOdds = Number(ev.away_spread_odds);
    const homeSpreadOdds = Number(ev.home_spread_odds);
    if (Number.isFinite(homeSpread)) {
      if (Number.isFinite(awaySpreadOdds) && Math.abs(awaySpreadOdds) >= 100) {
        quotes.push({
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType: "spread",
          selection: "away",
          line: homeSpread,
          americanOdds: awaySpreadOdds,
          limitUsd: 500,
          timestampUtc: nowIso,
        });
      }
      if (Number.isFinite(homeSpreadOdds) && Math.abs(homeSpreadOdds) >= 100) {
        quotes.push({
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType: "spread",
          selection: "home",
          line: homeSpread,
          americanOdds: homeSpreadOdds,
          limitUsd: 500,
          timestampUtc: nowIso,
        });
      }
    }

    // Total (`ev.over_under`, `ev.over_odds`, `ev.under_odds`)
    const totalLine = Number(ev.over_under);
    const overOdds = Number(ev.over_odds);
    const underOdds = Number(ev.under_odds);
    if (Number.isFinite(totalLine) && totalLine > 0) {
      if (Number.isFinite(overOdds) && Math.abs(overOdds) >= 100) {
        quotes.push({
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType: "total",
          selection: "OVER",
          line: totalLine,
          americanOdds: overOdds,
          limitUsd: 500,
          timestampUtc: nowIso,
        });
      }
      if (Number.isFinite(underOdds) && Math.abs(underOdds) >= 100) {
        quotes.push({
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType: "total",
          selection: "UNDER",
          line: totalLine,
          americanOdds: underOdds,
          limitUsd: 500,
          timestampUtc: nowIso,
        });
      }
    }

    // 1st-Half Totals & Player Props inside `ev.props`
    const propsArr = Array.isArray(ev.props)
      ? (ev.props as Array<Record<string, unknown>>)
      : [];
    let emittedDkProps = 0;
    for (const pr of propsArr) {
      if (emittedDkProps >= 250) break;
      const mktRaw = String(pr.market ?? "").trim();
      const pName = String(pr.player_name ?? "").trim();
      const lineNum = Number(pr.line);
      const oAm = Number(pr.over_odds);
      const uAm = Number(pr.under_odds);
      if (
        !Number.isFinite(lineNum) ||
        !Number.isFinite(oAm) ||
        !Number.isFinite(uAm) ||
        Math.abs(oAm) < 100 ||
        Math.abs(uAm) < 100
      ) {
        continue;
      }
      const pSlug = pName.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
      let marketType = "";
      if (pName === "Unknown" && mktRaw === "1st Half Total") {
        marketType = "1h_total";
      } else if (pName !== "Unknown" && /^1st Half\b/i.test(mktRaw)) {
        marketType = `1h_prop_${canonicalPropStatSlug(mktRaw.replace(/^1st Half\s+/i, ""))}_${pSlug}`;
      } else if (pName !== "Unknown" && !/^(1st|2nd|3rd|4th)\s+Quarter\b/i.test(mktRaw)) {
        marketType = `prop_${canonicalPropStatSlug(mktRaw)}_${pSlug}`;
      }
      if (!marketType) continue;
      quotes.push(
        {
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType,
          selection: "OVER",
          line: lineNum,
          americanOdds: oAm,
          limitUsd: 250,
          timestampUtc: nowIso,
        },
        {
          venue: "draftkings",
          league: "NFL",
          startTimeUtc: dateUtc,
          awayTeam: awayAbbr,
          homeTeam: homeAbbr,
          marketType,
          selection: "UNDER",
          line: lineNum,
          americanOdds: uAm,
          limitUsd: 250,
          timestampUtc: nowIso,
        },
      );
      emittedDkProps++;
    }
  }

  // 4. Real `pin_props.csv` Pinnacle player-prop pairs mapped via player name onto canonical NFL/NBA fixtures
  const pinPropsPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/pin_props.csv",
  );
  const kalshiPlayerFixtureMap = new Map<
    string,
    { league: string; awayTeam: string; homeTeam: string; startTimeUtc: string }
  >();
  const kalshiHoldoutPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/holdout.jsonl",
  );
  const kalshiHoldoutRecords: Array<{
    ticker?: string;
    series?: string;
    price?: number | null;
    close?: string;
    line?: number | null;
    player?: string;
  }> = [];

  if (fs.existsSync(kalshiHoldoutPath)) {
    const lines = fs
      .readFileSync(kalshiHoldoutPath, "utf8")
      .split(/\r?\n/)
      .filter((l) => l.trim().length > 0);
    for (const line of lines) {
      const rec = JSON.parse(line) as (typeof kalshiHoldoutRecords)[number];
      kalshiHoldoutRecords.push(rec);
      const ticker = String(rec.ticker ?? "");
      const parsedT = parseKalshiTickerDateAndTeams(ticker);
      const pName = String(rec.player ?? "").trim().toLowerCase();
      if (!parsedT || !pName) continue;
      const seriesUpper = String(rec.series ?? "").toUpperCase();
      const kalshiLeague = seriesUpper.includes("NBA")
        ? "NBA"
        : seriesUpper.includes("MLB")
          ? "MLB"
          : seriesUpper.includes("NHL")
            ? "NHL"
            : "NFL";
      const dkMeta =
        kalshiLeague === "NFL"
          ? dkByMatchupTeams.get(`${parsedT.awayCode}|${parsedT.homeCode}`)
          : undefined;
      const startTimeUtc = dkMeta ? dkMeta.dateUtc : parsedT.dateIso;
      try {
        buildFixtureKey({
          league: kalshiLeague,
          startTimeUtc,
          awayTeam: parsedT.awayCode,
          homeTeam: parsedT.homeCode,
        });
        kalshiPlayerFixtureMap.set(`${kalshiLeague}|${pName}`, {
          league: kalshiLeague,
          awayTeam: parsedT.awayCode,
          homeTeam: parsedT.homeCode,
          startTimeUtc,
        });
      } catch {
        continue;
      }
    }
  }

  if (fs.existsSync(pinPropsPath)) {
    const propRows = parseSimpleCsv(fs.readFileSync(pinPropsPath, "utf8"));
    let addedPinProps = 0;
    for (const r of propRows) {
      if (addedPinProps >= 3_000) break;
      const sportUpper = String(r.sport ?? "").trim().toUpperCase();
      const pLower = String(r.player ?? "").trim().toLowerCase();
      const pSlug = pLower.replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
      const mktSlug = canonicalPropStatSlug(String(r.market ?? ""));
      const periodRaw = String(r.period ?? "0").trim();
      const periodPrefix =
        periodRaw === "0"
          ? "prop_"
          : periodRaw === "1"
            ? "1h_prop_"
            : `p${periodRaw}_prop_`;
      const sideUpper = String(r.side ?? "").trim().toUpperCase();
      const am = Number(r.price);
      const lineNum = Number(r.line);
      const limUsd = Number(r.limit) || 500;
      if (
        !pSlug ||
        !mktSlug ||
        (sideUpper !== "OVER" && sideUpper !== "UNDER") ||
        !Number.isFinite(am) ||
        Math.abs(am) < 100 ||
        !Number.isFinite(lineNum)
      ) {
        continue;
      }
      const dkEv = sportUpper === "NFL" ? playerToDkEvent.get(pLower) : undefined;
      const fx =
        pinMatchupToFixture.get(r.matchup ?? "") ??
        (dkEv
          ? {
              league: "NFL",
              awayTeam: dkEv.awayAbbr,
              homeTeam: dkEv.homeAbbr,
              startTimeUtc: dkEv.dateUtc,
            }
          : kalshiPlayerFixtureMap.get(`${sportUpper}|${pLower}`));
      if (!fx) continue;

      quotes.push({
        venue: "pinnacle",
        league: fx.league,
        startTimeUtc: fx.startTimeUtc,
        awayTeam: fx.awayTeam,
        homeTeam: fx.homeTeam,
        marketType: `${periodPrefix}${mktSlug}_${pSlug}`,
        selection: sideUpper,
        line: lineNum,
        americanOdds: am,
        limitUsd: limUsd,
        timestampUtc: nowIso,
        rawId: `pin_props_${r.matchup}_${periodRaw}_${pSlug}_${lineNum}_${sideUpper}`,
      });
      addedPinProps++;
    }
  }

  // 5. Kalshi CFTC-regulated binary contracts (`period_train.jsonl` 1H totals/moneylines + `holdout.jsonl` props)
  let addedKalshi = 0;
  const periodTrainPath = path.join(
    root,
    "intelligence/intel_plus_2026_11_27/engines/period_train.jsonl",
  );
  if (fs.existsSync(periodTrainPath)) {
    const ptLines = fs
      .readFileSync(periodTrainPath, "utf8")
      .split(/\r?\n/)
      .filter((l) => l.trim().length > 0);
    let addedNfl1H = 0;
    let addedNba1H = 0;
    const perLeagueCap = Math.max(20, Math.floor(maxKalshi / 2));
    for (const line of ptLines) {
      if (addedNfl1H >= perLeagueCap && addedNba1H >= perLeagueCap) break;
      const rec = JSON.parse(line) as {
        series?: string;
        ticker?: string;
        strike?: number | null;
        side?: string;
        first_mid?: number | null;
      };
      const series = String(rec.series ?? "").toUpperCase();
      if (series !== "KXNFL1HTOTAL" && series !== "KXNBA1HTOTAL") continue;
      if (series === "KXNFL1HTOTAL" && addedNfl1H >= perLeagueCap) continue;
      if (series === "KXNBA1HTOTAL" && addedNba1H >= perLeagueCap) continue;
      const pOver = Number(rec.first_mid);
      const strike = Number(rec.strike);
      if (!Number.isFinite(pOver) || pOver <= 0.02 || pOver >= 0.98) continue;
      if (!Number.isFinite(strike)) continue;

      const parsedT = parseKalshiTickerDateAndTeams(String(rec.ticker ?? ""));
      if (!parsedT) continue;
      const kalshiLeague = series.startsWith("KXNBA") ? "NBA" : "NFL";
      const dkMeta =
        kalshiLeague === "NFL"
          ? dkByMatchupTeams.get(`${parsedT.awayCode}|${parsedT.homeCode}`)
          : undefined;
      const startTimeUtc = dkMeta ? dkMeta.dateUtc : parsedT.dateIso;

      try {
        verifyVenueClearedOrThrow("kalshi");
        buildFixtureKey({
          league: kalshiLeague,
          startTimeUtc,
          awayTeam: parsedT.awayCode,
          homeTeam: parsedT.homeCode,
        });
        quotes.push(
          {
            venue: "kalshi",
            league: kalshiLeague,
            startTimeUtc,
            awayTeam: parsedT.awayCode,
            homeTeam: parsedT.homeCode,
            marketType: "1h_total",
            selection: "OVER",
            line: strike,
            impliedProb: pOver,
            limitUsd: 500,
            timestampUtc: nowIso,
            rawId: `${rec.ticker}_OVER`,
          },
          {
            venue: "kalshi",
            league: kalshiLeague,
            startTimeUtc,
            awayTeam: parsedT.awayCode,
            homeTeam: parsedT.homeCode,
            marketType: "1h_total",
            selection: "UNDER",
            line: strike,
            impliedProb: Number((1 - pOver).toFixed(4)),
            limitUsd: 500,
            timestampUtc: nowIso,
            rawId: `${rec.ticker}_UNDER`,
          },
        );
        if (kalshiLeague === "NFL") addedNfl1H += 2;
        else addedNba1H += 2;
        addedKalshi += 2;
      } catch {
        continue;
      }
    }
  }

  for (const rec of kalshiHoldoutRecords) {
    if (addedKalshi >= maxKalshi + 40) break;
    if (rec.price === null || rec.price === undefined) continue;
    const p = Number(rec.price);
    if (!Number.isFinite(p) || p <= 0.02 || p >= 0.98) continue;
    const ticker = String(rec.ticker ?? "");
    const parsedT = parseKalshiTickerDateAndTeams(ticker);
    if (!parsedT) continue;
    const seriesUpper = String(rec.series ?? "").toUpperCase();
    const kalshiLeague = seriesUpper.includes("NBA")
      ? "NBA"
      : seriesUpper.includes("MLB")
        ? "MLB"
        : seriesUpper.includes("NHL")
          ? "NHL"
          : "NFL";
    const dkMeta =
      kalshiLeague === "NFL"
        ? dkByMatchupTeams.get(`${parsedT.awayCode}|${parsedT.homeCode}`)
        : undefined;
    const startTimeUtc = dkMeta ? dkMeta.dateUtc : parsedT.dateIso;
    const pSlug = String(rec.player ?? "player")
      .trim()
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, "_")
      .replace(/^_+|_+$/g, "");
    const propStatSlug = canonicalPropStatSlug(String(rec.series ?? "kalshi_prop"));

    try {
      verifyVenueClearedOrThrow("kalshi");
      buildFixtureKey({
        league: kalshiLeague,
        startTimeUtc,
        awayTeam: parsedT.awayCode,
        homeTeam: parsedT.homeCode,
      });
      quotes.push(
        {
          venue: "kalshi",
          league: kalshiLeague,
          startTimeUtc,
          awayTeam: parsedT.awayCode,
          homeTeam: parsedT.homeCode,
          marketType: `prop_${propStatSlug}_${pSlug}`,
          selection: "OVER",
          line: rec.line ?? null,
          impliedProb: p,
          limitUsd: 500,
          timestampUtc: nowIso,
          rawId: `${ticker}_OVER`,
        },
        {
          venue: "kalshi",
          league: kalshiLeague,
          startTimeUtc,
          awayTeam: parsedT.awayCode,
          homeTeam: parsedT.homeCode,
          marketType: `prop_${propStatSlug}_${pSlug}`,
          selection: "UNDER",
          line: rec.line ?? null,
          impliedProb: Number((1 - p).toFixed(4)),
          limitUsd: 500,
          timestampUtc: nowIso,
          rawId: `${ticker}_UNDER`,
        },
      );
      addedKalshi += 2;
    } catch {
      continue;
    }
  }

  // 6. Breaking NFL injury triggers (`espn_nfl_injuries_2026-11-25.json` + `injuries_2026.csv` with TRUE file/feed timestamps)
  const injuryAlerts: BreakingInjuryAlert[] = loadEspnInjuryAlerts({
    repoRoot: root,
    maxAlerts: Math.ceil(maxInjuries / 2),
  });

  const injuriesCsvPath = path.join(root, "data/nflverse/injuries_2026.csv");
  if (fs.existsSync(injuriesCsvPath) && injuryAlerts.length < maxInjuries) {
    const csvMtimeIso = fs.statSync(injuriesCsvPath).mtime.toISOString();
    const injRows = parseSimpleCsv(fs.readFileSync(injuriesCsvPath, "utf8"));
    let maxWeek = 0;
    for (const r of injRows) {
      const w = Number(r.week);
      if (Number.isFinite(w) && w > maxWeek) maxWeek = w;
    }
    const keyPositions = new Set(["QB", "RB", "WR", "TE", "LT", "RT", "DE", "CB"]);
    for (const r of injRows) {
      if (injuryAlerts.length >= maxInjuries) break;
      if (Number(r.week) !== maxWeek) continue;
      const status = (r.report_status ?? "").trim();
      const pos = (r.position ?? "").trim().toUpperCase();
      if (!keyPositions.has(pos)) continue;
      if (!/^(Out|Doubtful|Questionable)$/i.test(status)) continue;
      const modRaw = (r.date_modified ?? "").trim();
      const reportedIso =
        modRaw && !Number.isNaN(new Date(modRaw).getTime())
          ? new Date(modRaw).toISOString()
          : csvMtimeIso;
      injuryAlerts.push({
        id: `nfl-w${maxWeek}-${r.gsis_id || r.full_name}`,
        league: "NFL",
        player: r.full_name ?? "Unknown",
        status,
        severity: status.toUpperCase(),
        reportedAtUtc: reportedIso,
      });
    }
  }

  return {
    nowUtc: nowDate,
    fixtures: Array.from(fixturesByKey.values()),
    quotes,
    injuryAlerts,
  };
}

/**
 * Optional Neon-sleep-aware dispatcher to `POST /api/ingest?pack=intel`.
 * Honors AGENTS.md Section 2.6 (`02:30-06:30 America/Chicago` across CST & CDT)
 * and authenticates with `Authorization: Bearer <INGEST_TOKEN | CRON_SECRET>` per `apps/web/app/api/ingest/route.ts`.
 */
export async function dispatchPricingEdgesToIngest(
  payloads: AlertWebhookPayload[],
  options: {
    nowUtc?: string | Date;
    ingestUrl?: string;
    apiKey?: string;
    pack?: "core" | "props" | "offers" | "intel" | "all";
    fetchImpl?: typeof fetch;
  } = {},
): Promise<IngestDispatchResult> {
  const nowDate = options.nowUtc ?? new Date();
  if (isNeonSleepWindowChicago(nowDate)) {
    return {
      dispatched: false,
      attempted: false,
      skippedSleepWindow: true,
      payloadCount: payloads.length,
      reason: "NEON_SLEEP_WINDOW_AMERICA_CHICAGO_0230_0630",
    };
  }
  if (payloads.length === 0) {
    return {
      dispatched: false,
      attempted: false,
      skippedSleepWindow: false,
      payloadCount: 0,
      reason: "NO_PAYLOADS",
    };
  }
  const rawIngestUrl = (
    options.ingestUrl ??
    process.env.GSE_INGEST_API_URL ??
    ""
  ).trim();
  if (!rawIngestUrl) {
    return {
      dispatched: false,
      attempted: false,
      skippedSleepWindow: false,
      payloadCount: payloads.length,
      reason: "GSE_INGEST_API_URL_UNSET",
    };
  }
  const fetchFn = options.fetchImpl ?? globalThis.fetch;
  if (typeof fetchFn !== "function") {
    return {
      dispatched: false,
      attempted: false,
      skippedSleepWindow: false,
      payloadCount: payloads.length,
      reason: "FETCH_UNAVAILABLE",
    };
  }

  const resolvedUrl = (() => {
    try {
      const u = new URL(rawIngestUrl);
      if (!u.searchParams.get("pack")) {
        u.searchParams.set("pack", options.pack ?? "intel");
      }
      return u.toString();
    } catch {
      return rawIngestUrl.includes("pack=")
        ? rawIngestUrl
        : `${rawIngestUrl}${rawIngestUrl.includes("?") ? "&" : "?"}pack=${options.pack ?? "intel"}`;
    }
  })();

  const headers: Record<string, string> = {
    "content-type": "application/json",
  };
  const token = (
    options.apiKey ??
    process.env.INGEST_TOKEN ??
    process.env.CRON_SECRET ??
    process.env.GSE_INTERNAL_API_KEY ??
    ""
  ).trim();
  if (token) {
    headers["authorization"] = `Bearer ${token}`;
  }

  const res = await fetchFn(resolvedUrl, {
    method: "POST",
    headers,
    body: JSON.stringify({
      source: "live-pricing-desk",
      generatedAtUtc:
        nowDate instanceof Date ? nowDate.toISOString() : String(nowDate),
      edges: payloads,
    }),
  });
  return {
    dispatched: res.ok,
    attempted: true,
    skippedSleepWindow: false,
    payloadCount: payloads.length,
    targetUrl: resolvedUrl,
    statusCode: res.status,
    reason: res.ok ? undefined : `HTTP_${res.status}`,
  };
}
