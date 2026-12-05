/**
 * Injury-report ingestion (nflverse `injuries` → Injury).
 *
 * Weekly injury/practice report status per player. Clearance-gated and
 * rights/freshness-stamped. Idempotent per season (the season's rows are
 * replaced on each run). Carries the gsis id so a later crosswalk can link to
 * the Player table; `playerId` is left null for now.
 *
 * NOTE: nflverse injuries are the lagged weekly *report*, not a live inactives
 * feed. They are facts as published; nothing here is a forecast.
 */
import { fetchNflverse, type NflverseDatasetKey } from "@sports/data-ingestion";
import { db } from "@sports/db";
import {
  evaluateChangeHashGate,
  PrismaChangeHashStore,
  type ChangeHashStore,
} from "@sports/ingestion-pipeline";
import { nflverseIngestionGate } from "@/lib/ingestion/nflverse-gate";

type CsvRow = Readonly<Record<string, string>>;
type TableFetcher = (key: NflverseDatasetKey, season: number, variant?: string) => Promise<{ records: readonly CsvRow[] }>;

// Keep Postgres bound-parameter count well under its limit (same pattern and
// value as historical-games.ts and depth-charts.ts). A full-season report
// accumulates across every team and week, so batch defensively rather than
// wait for it to actually exceed the limit in production.
const CREATE_CHUNK = 2000;

export interface InjuryIngestResult {
  readonly status: "ok" | "clearance-denied" | "source-error";
  readonly season: number;
  readonly rowsWritten: number;
  readonly skippedUnchanged?: boolean;
  readonly blocks?: readonly string[];
  readonly error?: string;
}

function int(value: string | undefined): number | null {
  if (value === undefined || value === "") return null;
  const n = Number(value);
  return Number.isFinite(n) ? Math.round(n) : null;
}

export async function ingestInjuries(
  season: number,
  options: { now?: Date; fetcher?: TableFetcher; changeHashStore?: ChangeHashStore } = {},
): Promise<InjuryIngestResult> {
  const now = options.now ?? new Date();
  const fetchTable: TableFetcher = options.fetcher ?? fetchNflverse;

  const gate = nflverseIngestionGate(now);
  if (!gate.ok) return { status: "clearance-denied", season, rowsWritten: 0, blocks: gate.blocks };

  let rows: readonly CsvRow[];
  try {
    rows = (await fetchTable("injuries", season)).records;
  } catch (error) {
    return { status: "source-error", season, rowsWritten: 0, error: error instanceof Error ? error.message : "fetch failed" };
  }

  const validRows = rows.filter((r) => Boolean(r["full_name"]));
  if (validRows.length === 0) {
    return { status: "source-error", season, rowsWritten: 0, error: "upstream returned no rows; existing data preserved" };
  }

  const changeStore = options.changeHashStore ?? new PrismaChangeHashStore();
  const hashGate = await evaluateChangeHashGate({
    source: "nflverse_injuries",
    entityId: String(season),
    rawPayload: validRows,
    sliceExtractor: (r) => r,
    store: changeStore,
    now,
    deferCursorCommit: true,
  });
  if (!hashGate.dbWriteRequired) {
    return { status: "ok", season, rowsWritten: 0, skippedUnchanged: true };
  }

  // Resolve playerId from the gsis-keyed Player table (players are ingested
  // first). Stub DB returns no players -> playerId stays null.
  const playerRows = await db.player.findMany({ select: { id: true, gsisId: true } });
  const idByGsis = new Map((Array.isArray(playerRows) ? playerRows : []).map((p) => [p.gsisId, p.id]));

  const data = [];
  for (const r of validRows) {
    const playerName = r["full_name"]!;
    const gsisId = r["gsis_id"] ?? null;
    data.push({
      playerId: gsisId ? idByGsis.get(gsisId) ?? null : null,
      gsisId,
      playerName,
      season: int(r["season"]) ?? season,
      week: int(r["week"]) ?? 0,
      team: r["team"] ?? null,
      position: r["position"] ?? null,
      reportStatus: r["report_status"] ?? null,
      practiceStatus: r["practice_status"] ?? null,
      primaryInjury: r["report_primary_injury"] ?? r["practice_primary_injury"] ?? null,
      sourceId: "nflverse",
      rightsSnapshot: gate.rightsSnapshot,
      fetchedAt: now,
    });
  }

  // One atomic transaction covering the delete and every insert batch: a
  // createMany failure partway through must not leave the season's rows
  // erased with only some of the replacement written.
  const chunks: (typeof data)[] = [];
  for (let i = 0; i < data.length; i += CREATE_CHUNK) chunks.push(data.slice(i, i + CREATE_CHUNK));
  const [, ...createdChunks] = await db.$transaction([
    db.injury.deleteMany({ where: { season } }),
    ...chunks.map((c) => db.injury.createMany({ data: c })),
  ]);
  const rowsWritten = createdChunks.reduce((sum, c) => sum + c.count, 0);
  await hashGate.commitCursor();

  return { status: "ok", season, rowsWritten };
}
