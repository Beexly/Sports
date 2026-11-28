/**
 * Server-only reader for sanitized `intelligence/intel_plus_2026_11_27/engines` artefacts.
 *
 * Powers:
 *   - `/api/intel/[sport]` (read-only fair/posted/hold/edge/staleness feed, max 200 rows)
 *   - `/api/intel/edge` (default slate book rows forwarded to `gse-ml-service` `/price/quote`)
 *   - `SharpHoldComparisonPanel` (server-rendered fair vs posted comparison on `/ev`)
 *   - `lib/ingest` pack verification (`core`, `props`, `offers`, `intel`)
 *
 * Law 1: Fair value comes strictly from the sharp reference (`pin_props.csv` de-vigged fair or
 * paired sharp consensus), never from de-vigging a single target soft book against itself.
 */
import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";

export const SUPPORTED_INTEL_SPORTS = ["nfl", "nba", "nhl", "ncaaf", "ncaab", "mlb", "all"] as const;
export type SupportedIntelSport = (typeof SUPPORTED_INTEL_SPORTS)[number];

export interface IntelFeedRow {
  readonly id: string;
  readonly sport: string;
  readonly event: string;
  readonly player: string | null;
  readonly market: string;
  readonly period: string;
  readonly side: string;
  readonly line: number | null;
  readonly posted: number;
  readonly postedImplied: number;
  readonly fair: number;
  readonly hold: number;
  readonly edge: number;
  readonly edgeOverHold: boolean;
  readonly limit: number | null;
  readonly staleness: string;
}

export interface IntelSlateBookInput {
  readonly sport: string;
  readonly event: string;
  readonly market: string;
  readonly side: string;
  readonly line: number | null;
  readonly fairProb: number;
  readonly hold: number;
  readonly books: readonly {
    readonly book: string;
    readonly postedOdds: number;
  }[];
}

function resolveBundleEngineDir(): string {
  const primary = resolve(process.cwd(), "intelligence/intel_plus_2026_11_27/engines");
  const workspaceFallback = resolve(process.cwd(), "../../intelligence/intel_plus_2026_11_27/engines");
  if (existsSync(primary)) return primary;
  if (existsSync(workspaceFallback)) return workspaceFallback;
  return primary;
}

export function americanToImplied(odds: number): number {
  if (!Number.isFinite(odds) || (odds > -100 && odds < 100)) return 0.5;
  if (odds > 0) return 100 / (odds + 100);
  return -odds / (-odds + 100);
}

function parseSimpleCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur);
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur);
  return out;
}

function fileStalenessIso(filePath: string): string {
  try {
    return statSync(filePath).mtime.toISOString();
  } catch {
    return new Date(0).toISOString();
  }
}

export function normalizeIntelSport(raw: string): SupportedIntelSport | null {
  const lower = (raw || "").trim().toLowerCase();
  const mapped = lower === "cfb" ? "ncaaf" : lower;
  return (SUPPORTED_INTEL_SPORTS as readonly string[]).includes(mapped)
    ? (mapped as SupportedIntelSport)
    : null;
}

/**
 * Load sharp de-vigged Pinnacle prop & period rows from `pin_props.csv`, computing
 * exact paired two-way hold where both sides of `(sport, matchup, player, market, period, line)`
 * are present.
 */
export function loadIntelFeedRows(
  sport: SupportedIntelSport = "all",
  maxRows = 200,
): { rows: IntelFeedRow[]; staleness: string; sourceCount: number } {
  const cap = Math.max(1, Math.min(200, Math.floor(maxRows)));
  const engineDir = resolveBundleEngineDir();
  const csvPath = resolve(engineDir, "pin_props.csv");
  const staleness = fileStalenessIso(csvPath);

  if (!existsSync(csvPath)) {
    return { rows: [], staleness, sourceCount: 0 };
  }

  const rawText = readFileSync(csvPath, "utf8");
  const lines = rawText.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length <= 1) {
    return { rows: [], staleness, sourceCount: 0 };
  }

  // Header: sport,matchup,player,market,period,line,side,price,fair,limit
  interface RawPropRow {
    sport: string;
    matchup: string;
    player: string;
    market: string;
    period: string;
    line: number | null;
    side: string;
    price: number;
    fair: number;
    limit: number | null;
  }

  const parsed: RawPropRow[] = [];
  const pairImpliedSum = new Map<string, number>();

  for (let i = 1; i < lines.length; i++) {
    const rawLine = lines[i];
    if (!rawLine) continue;
    const cols = parseSimpleCsvLine(rawLine);
    if (cols.length < 9) continue;
    const sp = (cols[0] ?? "").trim().toLowerCase();
    if (sport !== "all" && sp !== sport) continue;
    const price = Number(cols[7] ?? "");
    const fair = Number(cols[8] ?? "");
    if (!Number.isFinite(price) || !Number.isFinite(fair) || fair <= 0 || fair >= 1) continue;
    if (price > -100 && price < 100) continue;
    const lineCell = (cols[5] ?? "").trim();
    const lineVal = lineCell === "" ? null : Number(lineCell);
    const limitCell = (cols[9] ?? "").trim();
    const limitVal = limitCell !== "" ? Number(limitCell) : null;
    const row: RawPropRow = {
      sport: sp,
      matchup: (cols[1] ?? "").trim(),
      player: (cols[2] ?? "").trim(),
      market: (cols[3] ?? "").trim(),
      period: (cols[4] ?? "").trim() || "event",
      line: lineVal !== null && Number.isFinite(lineVal) ? lineVal : null,
      side: (cols[6] ?? "").trim(),
      price: Math.trunc(price),
      fair,
      limit: limitVal !== null && Number.isFinite(limitVal) ? limitVal : null,
    };
    parsed.push(row);
    const key = `${row.sport}|${row.matchup}|${row.player}|${row.market}|${row.period}|${row.line ?? ""}`;
    pairImpliedSum.set(key, (pairImpliedSum.get(key) ?? 0) + americanToImplied(row.price));
  }

  const fullRows: IntelFeedRow[] = parsed.map((r, idx) => {
    const key = `${r.sport}|${r.matchup}|${r.player}|${r.market}|${r.period}|${r.line ?? ""}`;
    const impSum = pairImpliedSum.get(key) ?? 1.05;
    const postedImplied = americanToImplied(r.price);
    const hold = impSum > 1 ? impSum - 1 : Math.max(0, postedImplied - r.fair);
    const edge = r.fair - postedImplied;
    return {
      id: `intel_${r.sport}_${idx}`,
      sport: r.sport.toUpperCase(),
      event: r.matchup,
      player: r.player || null,
      market: r.market,
      period: r.period,
      side: r.side,
      line: r.line,
      posted: r.price,
      postedImplied: Number(postedImplied.toFixed(4)),
      fair: Number(r.fair.toFixed(4)),
      hold: Number(hold.toFixed(4)),
      edge: Number(edge.toFixed(4)),
      edgeOverHold: edge > hold,
      limit: r.limit,
      staleness,
    };
  });

  // Sort by highest edge relative to hold so the tightest/positive pricing rows lead.
  fullRows.sort((a, b) => b.edge - b.hold - (a.edge - a.hold));

  return {
    rows: fullRows.slice(0, cap),
    staleness,
    sourceCount: fullRows.length,
  };
}

/**
 * Build up to `maxRows` (<= 50) multi-book quote inputs from the bundle's sharp rows
 * for `GET /api/intel/edge`.
 */
export function loadDefaultEdgeSlateInputs(
  sport: SupportedIntelSport = "all",
  maxRows = 25,
): IntelSlateBookInput[] {
  const cap = Math.max(1, Math.min(50, Math.floor(maxRows)));
  const { rows } = loadIntelFeedRows(sport, cap);
  return rows.map((row) => ({
    sport: row.sport,
    event: row.player ? `${row.event} - ${row.player}` : row.event,
    market: row.market,
    side: row.side,
    line: row.line,
    fairProb: row.fair,
    hold: row.hold > 0 && row.hold <= 0.3 ? row.hold : 0.05,
    books: [
      {
        book: "sharp_posted",
        postedOdds: row.posted,
      },
    ],
  }));
}

export function countBundleArtefactRows(fileName: string): number {
  const engineDir = resolveBundleEngineDir();
  const fullPath = resolve(engineDir, fileName);
  if (!existsSync(fullPath)) return 0;
  const lines = readFileSync(fullPath, "utf8")
    .split(/\r?\n/)
    .filter((l) => l.trim().length > 0);
  if (fileName.endsWith(".csv")) {
    return Math.max(0, lines.length - 1);
  }
  return lines.length;
}
