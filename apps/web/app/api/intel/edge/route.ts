import { NextRequest, NextResponse } from "next/server";
import {
  loadDefaultEdgeSlateInputs,
  normalizeIntelSport,
  type IntelSlateBookInput,
} from "@/lib/intel/bundle-data";

export const maxDuration = 30;

const MAX_EDGE_ROWS = 50;
const SIDECAR_TIMEOUT_MS = 5_000;
const CACHE_HEADER = "public, s-maxage=60, stale-while-revalidate=120";

interface BookInputItem {
  book: string;
  postedOdds: number;
  line?: number | null;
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
  if (typeof value !== "number" || !Number.isInteger(value) || (value > -100 && value < 100)) {
    throw new InvalidQuoteInputError(
      `${field} must be an integer American price <= -100 or >= +100`,
    );
  }
  return value;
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

    const fairRaw = r["fairProb"] ?? r["fair_prob"] ?? r["fair"];
    const twoWayRaw = r["twoWayOdds"] ?? r["two_way_odds"];
    let fairProb: number | undefined;
    let twoWayOdds: [number, number] | undefined;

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
        bo["postedOdds"] ?? bo["posted_odds"] ?? bo["price"],
        `row[${idx}].books[${bIdx}].postedOdds`,
      );
      const lineVal =
        typeof bo["line"] === "number" && Number.isFinite(bo["line"]) ? bo["line"] : null;
      return { book: bookName, postedOdds, line: lineVal };
    });

    const hold =
      typeof r["hold"] === "number" && Number.isFinite(r["hold"]) && r["hold"] >= 0 && r["hold"] <= 0.3
        ? r["hold"]
        : 0.05;
    const moneyGap =
      typeof r["moneyGap"] === "number" && Number.isFinite(r["moneyGap"]) ? r["moneyGap"] : 0;

    return {
      sport: sport.toUpperCase(),
      event: String(r["event"] ?? `${sport.toUpperCase()} ${market}`).trim(),
      market,
      side,
      line: typeof r["line"] === "number" && Number.isFinite(r["line"]) ? r["line"] : null,
      ...(fairProb !== undefined ? { fairProb } : {}),
      ...(twoWayOdds !== undefined ? { twoWayOdds } : {}),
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
  let timeoutId: ReturnType<typeof setTimeout> | undefined;
  try {
    const timeoutPromise = new Promise<never>((_, reject) => {
      timeoutId = setTimeout(
        () => reject(new Error(`pricing sidecar timed out after ${SIDECAR_TIMEOUT_MS}ms`)),
        SIDECAR_TIMEOUT_MS,
      );
    });
    return await Promise.race([
      fetch(url, {
        method: "POST",
        headers: { "content-type": "application/json", accept: "application/json" },
        body: JSON.stringify(payload),
      }),
      timeoutPromise,
    ]);
  } finally {
    if (timeoutId !== undefined) clearTimeout(timeoutId);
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
  // Canonical Beexly/gse-ml-service#1 (`PriceQuoteRequest`, ConfigDict(extra="forbid")) wire contract
  const canonicalPayload: Record<string, unknown> = {
    ...(row.fairProb !== undefined ? { fair: row.fairProb } : {}),
    ...(row.twoWayOdds !== undefined ? { two_way_prices: row.twoWayOdds } : {}),
    book_price: bookEntry.postedOdds,
    hold: row.hold,
    ...(row.moneyGap !== 0
      ? {
          money_pct: Math.min(100, Math.max(0, 50 + row.moneyGap / 2)),
          ticket_pct: Math.min(100, Math.max(0, 50 - row.moneyGap / 2)),
        }
      : {}),
  };

  let res: Response;
  try {
    res = await postSidecarQuoteWithTimeout(endpoint, canonicalPayload);
  } catch (err) {
    throw new SidecarUnavailableError(
      err instanceof Error ? err.message : "pricing sidecar unreachable",
    );
  }

  let body: SidecarQuoteBody | null = null;
  if (res.ok) {
    body = (await res.json().catch(() => null)) as SidecarQuoteBody | null;
  }

  // Fallback for legacy sidecar schema (`fair_prob` / `posted_odds`) when canonical fields are unparsed
  if (
    res.status === 422 ||
    (res.ok && (!body || typeof body.edge !== "number" || typeof body.ev !== "number"))
  ) {
    const legacyPayload: Record<string, unknown> = {
      ...(row.fairProb !== undefined ? { fair_prob: row.fairProb } : {}),
      ...(row.twoWayOdds !== undefined ? { two_way_odds: row.twoWayOdds } : {}),
      posted_odds: bookEntry.postedOdds,
      hold: row.hold,
      money_gap: row.moneyGap,
    };
    let fallbackRes: Response;
    try {
      fallbackRes = await postSidecarQuoteWithTimeout(endpoint, legacyPayload);
    } catch (err) {
      throw new SidecarUnavailableError(
        err instanceof Error ? err.message : "pricing sidecar unreachable",
      );
    }
    if (fallbackRes.status === 422 || fallbackRes.status === 400) {
      const detail = await fallbackRes.text().catch(() => "invalid quote parameters");
      throw new InvalidQuoteInputError(detail);
    }
    if (!fallbackRes.ok) {
      throw new SidecarUnavailableError(`pricing sidecar HTTP ${fallbackRes.status}`);
    }
    body = (await fallbackRes.json().catch(() => null)) as SidecarQuoteBody | null;
  } else if (res.status === 400) {
    const detail = await res.text().catch(() => "invalid quote parameters");
    throw new InvalidQuoteInputError(detail);
  } else if (!res.ok) {
    throw new SidecarUnavailableError(`pricing sidecar HTTP ${res.status}`);
  }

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

async function priceRowsOrFailClosed(rows: readonly NormalizedEdgeRequestRow[]) {
  const sidecarBaseUrl = resolveMlSidecarBaseUrl();
  if (!sidecarBaseUrl) {
    throw new SidecarUnavailableError("GSE_ML_SERVICE_URL is not configured");
  }

  const results = [];
  for (const row of rows.slice(0, MAX_EDGE_ROWS)) {
    const books: BookEdgeVerdict[] = [];
    for (const b of row.books) {
      books.push(await quoteBookViaSidecar(sidecarBaseUrl, row, b));
    }
    results.push({
      sport: row.sport,
      event: row.event,
      market: row.market,
      side: row.side,
      line: row.line,
      fairProb: books[0]?.fairProb ?? row.fairProb ?? null,
      hold: row.hold,
      books,
    });
  }
  return results;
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
    moneyGap: 0,
    books: r.books.map((b) => ({ book: b.book, postedOdds: b.postedOdds, line: r.line })),
  }));
}

export async function GET(req: NextRequest): Promise<NextResponse> {
  const sportRaw = req.nextUrl.searchParams.get("sport") ?? "all";
  const sport = normalizeIntelSport(sportRaw);
  if (!sport) {
    return NextResponse.json({ error: `Unsupported sport "${sportRaw}"` }, { status: 400 });
  }
  const limitParam = Number(req.nextUrl.searchParams.get("limit") ?? "25");
  const limit = Number.isFinite(limitParam)
    ? Math.max(1, Math.min(MAX_EDGE_ROWS, Math.floor(limitParam)))
    : 25;

  const slateInputs = loadDefaultEdgeSlateInputs(sport, limit);
  try {
    const priced = await priceRowsOrFailClosed(toNormalizedFromSlate(slateInputs));
    return NextResponse.json(
      {
        sport: sport.toUpperCase(),
        count: priced.length,
        maxRows: MAX_EDGE_ROWS,
        cachedSeconds: 60,
        rows: priced,
      },
      {
        status: 200,
        headers: { "Cache-Control": CACHE_HEADER },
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
        cachedSeconds: 60,
        rows: priced,
      },
      {
        status: 200,
        headers: { "Cache-Control": CACHE_HEADER },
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
