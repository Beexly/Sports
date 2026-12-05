import { createHash } from "node:crypto";
import { mkdir, readFile, rename, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { db, type Prisma } from "@sports/db";

export type ChangeHashTier =
  | "TIER_0_IDENTICAL"
  | "TIER_1_STRUCTURED_DIFF"
  | "TIER_2_MATERIAL_CHANGE";

export interface ChangeHashDiff {
  readonly path: string;
  readonly before: unknown;
  readonly after: unknown;
}

export interface ChangeHashCursorRecord {
  readonly source: string;
  readonly entityId: string;
  readonly etag?: string | null;
  readonly lastModified?: string | null;
  readonly rawSha256: string;
  readonly sliceSha256?: string | null;
  readonly lastMaterialSha256?: string | null;
  readonly lastSliceJson?: unknown;
  readonly lastTier: ChangeHashTier;
  readonly hitCount: number;
  readonly checkedAt: Date;
}

export interface ChangeHashStore {
  get(source: string, entityId: string): Promise<ChangeHashCursorRecord | null>;
  set(record: ChangeHashCursorRecord): Promise<void>;
}

export function isInNeonSleepWindow(now: Date = new Date()): boolean {
  const utcMinutes = now.getUTCHours() * 60 + now.getUTCMinutes();
  // Neon sleep window: 08:30-12:30 UTC (510..749 minutes)
  return utcMinutes >= 510 && utcMinutes < 750;
}

export function stableStringify(value: unknown): string {
  if (value === undefined) return "null";
  return JSON.stringify(value, (_key, nested) => {
    if (nested instanceof Date) {
      return nested.toISOString();
    }
    if (!nested || typeof nested !== "object" || Array.isArray(nested)) {
      return nested;
    }
    return Object.keys(nested as Record<string, unknown>)
      .sort()
      .reduce<Record<string, unknown>>((acc, key) => {
        const val = (nested as Record<string, unknown>)[key];
        if (val !== undefined) {
          acc[key] = val;
        }
        return acc;
      }, {});
  });
}

export function sha256Hex(input: string | Buffer): string {
  return createHash("sha256").update(input).digest("hex");
}

function cursorKey(source: string, entityId: string): string {
  return `${source}::${entityId}`;
}

export class InMemoryChangeHashStore implements ChangeHashStore {
  private readonly records = new Map<string, ChangeHashCursorRecord>();

  async get(source: string, entityId: string): Promise<ChangeHashCursorRecord | null> {
    return this.records.get(cursorKey(source, entityId)) ?? null;
  }

  async set(record: ChangeHashCursorRecord): Promise<void> {
    this.records.set(cursorKey(record.source, record.entityId), record);
  }

  clear(): void {
    this.records.clear();
  }

  get size(): number {
    return this.records.size;
  }
}

interface SerializedCursorRecord {
  source: string;
  entityId: string;
  etag?: string | null;
  lastModified?: string | null;
  rawSha256: string;
  sliceSha256?: string | null;
  lastMaterialSha256?: string | null;
  lastSliceJson?: unknown;
  lastTier: ChangeHashTier;
  hitCount: number;
  checkedAt: string;
}

export class FileChangeHashStore implements ChangeHashStore {
  private readonly filePath: string;
  private cache: Map<string, ChangeHashCursorRecord> | null = null;

  constructor(filePath: string) {
    this.filePath = filePath;
  }

  private async load(): Promise<Map<string, ChangeHashCursorRecord>> {
    if (this.cache) return this.cache;
    const map = new Map<string, ChangeHashCursorRecord>();
    try {
      const text = await readFile(this.filePath, "utf8"); // nosemgrep
      const parsed = JSON.parse(text) as Record<string, SerializedCursorRecord>;
      if (parsed && typeof parsed === "object") {
        for (const [k, v] of Object.entries(parsed)) {
          if (!v || typeof v !== "object") continue;
          map.set(k, {
            ...v,
            checkedAt: new Date(v.checkedAt),
          });
        }
      }
    } catch {
      // Missing or uninitialized file starts empty
    }
    this.cache = map;
    return map;
  }

  private async flush(map: Map<string, ChangeHashCursorRecord>): Promise<void> {
    const out: Record<string, SerializedCursorRecord> = {};
    for (const [k, v] of map.entries()) {
      out[k] = {
        ...v,
        checkedAt: v.checkedAt.toISOString(),
      };
    }
    await mkdir(dirname(this.filePath), { recursive: true });
    const tmpPath = `${this.filePath}.tmp.${process.pid}`;
    await writeFile(tmpPath, JSON.stringify(out, null, 2) + "\n", "utf8");
    await rename(tmpPath, this.filePath);
  }

  async get(source: string, entityId: string): Promise<ChangeHashCursorRecord | null> {
    const map = await this.load();
    return map.get(cursorKey(source, entityId)) ?? null;
  }

  async set(record: ChangeHashCursorRecord): Promise<void> {
    const map = await this.load();
    map.set(cursorKey(record.source, record.entityId), record);
    await this.flush(map);
  }
}

export interface SourceIngestCursorDelegate {
  findUnique(args: {
    where: { source_entityId: { source: string; entityId: string } };
  }): Promise<{
    source: string;
    entityId: string;
    etag: string | null;
    lastModified: string | null;
    rawSha256: string;
    sliceSha256: string | null;
    lastMaterialSha256: string | null;
    lastSliceJson: unknown;
    lastTier: string;
    hitCount: number;
    checkedAt: Date;
  } | null>;
  upsert(args: {
    where: { source_entityId: { source: string; entityId: string } };
    create: {
      source: string;
      entityId: string;
      etag: string | null;
      lastModified: string | null;
      rawSha256: string;
      sliceSha256: string | null;
      lastMaterialSha256: string | null;
      lastSliceJson: Prisma.InputJsonValue;
      lastTier: string;
      hitCount: number;
      checkedAt: Date;
    };
    update: {
      etag: string | null;
      lastModified: string | null;
      rawSha256: string;
      sliceSha256: string | null;
      lastMaterialSha256: string | null;
      lastSliceJson: Prisma.InputJsonValue;
      lastTier: string;
      hitCount: number;
      checkedAt: Date;
    };
  }): Promise<unknown>;
}

export interface PrismaChangeHashStoreOptions {
  readonly dbClient?: { readonly sourceIngestCursor?: SourceIngestCursorDelegate };
  readonly now?: () => Date;
  readonly respectNeonSleepWindow?: boolean;
  readonly forceEnableWhenStub?: boolean;
  readonly persistTier0Hits?: boolean;
}

function isStubDbEnvironment(env: Record<string, string | undefined> = process.env): boolean {
  if (env["FORCE_REAL_PRISMA"] === "true") return false;
  const url = (env["DATABASE_URL"] ?? env["POSTGRES_PRISMA_URL"] ?? "").trim();
  if (!url) return true;
  if (url.startsWith("changeme")) return true;
  if (url.includes("dummy:dummy")) return true;
  if (url.includes("placeholder:placeholder")) return true;
  if (url === "stub" || url === "none") return true;
  return false;
}

export class PrismaChangeHashStore implements ChangeHashStore {
  private readonly dbClient: { readonly sourceIngestCursor?: SourceIngestCursorDelegate };
  private readonly nowFn: () => Date;
  private readonly respectSleep: boolean;
  private readonly forceEnableWhenStub: boolean;
  private readonly persistTier0Hits: boolean;
  private readonly hasExplicitClient: boolean;

  constructor(options: PrismaChangeHashStoreOptions = {}) {
    this.hasExplicitClient = options.dbClient !== undefined;
    this.dbClient = (options.dbClient ?? db) as {
      readonly sourceIngestCursor?: SourceIngestCursorDelegate;
    };
    this.nowFn = options.now ?? (() => new Date());
    this.respectSleep = options.respectNeonSleepWindow ?? true;
    this.forceEnableWhenStub = options.forceEnableWhenStub ?? false;
    this.persistTier0Hits = options.persistTier0Hits ?? false;
  }

  private canUseDb(): boolean {
    if (this.respectSleep && isInNeonSleepWindow(this.nowFn())) {
      return false;
    }
    if (!this.hasExplicitClient) {
      if (!this.forceEnableWhenStub && this.dbClient === (db as unknown) && isStubDbEnvironment()) {
        return false;
      }
      const maybeConnect = (this.dbClient as Record<string, unknown> | undefined)?.["$connect"];
      if (typeof maybeConnect !== "function") {
        return false;
      }
    }
    const delegate = this.dbClient?.sourceIngestCursor;
    return Boolean(
      delegate &&
        typeof delegate.findUnique === "function" &&
        typeof delegate.upsert === "function",
    );
  }

  async get(source: string, entityId: string): Promise<ChangeHashCursorRecord | null> {
    if (!this.canUseDb()) return null;
    try {
      const row = await this.dbClient.sourceIngestCursor!.findUnique({
        where: { source_entityId: { source, entityId } },
      });
      if (!row) return null;
      const tier: ChangeHashTier =
        row.lastTier === "TIER_0_IDENTICAL" ||
        row.lastTier === "TIER_1_STRUCTURED_DIFF" ||
        row.lastTier === "TIER_2_MATERIAL_CHANGE"
          ? row.lastTier
          : "TIER_0_IDENTICAL";
      return {
        source: row.source,
        entityId: row.entityId,
        etag: row.etag,
        lastModified: row.lastModified,
        rawSha256: row.rawSha256,
        sliceSha256: row.sliceSha256,
        lastMaterialSha256: row.lastMaterialSha256,
        lastSliceJson: row.lastSliceJson,
        lastTier: tier,
        hitCount: row.hitCount,
        checkedAt: row.checkedAt instanceof Date ? row.checkedAt : new Date(row.checkedAt),
      };
    } catch {
      return null;
    }
  }

  async set(record: ChangeHashCursorRecord): Promise<void> {
    if (!this.canUseDb()) return;
    if (!this.persistTier0Hits && record.lastTier === "TIER_0_IDENTICAL") {
      return;
    }
    try {
      const sliceVal = (record.lastSliceJson ?? null) as Prisma.InputJsonValue;
      await this.dbClient.sourceIngestCursor!.upsert({
        where: {
          source_entityId: { source: record.source, entityId: record.entityId },
        },
        create: {
          source: record.source,
          entityId: record.entityId,
          etag: record.etag ?? null,
          lastModified: record.lastModified ?? null,
          rawSha256: record.rawSha256,
          sliceSha256: record.sliceSha256 ?? null,
          lastMaterialSha256: record.lastMaterialSha256 ?? null,
          lastSliceJson: sliceVal,
          lastTier: record.lastTier,
          hitCount: record.hitCount,
          checkedAt: record.checkedAt,
        },
        update: {
          etag: record.etag ?? null,
          lastModified: record.lastModified ?? null,
          rawSha256: record.rawSha256,
          sliceSha256: record.sliceSha256 ?? null,
          lastMaterialSha256: record.lastMaterialSha256 ?? null,
          lastSliceJson: sliceVal,
          lastTier: record.lastTier,
          hitCount: record.hitCount,
          checkedAt: record.checkedAt,
        },
      });
    } catch {
      // Bypass DB cleanly on connection/schema unavailability
    }
  }
}

const TIMESTAMP_KEY_RE =
  /^(fetchedat|fetched_at|fetched_at_utc|updatedat|updated_at|checkedat|checked_at|timestamp|last_updated|generated_at|dt|pubdate|capturedat|captured_at)$/i;
const LINE_KEY_RE = /(spread|total|over_under|overunder|line|handicap|points)/i;
const PRICE_KEY_RE = /(price|odds|vig|moneyline|_ml$|home_ml|away_ml)/i;
const STATUS_KEY_RE = /(status|injury_status|report_status|practice_status|designation)/i;
const STARTER_KEY_RE = /(qb1|starter|depth_rank|depthrank|pos_rank)/i;
const WIND_KEY_RE = /wind/i;
const ALERT_KEY_RE = /(alert|headline|title|newreports|new_reports)/i;
const MATERIAL_STATUS_RE = /\b(out|doubtful|ir|injured reserve|inactive|suspended)\b/i;

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value) && !(value instanceof Date);
}

function leafKey(path: string): string {
  const parts = path.split(".");
  const last = parts[parts.length - 1] ?? path;
  return last.replace(/\[\d+\]$/, "");
}

export function computeStructuredDiff(
  before: unknown,
  after: unknown,
  prefix: string = "",
  maxDiffs: number = 64,
): ChangeHashDiff[] {
  const diffs: ChangeHashDiff[] = [];

  function walk(a: unknown, b: unknown, path: string): void {
    if (diffs.length >= maxDiffs) return;
    if (Object.is(a, b)) return;
    if (stableStringify(a) === stableStringify(b)) return;

    if (Array.isArray(a) && Array.isArray(b)) {
      const len = Math.max(a.length, b.length);
      for (let i = 0; i < len && diffs.length < maxDiffs; i++) {
        walk(a[i], b[i], `${path}[${i}]`);
      }
      return;
    }

    if (isPlainObject(a) && isPlainObject(b)) {
      const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
      for (const k of Array.from(keys).sort()) {
        if (diffs.length >= maxDiffs) break;
        const nextPath = path ? `${path}.${k}` : k;
        walk(a[k], b[k], nextPath);
      }
      return;
    }

    diffs.push({
      path: path || "$",
      before: a === undefined ? null : a,
      after: b === undefined ? null : b,
    });
  }

  walk(before, after, prefix);
  return diffs;
}

function hasMaterialEntries(slice: unknown): boolean {
  if (slice === null || slice === undefined) return false;
  if (typeof slice === "string") return slice.trim().length > 0;
  if (Array.isArray(slice)) return slice.length > 0;
  if (isPlainObject(slice)) return Object.keys(slice).length > 0;
  return true;
}

export function defaultMaterialDiffPredicate(ctx: {
  readonly prevSlice: unknown | null;
  readonly nextSlice: unknown;
  readonly diffs: readonly ChangeHashDiff[];
  readonly isFirstSeen: boolean;
}): boolean {
  if (ctx.isFirstSeen) {
    return hasMaterialEntries(ctx.nextSlice);
  }
  for (const d of ctx.diffs) {
    const key = leafKey(d.path);
    if (TIMESTAMP_KEY_RE.test(key)) {
      continue;
    }
    if (
      typeof d.before === "number" &&
      typeof d.after === "number" &&
      Number.isFinite(d.before) &&
      Number.isFinite(d.after)
    ) {
      const delta = Math.abs(d.after - d.before);
      if (PRICE_KEY_RE.test(key)) {
        if (delta >= 15) return true;
        continue;
      }
      if (LINE_KEY_RE.test(key)) {
        if (delta >= 0.5) return true;
        continue;
      }
      if (WIND_KEY_RE.test(key) && d.after >= 15) {
        return true;
      }
    }
    if (STATUS_KEY_RE.test(key) && MATERIAL_STATUS_RE.test(String(d.after ?? ""))) {
      return true;
    }
    if (STARTER_KEY_RE.test(key)) {
      return true;
    }
    if (WIND_KEY_RE.test(key)) {
      const numVal = Number(d.after);
      if (Number.isFinite(numVal) && numVal >= 15) return true;
    }
    if (ALERT_KEY_RE.test(key) && String(d.after ?? "").trim().length > 0) {
      return true;
    }
    // Check string values directly for starter/QB1 swap or status flip
    const afterStr = String(d.after ?? "");
    if (MATERIAL_STATUS_RE.test(afterStr) && !MATERIAL_STATUS_RE.test(String(d.before ?? ""))) {
      return true;
    }
    if (/\bqb1\b/i.test(d.path) || /\bqb1\b/i.test(afterStr)) {
      return true;
    }
    // Any other non-numeric, non-timestamp structural change (e.g. player added/removed, new alert row)
    if (typeof d.after === "string" && typeof d.before === "string" && d.before !== d.after) {
      if (d.path.includes("player") || d.path.includes("team") || d.path.includes("qb")) {
        return true;
      }
    }
    if (d.before === null && d.after !== null) {
      return true;
    }
  }
  return false;
}

function defaultSliceExtractor(rawPayload: string | Buffer | unknown): unknown {
  if (Buffer.isBuffer(rawPayload)) {
    const text = rawPayload.toString("utf8");
    try {
      return JSON.parse(text) as unknown;
    } catch {
      return text;
    }
  }
  if (typeof rawPayload === "string") {
    try {
      return JSON.parse(rawPayload) as unknown;
    } catch {
      return rawPayload;
    }
  }
  return rawPayload;
}

export interface EvaluateChangeHashGateInput<TSlice = unknown> {
  readonly source: string;
  readonly entityId: string;
  readonly rawPayload: string | Buffer | unknown;
  readonly etag?: string | null;
  readonly lastModified?: string | null;
  readonly httpStatus?: number | null;
  readonly deferCursorCommit?: boolean;
  readonly sliceExtractor?: (rawPayload: string | Buffer | unknown) => TSlice;
  readonly materialDiffPredicate?: (ctx: {
    readonly prevSlice: TSlice | unknown | null;
    readonly nextSlice: TSlice;
    readonly diffs: readonly ChangeHashDiff[];
    readonly isFirstSeen: boolean;
  }) => boolean;
  readonly store?: ChangeHashStore;
  readonly now?: Date;
}

export interface ChangeHashGateResult<TSlice = unknown> {
  readonly tier: ChangeHashTier;
  readonly source: string;
  readonly entityId: string;
  readonly parsed: boolean;
  readonly dbWriteRequired: boolean;
  readonly deterministicUpdateOnly: boolean;
  readonly escalateToModel: boolean;
  readonly llmCalls: 0;
  readonly rawSha256: string;
  readonly sliceSha256: string | null;
  readonly sliceJson: TSlice | null;
  readonly diffs: readonly ChangeHashDiff[];
  readonly hitCount: number;
  readonly reason: string;
  readonly commitCursor: () => Promise<void>;
}

function buildCursorCommitter(
  store: ChangeHashStore | undefined,
  record: ChangeHashCursorRecord,
): () => Promise<void> {
  let committed = false;
  return async () => {
    if (committed || !store) return;
    committed = true;
    await store.set(record);
  };
}

export async function evaluateChangeHashGate<TSlice = unknown>(
  input: EvaluateChangeHashGateInput<TSlice>,
): Promise<ChangeHashGateResult<TSlice>> {
  const now = input.now ?? new Date();
  const store = input.store;
  const deferCommit = Boolean(input.deferCursorCommit);
  const prev = store ? await store.get(input.source, input.entityId) : null;

  const rawMaterial: string | Buffer = Buffer.isBuffer(input.rawPayload)
    ? input.rawPayload
    : typeof input.rawPayload === "string"
      ? input.rawPayload
      : stableStringify(input.rawPayload);
  const rawSha256 =
    input.httpStatus === 304 && prev ? prev.rawSha256 : sha256Hex(rawMaterial);

  // Tier 0: HTTP 304 or exact raw SHA-256 match
  if (input.httpStatus === 304 || (prev !== null && rawSha256 === prev.rawSha256)) {
    const hitCount = (prev?.hitCount ?? 0) + 1;
    const commitCursor = buildCursorCommitter(store, {
      source: input.source,
      entityId: input.entityId,
      etag: input.etag ?? prev?.etag ?? null,
      lastModified: input.lastModified ?? prev?.lastModified ?? null,
      rawSha256,
      sliceSha256: prev?.sliceSha256 ?? null,
      lastMaterialSha256: prev?.lastMaterialSha256 ?? null,
      lastSliceJson: prev?.lastSliceJson ?? null,
      lastTier: "TIER_0_IDENTICAL",
      hitCount,
      checkedAt: now,
    });
    await commitCursor();
    return {
      tier: "TIER_0_IDENTICAL",
      source: input.source,
      entityId: input.entityId,
      parsed: false,
      dbWriteRequired: false,
      deterministicUpdateOnly: false,
      escalateToModel: false,
      llmCalls: 0,
      rawSha256,
      sliceSha256: prev?.sliceSha256 ?? null,
      sliceJson: null,
      diffs: [],
      hitCount,
      reason: input.httpStatus === 304 ? "http_304_not_modified" : "raw_sha256_identical",
      commitCursor,
    };
  }

  // Extract canonical slice
  const extractor = input.sliceExtractor ?? (defaultSliceExtractor as (p: unknown) => TSlice);
  const nextSlice = extractor(input.rawPayload);
  const canonicalSlice = stableStringify(nextSlice);
  const sliceSha256 = sha256Hex(canonicalSlice);

  // Tier 1: raw changed, but canonical slice SHA-256 is identical
  if (prev !== null && prev.sliceSha256 && sliceSha256 === prev.sliceSha256) {
    const hitCount = prev.hitCount + 1;
    const commitCursor = buildCursorCommitter(store, {
      source: input.source,
      entityId: input.entityId,
      etag: input.etag ?? prev.etag ?? null,
      lastModified: input.lastModified ?? prev.lastModified ?? null,
      rawSha256,
      sliceSha256,
      lastMaterialSha256: prev.lastMaterialSha256 ?? null,
      lastSliceJson: nextSlice,
      lastTier: "TIER_1_STRUCTURED_DIFF",
      hitCount,
      checkedAt: now,
    });
    await commitCursor();
    return {
      tier: "TIER_1_STRUCTURED_DIFF",
      source: input.source,
      entityId: input.entityId,
      parsed: true,
      dbWriteRequired: false,
      deterministicUpdateOnly: false,
      escalateToModel: false,
      llmCalls: 0,
      rawSha256,
      sliceSha256,
      sliceJson: nextSlice,
      diffs: [],
      hitCount,
      reason: "slice_sha256_identical",
      commitCursor,
    };
  }

  const diffs = computeStructuredDiff(prev?.lastSliceJson ?? null, nextSlice);
  const isFirstSeen = prev === null;
  const predicate = input.materialDiffPredicate ?? defaultMaterialDiffPredicate;
  const isMaterial = predicate({
    prevSlice: prev?.lastSliceJson ?? null,
    nextSlice,
    diffs,
    isFirstSeen,
  });

  if (isMaterial) {
    const commitCursor = buildCursorCommitter(store, {
      source: input.source,
      entityId: input.entityId,
      etag: input.etag ?? prev?.etag ?? null,
      lastModified: input.lastModified ?? prev?.lastModified ?? null,
      rawSha256,
      sliceSha256,
      lastMaterialSha256: sliceSha256,
      lastSliceJson: nextSlice,
      lastTier: "TIER_2_MATERIAL_CHANGE",
      hitCount: 0,
      checkedAt: now,
    });
    if (!deferCommit) {
      await commitCursor();
    }
    return {
      tier: "TIER_2_MATERIAL_CHANGE",
      source: input.source,
      entityId: input.entityId,
      parsed: true,
      dbWriteRequired: true,
      deterministicUpdateOnly: false,
      escalateToModel: true,
      llmCalls: 0,
      rawSha256,
      sliceSha256,
      sliceJson: nextSlice,
      diffs,
      hitCount: 0,
      reason: isFirstSeen ? "first_seen_material_baseline" : "material_diff_detected",
      commitCursor,
    };
  }

  const hitCount = (prev?.hitCount ?? 0) + 1;
  const commitCursor = buildCursorCommitter(store, {
    source: input.source,
    entityId: input.entityId,
    etag: input.etag ?? prev?.etag ?? null,
    lastModified: input.lastModified ?? prev?.lastModified ?? null,
    rawSha256,
    sliceSha256,
    lastMaterialSha256: prev?.lastMaterialSha256 ?? null,
    lastSliceJson: nextSlice,
    lastTier: "TIER_1_STRUCTURED_DIFF",
    hitCount,
    checkedAt: now,
  });
  if (!deferCommit) {
    await commitCursor();
  }
  return {
    tier: "TIER_1_STRUCTURED_DIFF",
    source: input.source,
    entityId: input.entityId,
    parsed: true,
    dbWriteRequired: true,
    deterministicUpdateOnly: true,
    escalateToModel: false,
    llmCalls: 0,
    rawSha256,
    sliceSha256,
    sliceJson: nextSlice,
    diffs,
    hitCount,
    reason: "minor_non_material_diff",
    commitCursor,
  };
}
