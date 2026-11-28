/**
 * Server-only reader for sanitized `intelligence/intel_plus_2026_11_27/engines` artefacts.
 *
 * Powers:
 *   - `/api/intel/[sport]` (read-only fair/posted/hold/edge/staleness feed, max 200 rows)
 *   - `/api/intel/edge` (default slate book rows forwarded to `gse-ml-service` `/price/quote`)
 *   - `SharpHoldComparisonPanel` (server-rendered fair vs posted comparison on `/ev`)
 *   - `lib/ingest` pack verification (`core`, `props`, `offers`, `intel`)
 *
 * Law 1: Fair value comes strictly from the sharp reference (`crossbook_edges.csv` Pinnacle
 * `book_id = '15'` two-way de-vigged fair), NEVER from the US soft book being beaten.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync, statSync } from "node:fs";
import { resolve } from "node:path";

let bundleCacheEpoch = 0;
const feedMemoCache = new Map<
  string,
  { epoch: number; mtimeMs: number; rows: IntelFeedRow[]; staleness: string }
>();

export function invalidateBundleDataCache(): number {
  bundleCacheEpoch += 1;
  feedMemoCache.clear();
  return bundleCacheEpoch;
}

export const SUPPORTED_INTEL_SPORTS = ["nfl", "nba", "nhl", "ncaaf", "ncaab", "mlb", "all"] as const;
export type SupportedIntelSport = (typeof SUPPORTED_INTEL_SPORTS)[number];

export interface IntelFeedRow {
  readonly id: string;
  readonly sport: string;
  readonly event: string;
  readonly player: string | null;
  readonly book: string;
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
  readonly moneyGap?: number;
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
  readonly moneyGap: number;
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
 * Load Law-1 cross-book rows from `crossbook_edges.csv` where `fair` and `hold` are measured
 * strictly on Pinnacle's two-way market (`book_id = '15'`) and `posted` is the US soft book
 * price (`draftkings`, `fanduel`, `betmgm`, `caesars`, `betrivers`, `espnbet`), quarantined
 * against `> 12%` live-state mismatches and free of raw numeric matchup IDs.
 */
export function loadIntelFeedRows(
  sport: SupportedIntelSport = "all",
  maxRows = 200,
): { rows: IntelFeedRow[]; staleness: string; sourceCount: number } {
  const cap = Math.max(1, Math.min(200, Math.floor(maxRows)));
  const engineDir = resolveBundleEngineDir();
  const crossbookPath = resolve(engineDir, "crossbook_edges.csv");
  const staleness = fileStalenessIso(crossbookPath);

  if (!existsSync(crossbookPath)) {
    return { rows: [], staleness, sourceCount: 0 };
  }

  let mtimeMs = 0;
  try {
    mtimeMs = statSync(crossbookPath).mtimeMs;
  } catch {
    mtimeMs = 0;
  }
  const memo = feedMemoCache.get(sport);
  if (memo && memo.epoch === bundleCacheEpoch && memo.mtimeMs === mtimeMs) {
    return {
      rows: memo.rows.slice(0, cap),
      staleness: memo.staleness,
      sourceCount: memo.rows.length,
    };
  }

  const rawText = readFileSync(crossbookPath, "utf8");
  const lines = rawText.split(/\r?\n/).filter((l) => l.trim().length > 0);
  if (lines.length <= 1) {
    return { rows: [], staleness, sourceCount: 0 };
  }

  // Header: sport,date,event,market,side,line,book,posted,pin_odds,fair,hold,edge,money_gap
  const fullRows: IntelFeedRow[] = [];
  for (let i = 1; i < lines.length; i++) {
    const rawLine = lines[i];
    if (!rawLine) continue;
    const cols = parseSimpleCsvLine(rawLine);
    if (cols.length < 12) continue;
    const sp = (cols[0] ?? "").trim().toLowerCase();
    if (sport !== "all" && sp !== sport) continue;
    const event = (cols[2] ?? "").trim();
    if (!event || /^\d+$/.test(event)) continue;
    const market = (cols[3] ?? "").trim();
    const side = (cols[4] ?? "").trim();
    const lineCell = (cols[5] ?? "").trim();
    const lineVal = lineCell === "" ? null : Number(lineCell);
    const book = (cols[6] ?? "").trim() || "softbook";
    const posted = Number(cols[7] ?? "");
    const fair = Number(cols[9] ?? "");
    const hold = Number(cols[10] ?? "");
    if (!Number.isFinite(posted) || (posted > -100 && posted < 100)) continue;
    if (!Number.isFinite(fair) || fair <= 0 || fair >= 1) continue;
    if (!Number.isFinite(hold) || hold < 0 || hold > 0.3) continue;

    const postedInt = Math.trunc(posted);
    const postedImplied = americanToImplied(postedInt);
    const edge = fair - postedImplied;
    if (Math.abs(edge) > 0.12) continue;
    const rawGap = cols.length >= 13 && (cols[12] ?? "").trim() !== "" ? Number(cols[12]) : 0;
    const moneyGap =
      Number.isFinite(rawGap) && Math.abs(rawGap) <= 100 ? Number(rawGap.toFixed(2)) : 0;

    fullRows.push({
      id: `intel_${sp}_${fullRows.length}`,
      sport: sp.toUpperCase(),
      event,
      player: null,
      book,
      market,
      period: "event",
      side,
      line: lineVal !== null && Number.isFinite(lineVal) ? lineVal : null,
      posted: postedInt,
      postedImplied: Number(postedImplied.toFixed(4)),
      fair: Number(fair.toFixed(4)),
      hold: Number(hold.toFixed(4)),
      edge: Number(edge.toFixed(4)),
      edgeOverHold: edge > hold,
      moneyGap,
      limit: null,
      staleness,
    });
  }

  // Sort by highest soft-vs-sharp edge descending so real positive edges lead.
  fullRows.sort((a, b) => b.edge - a.edge || a.event.localeCompare(b.event));
  feedMemoCache.set(sport, { epoch: bundleCacheEpoch, mtimeMs, rows: fullRows, staleness });

  return {
    rows: fullRows.slice(0, cap),
    staleness,
    sourceCount: fullRows.length,
  };
}

/**
 * Group Law-1 cross-book rows by `(sport, event, market, side, line)` into up to `maxRows`
 * (`<= 50`) multi-book quote inputs for `GET /api/intel/edge`.
 */
export function loadDefaultEdgeSlateInputs(
  sport: SupportedIntelSport = "all",
  maxRows = 25,
): IntelSlateBookInput[] {
  const cap = Math.max(1, Math.min(50, Math.floor(maxRows)));
  const { rows } = loadIntelFeedRows(sport, 200);
  const grouped = new Map<
    string,
    {
      sport: string;
      event: string;
      market: string;
      side: string;
      line: number | null;
      fairProb: number;
      hold: number;
      moneyGap: number;
      books: { book: string; postedOdds: number }[];
    }
  >();

  for (const row of rows) {
    const key = `${row.sport}|${row.event}|${row.market}|${row.side}|${row.line ?? ""}`;
    let entry = grouped.get(key);
    if (!entry) {
      entry = {
        sport: row.sport,
        event: row.event,
        market: row.market,
        side: row.side,
        line: row.line,
        fairProb: row.fair,
        hold: row.hold > 0 && row.hold <= 0.3 ? row.hold : 0.05,
        moneyGap: row.moneyGap ?? 0,
        books: [],
      };
      grouped.set(key, entry);
    }
    if (entry.books.length < 12 && !entry.books.some((b) => b.book === row.book)) {
      entry.books.push({ book: row.book, postedOdds: row.posted });
    }
  }

  return Array.from(grouped.values()).slice(0, cap);
}

export interface BundleArtefactDigest {
  readonly fileName: string;
  readonly rows: number;
  readonly bytes: number;
  readonly sha256: string;
  readonly mtimeIso: string;
}

export function digestBundleArtefact(fileName: string): BundleArtefactDigest {
  const engineDir = resolveBundleEngineDir();
  const fullPath = resolve(engineDir, fileName);
  if (!existsSync(fullPath)) {
    return {
      fileName,
      rows: 0,
      bytes: 0,
      sha256: createHash("sha256").update("", "utf8").digest("hex"),
      mtimeIso: new Date(0).toISOString(),
    };
  }
  const rawBuf = readFileSync(fullPath);
  const sha256 = createHash("sha256").update(rawBuf).digest("hex");
  const mtimeIso = fileStalenessIso(fullPath);
  const lines = rawBuf
    .toString("utf8")
    .split(/\r?\n/)
    .filter((l) => l.trim().length > 0);

  let validRows = 0;
  if (fileName.endsWith(".jsonl")) {
    for (const ln of lines) {
      const parsed: unknown = JSON.parse(ln);
      if (parsed && typeof parsed === "object") validRows += 1;
    }
  } else if (fileName.endsWith(".csv")) {
    if (lines.length > 1) {
      const headerCols = parseSimpleCsvLine(lines[0] ?? "").length;
      for (let i = 1; i < lines.length; i++) {
        const cols = parseSimpleCsvLine(lines[i] ?? "");
        if (headerCols === 0 || cols.length >= Math.min(2, headerCols)) {
          validRows += 1;
        }
      }
    }
  } else {
    validRows = lines.length;
  }

  return {
    fileName,
    rows: validRows,
    bytes: rawBuf.byteLength,
    sha256,
    mtimeIso,
  };
}

export function countBundleArtefactRows(fileName: string): number {
  return digestBundleArtefact(fileName).rows;
}
