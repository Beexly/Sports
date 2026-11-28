/**
 * Public-by-design stateless pricing desk route (TASK-108 Step 3).
 * Zero DB reads/writes, zero paid pick exposure; abuse-bounded via clientIp rate limiting
 * (120/min GET with 60s CDN cache; 20/min POST), 50-row x 25-book input cap, 8x max
 * sidecar concurrency, 5s AbortController timeout, and strict 503 fail-closed liveness.
 */
import { createHash, timingSafeEqual } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { clientIp, consumeRateLimit } from "@/lib/api/rate-limit";
import {
  loadDefaultEdgeSlateInputs,
  normalizeIntelSport,
  type IntelSlateBookInput,
} from "@/lib/intel/bundle-data";

export const maxDuration = 30;

const MAX_EDGE_ROWS = 50;
const SIDECAR_TIMEOUT_MS = 5_000;
const MAX_CONCURRENT_QUOTES = 8;
const GET_CACHE_HEADER = "public, s-maxage=60, stale-while-revalidate=120";

function timingSafeMatches(presented: string, expected: string): boolean {
  const a = createHash("sha256").update(presented, "utf8").digest();
  const b = createHash("sha256").update(expected, "utf8").digest();
  return timingSafeEqual(a, b);
}

function verifyApiKey(req: NextRequest): { ok: true; authenticated: boolean } | { ok: false } {
  const headerKey = req.headers.get("x-api-key")?.trim() ?? null;
  const authHeader = req.headers.get("authorization");
  const bearerKey = authHeader?.match(/^Bearer\s+(.+)$/i)?.[1]?.trim() ?? null;
  const presented = headerKey || bearerKey;
  const requireKey = process.env["GSE_INTEL_REQUIRE_API_KEY"] === "true";
  const secrets = [
    process.env["GSE_INTEL_API_KEY"]?.trim(),
    process.env["CRON_SECRET"]?.trim(),
    process.env["CRON_SECRET_PREVIOUS"]?.trim(),
  ].filter((s): s is string => Boolean(s));

  if (!presented) {
    return requireKey ? { ok: false } : { ok: true, authenticated: false };
  }
  if (secrets.length === 0) {
    return { ok: false };
  }
  const matched = secrets.some((s) => timingSafeMatches(presented, s));
  return matched ? { ok: true, authenticated: true } : { ok: false };
}

type DevigMethod = "shin" | "power" | "multiplicative";

interface BookInputItem {
  book: string;
  postedOdds: number;
  line?: number | null;
  limitUsd?: number;
}

interface NormalizedEdgeRequestRow {
  sport: string;
  event: string;
  market: string;
  side: string;
  line: number | null;
  fairProb?: number;
  twoWayOdds?: [number, number];
  hold: number;
  moneyGap: number;
  moneyPct?: number;
  ticketPct?: number;
  devigMethod?: DevigMethod;
  probSe?: number;
  limitUsd?: number;
  books: BookInputItem[];
}

export interface BookEdgeVerdict {
  readonly book: string;
  readonly postedOdds: number;
  readonly line: number | null;
  readonly fairProb: number;
  readonly hold: number;
  readonly edge: number;
  readonly ev: number;
  readonly kelly: number;
  readonly verdict: "bet" | "pass" | "no_price";
}

class SidecarUnavailableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "SidecarUnavailableError";
  }
}

class InvalidQuoteInputError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "InvalidQuoteInputError";
  }
}

function resolveMlSidecarBaseUrl(): string | null {
  const raw = process.env["GSE_ML_SERVICE_URL"]?.trim();
  if (!raw) return null;
  return raw.replace(/\/+$/, "");
}

function validateAmericanOdds(value: unknown, field: string): number {
  if (
    typeof value !== "number" ||
    !Number.isInteger(value) ||
    (value > -100 && value < 100) ||
    Math.abs(value) > 100_000
  ) {
    throw new InvalidQuoteInputError(
      `${field} must be an integer American price in [-100000, -100] or [100, 100000]`,
    );
  }
  return value;
}

function parseOptionalDevigMethod(raw: unknown, field: string): DevigMethod | undefined {
  if (raw === undefined || raw === null) return undefined;
  const norm = String(raw).trim().toLowerCase();
  if (norm === "shin" || norm === "power" || norm === "multiplicative") {
    return norm;
  }
  throw new InvalidQuoteInputError(`${field} must be 'shin', 'power', or 'multiplicative'`);
}

function parseOptionalBoundedFloat(
  raw: unknown,
  field: string,
  min: number,
  max: number,
  strictPositive = false,
): number | undefined {
  if (raw === undefined || raw === null) return undefined;
  if (
    typeof raw !== "number" ||
    !Number.isFinite(raw) ||
    (strictPositive ? raw <= min : raw < min) ||
    raw > max
  ) {
    throw new InvalidQuoteInputError(`${field} must be finite within bounds`);
  }
  return raw;
}

function resolveNonConflictingAlias(
  record: Record<string, unknown>,
  keys: readonly string[],
  fieldLabel: string,
): unknown {
  let chosen: unknown = undefined;
  let chosenJson: string | null = null;
  for (const k of keys) {
    const val = record[k];
    if (val === undefined || val === null) continue;
    const serialized = JSON.stringify(val);
    if (chosenJson === null) {
      chosen = val;
      chosenJson = serialized;
    } else if (serialized !== chosenJson) {
      throw new InvalidQuoteInputError(`${fieldLabel} specifies conflicting alias values`);
    }
  }
  return chosen;
}

function parseRequestRows(payload: unknown): NormalizedEdgeRequestRow[] {
  if (!payload || typeof payload !== "object") {
    throw new InvalidQuoteInputError("JSON object body required");
  }
  const obj = payload as Record<string, unknown>;
  const rawRows = Array.isArray(obj["rows"]) ? obj["rows"] : [obj];
  if (rawRows.length === 0) {
    throw new InvalidQuoteInputError("At least one market row is required");
  }
  if (rawRows.length > MAX_EDGE_ROWS) {
    throw new InvalidQuoteInputError(`Batch exceeds max ${MAX_EDGE_ROWS} rows`);
  }

  return rawRows.map((item, idx) => {
    if (!item || typeof item !== "object") {
      throw new InvalidQuoteInputError(`Row ${idx} must be an object`);
    }
    const r = item as Record<string, unknown>;
    const sport = String(r["sport"] ?? obj["sport"] ?? "").trim();
    const market = String(r["market"] ?? "").trim();
    const side = String(r["side"] ?? "").trim();
    if (!sport || !market || !side) {
      throw new InvalidQuoteInputError(`Row ${idx} requires sport, market, and side`);
    }

    const fairRaw = resolveNonConflictingAlias(
      r,
      ["fairProb", "fair_prob", "fair"],
      `row[${idx}].fairProb`,
    );
    const twoWayRaw = resolveNonConflictingAlias(
      r,
      ["twoWayOdds", "two_way_odds", "two_way_prices"],
      `row[${idx}].twoWayOdds`,
    );
    let fairProb: number | undefined;
    let twoWayOdds: [number, number] | undefined;

    if (fairRaw !== undefined && fairRaw !== null && twoWayRaw !== undefined && twoWayRaw !== null) {
      throw new InvalidQuoteInputError(
        `Row ${idx} cannot specify both fairProb and twoWayOdds/two_way_prices`,
      );
    }

    if (fairRaw !== undefined && fairRaw !== null) {
      if (typeof fairRaw !== "number" || !Number.isFinite(fairRaw) || fairRaw <= 0 || fairRaw >= 1) {
        throw new InvalidQuoteInputError(`Row ${idx} fairProb must be in (0, 1)`);
      }
      fairProb = fairRaw;
    } else if (Array.isArray(twoWayRaw) && twoWayRaw.length === 2) {
      twoWayOdds = [
        validateAmericanOdds(twoWayRaw[0], `row[${idx}].twoWayOdds[0]`),
        validateAmericanOdds(twoWayRaw[1], `row[${idx}].twoWayOdds[1]`),
      ];
    } else {
      throw new InvalidQuoteInputError(`Row ${idx} requires fairProb or twoWayOdds`);
    }

    const devigMethod = parseOptionalDevigMethod(
      resolveNonConflictingAlias(r, ["devigMethod", "devig_method"], `row[${idx}].devigMethod`),
      `row[${idx}].devigMethod`,
    );
    const probSe = parseOptionalBoundedFloat(
      resolveNonConflictingAlias(r, ["probSe", "prob_se"], `row[${idx}].probSe`),
      `row[${idx}].probSe`,
      0,
      0.5,
    );
    const rowLimitUsd = parseOptionalBoundedFloat(
      resolveNonConflictingAlias(r, ["limitUsd", "limit_usd"], `row[${idx}].limitUsd`),
      `row[${idx}].limitUsd`,
      0,
      1_000_000,
      true,
    );

    const booksRaw = r["books"];
    if (!Array.isArray(booksRaw) || booksRaw.length === 0 || booksRaw.length > 25) {
      throw new InvalidQuoteInputError(`Row ${idx} requires 1..25 books entries`);
    }
    const books: BookInputItem[] = booksRaw.map((b, bIdx) => {
      if (!b || typeof b !== "object") {
        throw new InvalidQuoteInputError(`Row ${idx} book ${bIdx} must be an object`);
      }
      const bo = b as Record<string, unknown>;
      const bookName = String(bo["book"] ?? "").trim();
      if (!bookName) {
        throw new InvalidQuoteInputError(`Row ${idx} book ${bIdx} requires book name`);
      }
      const postedOdds = validateAmericanOdds(
        resolveNonConflictingAlias(
          bo,
          ["postedOdds", "posted_odds", "book_price", "price"],
          `row[${idx}].books[${bIdx}].postedOdds`,
        ),
        `row[${idx}].books[${bIdx}].postedOdds`,
      );
      const lineVal =
        typeof bo["line"] === "number" && Number.isFinite(bo["line"]) ? bo["line"] : null;
      const bookLimitUsd = parseOptionalBoundedFloat(
        resolveNonConflictingAlias(
          bo,
          ["limitUsd", "limit_usd"],
          `row[${idx}].books[${bIdx}].limitUsd`,
        ),
        `row[${idx}].books[${bIdx}].limitUsd`,
        0,
        1_000_000,
        true,
      );
      return {
        book: bookName,
        postedOdds,
        line: lineVal,
        ...(bookLimitUsd !== undefined ? { limitUsd: bookLimitUsd } : {}),
      };
    });

    const hold = parseOptionalBoundedFloat(r["hold"], `row[${idx}].hold`, 0, 0.3) ?? 0.05;

    const moneyPct = parseOptionalBoundedFloat(
      resolveNonConflictingAlias(r, ["moneyPct", "money_pct"], `row[${idx}].moneyPct`),
      `row[${idx}].moneyPct`,
      0,
      100,
    );
    const ticketPct = parseOptionalBoundedFloat(
      resolveNonConflictingAlias(r, ["ticketPct", "ticket_pct"], `row[${idx}].ticketPct`),
      `row[${idx}].ticketPct`,
      0,
      100,
    );
    if ((moneyPct !== undefined) !== (ticketPct !== undefined)) {
      throw new InvalidQuoteInputError(
        `Row ${idx} must provide both money_pct and ticket_pct when specifying split shares`,
      );
    }

    const moneyGapRaw = resolveNonConflictingAlias(
      r,
      ["moneyGap", "money_gap"],
      `row[${idx}].moneyGap`,
    );
    let moneyGap = 0;
    if (moneyGapRaw !== undefined && moneyGapRaw !== null) {
      if (typeof moneyGapRaw !== "number" || !Number.isFinite(moneyGapRaw) || Math.abs(moneyGapRaw) > 100) {
        throw new InvalidQuoteInputError(`Row ${idx} moneyGap must be finite within [-100, 100]`);
      }
      if (
        moneyPct !== undefined &&
        ticketPct !== undefined &&
        Math.abs(moneyPct - ticketPct - moneyGapRaw) > 1e-6
      ) {
        throw new InvalidQuoteInputError(
          `Row ${idx} conflicting money_pct - ticket_pct vs moneyGap`,
        );
      }
      moneyGap = moneyGapRaw;
    } else if (moneyPct !== undefined && ticketPct !== undefined) {
      moneyGap = moneyPct - ticketPct;
    }

    return {
      sport: sport.toUpperCase(),
      event: String(r["event"] ?? `${sport.toUpperCase()} ${market}`).trim(),
      market,
      side,
      line: typeof r["line"] === "number" && Number.isFinite(r["line"]) ? r["line"] : null,
      ...(fairProb !== undefined ? { fairProb } : {}),
      ...(twoWayOdds !== undefined ? { twoWayOdds } : {}),
      ...(devigMethod !== undefined ? { devigMethod } : {}),
      ...(probSe !== undefined ? { probSe } : {}),
      ...(rowLimitUsd !== undefined ? { limitUsd: rowLimitUsd } : {}),
      ...(moneyPct !== undefined ? { moneyPct } : {}),
      ...(ticketPct !== undefined ? { ticketPct } : {}),
      hold,
      moneyGap,
      books,
    };
  });
}

async function postSidecarQuoteWithTimeout(
  url: string,
  payload: Record<string, unknown>,
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => {
    controller.abort(new Error(`pricing sidecar timed out after ${SIDECAR_TIMEOUT_MS}ms`));
  }, SIDECAR_TIMEOUT_MS);
  try {
    return await fetch(url, {
      method: "POST",
      headers: { "content-type": "application/json", accept: "application/json" },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });
  } finally {
    clearTimeout(timeoutId);
  }
}

async function probeSidecarAliveOrFailClosed(sidecarBaseUrl: string): Promise<void> {
  let res: Response;
  try {
    res = await postSidecarQuoteWithTimeout(`${sidecarBaseUrl}/price/quote`, {
      fair: 0.5,
      book_price: -110,
      hold: 0.05,
    });
  } catch (err) {
    throw new SidecarUnavailableError(
      err instanceof Error ? err.message : "pricing sidecar unreachable",
    );
  }
  if (!res.ok) {
    throw new SidecarUnavailableError(`pricing sidecar HTTP ${res.status}`);
  }
}

interface SidecarQuoteBody {
  fair?: number;
  fair_prob?: number;
  hold?: number;
  edge?: number | null;
  ev?: number | null;
  kelly_fraction?: number | null;
  kelly?: number | null;
  verdict?: "bet" | "pass" | "no_price";
}

async function quoteBookViaSidecar(
  sidecarBaseUrl: string,
  row: NormalizedEdgeRequestRow,
  bookEntry: BookInputItem,
): Promise<BookEdgeVerdict> {
  const endpoint = `${sidecarBaseUrl}/price/quote`;
  const resolvedLimitUsd = bookEntry.limitUsd ?? row.limitUsd;
  const splitPayload =
    row.moneyPct !== undefined && row.ticketPct !== undefined
      ? { money_pct: row.moneyPct, ticket_pct: row.ticketPct }
      : row.moneyGap !== 0
        ? {
            money_pct: 50 + row.moneyGap / 2,
            ticket_pct: 50 - row.moneyGap / 2,
          }
        : {};
  const canonicalPayload: Record<string, unknown> = {
    ...(row.fairProb !== undefined ? { fair: row.fairProb } : {}),
    ...(row.twoWayOdds !== undefined ? { two_way_prices: row.twoWayOdds } : {}),
    book_price: bookEntry.postedOdds,
    hold: row.hold,
    ...(row.devigMethod !== undefined ? { devig_method: row.devigMethod } : {}),
    ...(row.probSe !== undefined ? { prob_se: row.probSe } : {}),
    ...(resolvedLimitUsd !== undefined ? { limit_usd: resolvedLimitUsd } : {}),
    ...splitPayload,
  };

  let res: Response;
  try {
    res = await postSidecarQuoteWithTimeout(endpoint, canonicalPayload);
  } catch (err) {
    throw new SidecarUnavailableError(
      err instanceof Error ? err.message : "pricing sidecar unreachable",
    );
  }

  if (res.status === 422 || res.status === 400) {
    const detail = await res.text().catch(() => "invalid quote parameters");
    throw new InvalidQuoteInputError(detail);
  }
  if (!res.ok) {
    throw new SidecarUnavailableError(`pricing sidecar HTTP ${res.status}`);
  }

  const body = (await res.json().catch(() => null)) as SidecarQuoteBody | null;

  if (
    !body ||
    typeof body.edge !== "number" ||
    typeof body.ev !== "number" ||
    typeof body.verdict !== "string"
  ) {
    throw new SidecarUnavailableError("pricing sidecar returned incomplete quote payload");
  }

  const resolvedFair =
    typeof body.fair === "number"
      ? body.fair
      : typeof body.fair_prob === "number"
        ? body.fair_prob
        : (row.fairProb ?? 0.5);
  const resolvedKelly =
    typeof body.kelly_fraction === "number"
      ? body.kelly_fraction
      : typeof body.kelly === "number"
        ? body.kelly
        : 0;

  return {
    book: bookEntry.book,
    postedOdds: bookEntry.postedOdds,
    line: bookEntry.line ?? row.line,
    fairProb: resolvedFair,
    hold: typeof body.hold === "number" ? body.hold : row.hold,
    edge: body.edge,
    ev: body.ev,
    kelly: resolvedKelly,
    verdict: body.verdict,
  };
}

async function mapWithBoundedConcurrency<T, R>(
  items: readonly T[],
  limit: number,
  worker: (item: T, index: number) => Promise<R>,
): Promise<R[]> {
  const results = new Array<R>(items.length);
  let nextIndex = 0;
  const runners = Array.from({ length: Math.min(limit, items.length) }, async () => {
    while (nextIndex < items.length) {
      const idx = nextIndex++;
      const current = items[idx];
      if (current !== undefined) {
        results[idx] = await worker(current, idx);
      }
    }
  });
  await Promise.all(runners);
  return results;
}

async function priceRowsOrFailClosed(rows: readonly NormalizedEdgeRequestRow[]) {
  const sidecarBaseUrl = resolveMlSidecarBaseUrl();
  if (!sidecarBaseUrl) {
    throw new SidecarUnavailableError("GSE_ML_SERVICE_URL is not configured");
  }

  const cappedRows = rows.slice(0, MAX_EDGE_ROWS);
  const tasks: { rowIdx: number; bookIdx: number; row: NormalizedEdgeRequestRow; book: BookInputItem }[] = [];
  for (let rIdx = 0; rIdx < cappedRows.length; rIdx++) {
    const row = cappedRows[rIdx]!;
    for (let bIdx = 0; bIdx < row.books.length; bIdx++) {
      tasks.push({ rowIdx: rIdx, bookIdx: bIdx, row, book: row.books[bIdx]! });
    }
  }

  if (tasks.length === 0) {
    await probeSidecarAliveOrFailClosed(sidecarBaseUrl);
    return [];
  }

  const verdicts = await mapWithBoundedConcurrency(tasks, MAX_CONCURRENT_QUOTES, async (t) =>
    quoteBookViaSidecar(sidecarBaseUrl, t.row, t.book),
  );

  const byRow: BookEdgeVerdict[][] = cappedRows.map((r) => new Array<BookEdgeVerdict>(r.books.length));
  for (let i = 0; i < tasks.length; i++) {
    const t = tasks[i]!;
    byRow[t.rowIdx]![t.bookIdx] = verdicts[i]!;
  }

  return cappedRows.map((row, idx) => {
    const books = byRow[idx] ?? [];
    return {
      sport: row.sport,
      event: row.event,
      market: row.market,
      side: row.side,
      line: row.line,
      fairProb: books[0]?.fairProb ?? row.fairProb ?? null,
      hold: row.hold,
      books,
    };
  });
}

function toNormalizedFromSlate(inputs: readonly IntelSlateBookInput[]): NormalizedEdgeRequestRow[] {
  return inputs.slice(0, MAX_EDGE_ROWS).map((r) => ({
    sport: r.sport,
    event: r.event,
    market: r.market,
    side: r.side,
    line: r.line,
    fairProb: r.fairProb,
    hold: r.hold,
    moneyGap: r.moneyGap,
    books: r.books.map((b) => ({ book: b.book, postedOdds: b.postedOdds, line: r.line })),
  }));
}

export async function GET(req: NextRequest): Promise<NextResponse> {
  const apiKeyAuth = verifyApiKey(req);
  if (!apiKeyAuth.ok) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Intel API"',
          "Cache-Control": "no-store",
        },
      },
    );
  }
  if (!apiKeyAuth.authenticated) {
    const rl = consumeRateLimit("api:intel:edge:get", clientIp(req), 120, 60_000);
    if (!rl.ok) {
      return NextResponse.json(
        { error: "rate_limited" },
        {
          status: 429,
          headers: { "Retry-After": String(rl.retryAfterSec), "Cache-Control": "no-store" },
        },
      );
    }
  }

  const sportRaw = req.nextUrl.searchParams.get("sport") ?? "all";
  const sport = normalizeIntelSport(sportRaw);
  if (!sport) {
    return NextResponse.json({ error: `Unsupported sport "${sportRaw}"` }, { status: 400 });
  }
  const limitParam = Number(req.nextUrl.searchParams.get("limit") ?? "25");
  const limit = Number.isFinite(limitParam)
    ? Math.max(1, Math.min(MAX_EDGE_ROWS, Math.floor(limitParam)))
    : 25;

  const isPrivateAuthRead =
    apiKeyAuth.authenticated || process.env["GSE_INTEL_REQUIRE_API_KEY"] === "true";
  const slateInputs = loadDefaultEdgeSlateInputs(sport, limit);
  try {
    const priced = await priceRowsOrFailClosed(toNormalizedFromSlate(slateInputs));
    return NextResponse.json(
      {
        sport: sport.toUpperCase(),
        count: priced.length,
        maxRows: MAX_EDGE_ROWS,
        cachedSeconds: isPrivateAuthRead ? 0 : 60,
        rows: priced,
      },
      {
        status: 200,
        headers: {
          "Cache-Control": isPrivateAuthRead ? "private, no-store" : GET_CACHE_HEADER,
          Vary: "Authorization, x-api-key",
        },
      },
    );
  } catch (err) {
    if (err instanceof SidecarUnavailableError) {
      return NextResponse.json(
        { error: "pricing_sidecar_unavailable", detail: "ML pricing sidecar unavailable" },
        { status: 503, headers: { "Cache-Control": "no-store" } },
      );
    }
    return NextResponse.json(
      { error: "invalid_request" },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }
}

export async function POST(req: NextRequest): Promise<NextResponse> {
  const apiKeyAuth = verifyApiKey(req);
  if (!apiKeyAuth.ok) {
    return NextResponse.json(
      { error: "unauthorized" },
      {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Bearer realm="GSE Intel API"',
          "Cache-Control": "no-store",
        },
      },
    );
  }
  if (!apiKeyAuth.authenticated) {
    const rl = consumeRateLimit("api:intel:edge:post", clientIp(req), 20, 60_000);
    if (!rl.ok) {
      return NextResponse.json(
        { error: "rate_limited" },
        {
          status: 429,
          headers: { "Retry-After": String(rl.retryAfterSec), "Cache-Control": "no-store" },
        },
      );
    }
  }

  let payload: unknown;
  try {
    payload = await req.json();
  } catch {
    return NextResponse.json(
      { error: "invalid_json" },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }

  let rows: NormalizedEdgeRequestRow[];
  try {
    rows = parseRequestRows(payload);
  } catch (err) {
    const message = err instanceof InvalidQuoteInputError ? err.message : "invalid request";
    return NextResponse.json(
      { error: "invalid_request", detail: message },
      { status: 400, headers: { "Cache-Control": "no-store" } },
    );
  }

  try {
    const priced = await priceRowsOrFailClosed(rows);
    return NextResponse.json(
      {
        count: priced.length,
        maxRows: MAX_EDGE_ROWS,
        cachedSeconds: 0,
        rows: priced,
      },
      {
        status: 200,
        headers: { "Cache-Control": "no-store" },
      },
    );
  } catch (err) {
    if (err instanceof InvalidQuoteInputError) {
      return NextResponse.json(
        { error: "invalid_request", detail: err.message },
        { status: 422, headers: { "Cache-Control": "no-store" } },
      );
    }
    return NextResponse.json(
      { error: "pricing_sidecar_unavailable", detail: "ML pricing sidecar unavailable" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}
