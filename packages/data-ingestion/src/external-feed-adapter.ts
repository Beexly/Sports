import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import {
  existsSync,
  lstatSync,
  readFileSync,
  realpathSync,
  statSync,
} from "node:fs";
import { extname, isAbsolute, join, resolve, sep } from "node:path";

export type ExternalFeedFormat = "csv" | "json" | "jsonl" | "parquet";

export interface ExternalFeedReceipt<
  TRow extends Record<string, unknown> = Record<string, unknown>,
> {
  readonly relativePath: string;
  readonly resolvedPath: string;
  readonly format: ExternalFeedFormat;
  readonly byteSize: number;
  readonly sha256: string;
  readonly recordCount: number;
  readonly complianceClassification: "FIRST_PARTY_LOCAL_DROP";
  readonly ingestedAtUtc: string;
  readonly rows: readonly TRow[];
}

export class PathTraversalError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "PathTraversalError";
  }
}

export class ExternalFeedIngestionError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "ExternalFeedIngestionError";
  }
}

export interface DataIngestionAdapterOptions {
  readonly baseDir?: string;
  readonly maxBytes?: number;
  readonly parquetDecoder?: (buffer: Buffer, filePath: string) => Record<string, unknown>[];
  readonly now?: () => Date;
}

const DEFAULT_MAX_BYTES = 64 * 1024 * 1024;
const ALLOWED_EXTENSIONS = new Set<string>([".csv", ".json", ".jsonl", ".parquet"]);

const PY_PARQUET_TO_JSON = [
  "import json, sys",
  "p = sys.argv[1]",
  "try:",
  "  import polars as pl",
  "  rows = pl.read_parquet(p).to_dicts()",
  "except Exception:",
  "  import pyarrow.parquet as pq",
  "  rows = pq.read_table(p).to_pylist()",
  "print(json.dumps(rows, default=str))",
].join("\n");

function resolveDefaultBaseDir(): string {
  const candidates = [
    join(process.cwd(), "data", "external_feeds"),
    resolve(process.cwd(), "..", "data", "external_feeds"),
    resolve(process.cwd(), "../..", "data", "external_feeds"),
  ];
  for (const candidate of candidates) {
    if (existsSync(candidate)) {
      return candidate;
    }
  }
  return candidates[0]!;
}

function parseRfc4180Csv(rawText: string): Record<string, string>[] {
  const text = rawText.replace(/^\uFEFF/, "");
  if (text.trim().length === 0) return [];

  const matrix: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i]!;
    if (inQuotes) {
      if (ch === "\"") {
        if (text[i + 1] === "\"") {
          field += "\"";
          i += 1;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }

    if (ch === "\"") {
      inQuotes = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\r") {
      if (text[i + 1] === "\n") i += 1;
      row.push(field);
      matrix.push(row);
      row = [];
      field = "";
    } else if (ch === "\n") {
      row.push(field);
      matrix.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }

  if (inQuotes) {
    throw new ExternalFeedIngestionError("Malformed CSV: unterminated quoted field");
  }

  if (field.length > 0 || row.length > 0) {
    row.push(field);
    matrix.push(row);
  }

  const nonEmptyRows = matrix.filter(
    (cells) => cells.length > 1 || (cells[0] !== undefined && cells[0].trim() !== ""),
  );
  if (nonEmptyRows.length === 0) return [];

  const headers = nonEmptyRows[0]!.map((h) => h.trim());
  const out: Record<string, string>[] = [];
  for (let r = 1; r < nonEmptyRows.length; r += 1) {
    const cells = nonEmptyRows[r]!;
    const record: Record<string, string> = {};
    for (let c = 0; c < headers.length; c += 1) {
      const header = headers[c] ?? "";
      if (header.length === 0) continue;
      record[header] = cells[c] ?? "";
    }
    out.push(record);
  }
  return out;
}

function normalizeJsonRows(parsed: unknown): Record<string, unknown>[] {
  if (Array.isArray(parsed)) {
    return parsed.map((item, idx) => {
      if (item === null || typeof item !== "object" || Array.isArray(item)) {
        throw new ExternalFeedIngestionError(`JSON row ${idx} is not an object`);
      }
      return item as Record<string, unknown>;
    });
  }
  if (parsed !== null && typeof parsed === "object") {
    const obj = parsed as Record<string, unknown>;
    const candidate = obj["rows"] ?? obj["data"] ?? obj["items"];
    if (Array.isArray(candidate)) {
      return normalizeJsonRows(candidate);
    }
  }
  throw new ExternalFeedIngestionError(
    "JSON feed must be an array of objects or an object containing rows, data, or items array",
  );
}

function assertValidParquetMagic(buffer: Buffer): void {
  if (buffer.length < 12) {
    throw new ExternalFeedIngestionError(
      `Invalid Parquet file: byte length ${buffer.length} is shorter than minimum 12-byte PAR1 envelope`,
    );
  }
  const head = buffer.subarray(0, 4).toString("ascii");
  const tail = buffer.subarray(buffer.length - 4).toString("ascii");
  if (head !== "PAR1" || tail !== "PAR1") {
    throw new ExternalFeedIngestionError(
      `Invalid Parquet magic header/footer: got head=${JSON.stringify(head)} tail=${JSON.stringify(tail)} (expected PAR1)`,
    );
  }
}

export class DataIngestionAdapter {
  readonly baseDir: string;
  readonly maxBytes: number;
  private readonly parquetDecoder?: (buffer: Buffer, filePath: string) => Record<string, unknown>[];
  private readonly now: () => Date;

  constructor(options: DataIngestionAdapterOptions = {}) {
    this.baseDir = options.baseDir ? resolve(options.baseDir) : resolveDefaultBaseDir();
    this.maxBytes = options.maxBytes ?? DEFAULT_MAX_BYTES;
    if (!(Number.isFinite(this.maxBytes) && this.maxBytes > 0)) {
      throw new ExternalFeedIngestionError("maxBytes must be a positive finite number");
    }
    this.parquetDecoder = options.parquetDecoder;
    this.now = options.now ?? (() => new Date());
  }

  resolveSafePath(relativePath: string): { resolvedPath: string; format: ExternalFeedFormat } {
    if (!relativePath || relativePath.trim().length === 0) {
      throw new PathTraversalError("Relative feed path is required");
    }
    if (relativePath.includes("\0")) {
      throw new PathTraversalError("Null byte disallowed in feed path");
    }
    if (isAbsolute(relativePath)) {
      throw new PathTraversalError(`Absolute feed path disallowed: ${relativePath}`);
    }
    const segments = relativePath.split(/[/\\]+/);
    if (segments.some((seg) => seg === "..")) {
      throw new PathTraversalError(`Parent traversal '..' disallowed: ${relativePath}`);
    }
    if (!existsSync(this.baseDir)) {
      throw new ExternalFeedIngestionError(`Base directory does not exist: ${this.baseDir}`);
    }

    const realBase = realpathSync(this.baseDir);
    const lexicalTarget = resolve(realBase, relativePath);
    if (!lexicalTarget.startsWith(`${realBase}${sep}`)) {
      throw new PathTraversalError(`Feed path escapes base directory: ${relativePath}`);
    }
    if (!existsSync(lexicalTarget)) {
      throw new ExternalFeedIngestionError(`Feed file not found: ${relativePath}`);
    }

    const linkStat = lstatSync(lexicalTarget);
    if (linkStat.isSymbolicLink()) {
      const resolvedReal = realpathSync(lexicalTarget);
      if (!resolvedReal.startsWith(`${realBase}${sep}`)) {
        throw new PathTraversalError(`Symlink escapes base directory: ${relativePath}`);
      }
    }

    const realTarget = realpathSync(lexicalTarget);
    if (!realTarget.startsWith(`${realBase}${sep}`)) {
      throw new PathTraversalError(`Resolved path escapes base directory: ${relativePath}`);
    }

    const ext = extname(realTarget).toLowerCase();
    if (!ALLOWED_EXTENSIONS.has(ext)) {
      throw new ExternalFeedIngestionError(
        `Unsupported external feed extension ${JSON.stringify(ext)}; allowed: .csv, .json, .jsonl, .parquet`,
      );
    }

    const format = ext.slice(1) as ExternalFeedFormat;
    return { resolvedPath: realTarget, format };
  }

  readFeed<TRow extends Record<string, unknown> = Record<string, unknown>>(
    relativePath: string,
  ): ExternalFeedReceipt<TRow> {
    const { resolvedPath, format } = this.resolveSafePath(relativePath);
    const stats = statSync(resolvedPath);
    if (!stats.isFile()) {
      throw new ExternalFeedIngestionError(`Feed target is not a regular file: ${relativePath}`);
    }
    if (stats.size > this.maxBytes) {
      throw new ExternalFeedIngestionError(
        `Feed file exceeds maxBytes (${stats.size} > ${this.maxBytes}): ${relativePath}`,
      );
    }

    const buffer = readFileSync(resolvedPath);
    const sha256 = createHash("sha256").update(buffer).digest("hex");

    let rows: Record<string, unknown>[];
    if (format === "csv") {
      rows = parseRfc4180Csv(buffer.toString("utf8"));
    } else if (format === "json") {
      let parsed: unknown;
      try {
        parsed = JSON.parse(buffer.toString("utf8"));
      } catch (err) {
        throw new ExternalFeedIngestionError(
          `Invalid JSON feed (${relativePath}): ${err instanceof Error ? err.message : String(err)}`,
        );
      }
      rows = normalizeJsonRows(parsed);
    } else if (format === "jsonl") {
      rows = buffer
        .toString("utf8")
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter((line) => line.length > 0)
        .map((line, idx) => {
          let obj: unknown;
          try {
            obj = JSON.parse(line);
          } catch (err) {
            throw new ExternalFeedIngestionError(
              `Invalid JSONL line ${idx + 1} (${relativePath}): ${err instanceof Error ? err.message : String(err)}`,
            );
          }
          if (obj === null || typeof obj !== "object" || Array.isArray(obj)) {
            throw new ExternalFeedIngestionError(`JSONL line ${idx + 1} must be a JSON object`);
          }
          return obj as Record<string, unknown>;
        });
    } else {
      assertValidParquetMagic(buffer);
      if (this.parquetDecoder) {
        rows = this.parquetDecoder(buffer, resolvedPath);
      } else {
        try {
          const stdout = execFileSync("python3", ["-c", PY_PARQUET_TO_JSON, resolvedPath], {
            encoding: "utf8",
            maxBuffer: this.maxBytes,
          });
          rows = normalizeJsonRows(JSON.parse(stdout));
        } catch (err) {
          throw new ExternalFeedIngestionError(
            `Failed to decode Parquet feed (${relativePath}): ${err instanceof Error ? err.message : String(err)}`,
          );
        }
      }
    }

    return {
      relativePath,
      resolvedPath,
      format,
      byteSize: buffer.length,
      sha256,
      recordCount: rows.length,
      complianceClassification: "FIRST_PARTY_LOCAL_DROP",
      ingestedAtUtc: this.now().toISOString(),
      rows: rows as readonly TRow[],
    };
  }
}
