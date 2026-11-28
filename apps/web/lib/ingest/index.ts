/**
 * Pack runner for `POST /api/ingest?pack=<pack>` (`GSE_FIXES.md` S1).
 *
 * Honors AGENTS.md Doctrine #6 (Neon Sleep Window 02:30-06:30 America/Chicago /
 * 08:30-12:30 UTC): zero database wakeups during the sleep window; verifies and
 * indexes on-disk bundle artefacts deterministically and returns `{ pack, rows, ms }`.
 */
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, existsSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { chicagoWallClock } from "@/lib/cron/noon-window-guard";
import {
  digestBundleArtefact,
  invalidateBundleDataCache,
  type BundleArtefactDigest,
} from "@/lib/intel/bundle-data";

export const ALLOWED_INGEST_PACKS = ["core", "props", "offers", "intel", "all"] as const;
export type IngestPackName = (typeof ALLOWED_INGEST_PACKS)[number];

const PACK_FILES: Record<IngestPackName, readonly string[]> = {
  core: ["public_betting.csv", "holdout.jsonl"],
  props: ["pin_props.csv"],
  offers: ["offers.csv"],
  intel: ["pin_props.csv", "bp.csv", "parlay_corr.csv"],
  all: [
    "public_betting.csv",
    "holdout.jsonl",
    "pin_props.csv",
    "offers.csv",
    "bp.csv",
    "parlay_corr.csv",
  ],
};

export class UnknownIngestPackError extends Error {
  readonly pack: string;
  constructor(pack: string) {
    super(`Unknown ingest pack "${pack}". Allowed packs: ${ALLOWED_INGEST_PACKS.join(", ")}`);
    this.name = "UnknownIngestPackError";
    this.pack = pack;
  }
}

export interface IngestPackReceipt {
  readonly pack: IngestPackName;
  readonly rows: number;
  readonly manifestSha256: string;
  readonly cacheEpoch: number;
  readonly ingestedAt: string;
  readonly files: readonly BundleArtefactDigest[];
}

export interface IngestPackResult {
  readonly pack: IngestPackName;
  readonly rows: number;
  readonly ms: number;
  readonly manifestSha256: string;
}

function resolveReceiptDir(): string {
  return (
    process.env["GSE_INGEST_RECEIPT_DIR"]?.trim() ||
    resolve(tmpdir(), "gse-ingest-receipts")
  );
}

export function readLatestIngestReceipt(pack: IngestPackName): IngestPackReceipt | null {
  const receiptPath = resolve(resolveReceiptDir(), `${pack}.json`);
  if (!existsSync(receiptPath)) return null;
  try {
    return JSON.parse(readFileSync(receiptPath, "utf8")) as IngestPackReceipt;
  } catch {
    return null;
  }
}

/**
 * True during the declared 02:30-06:30 America/Chicago Neon sleep window
 * across both CST (08:30-12:30 UTC) and CDT (07:30-11:30 UTC).
 */
export function isNeonSleepWindowUtc(now: Date = new Date()): boolean {
  const clock = chicagoWallClock(now);
  const chicagoMinutes = clock.hour * 60 + clock.minute;
  return chicagoMinutes >= 2 * 60 + 30 && chicagoMinutes < 6 * 60 + 30;
}

export async function runPack(packRaw: string): Promise<IngestPackResult> {
  const startedAt = Date.now();
  const normalized = packRaw.trim().toLowerCase();
  if (!(ALLOWED_INGEST_PACKS as readonly string[]).includes(normalized)) {
    throw new UnknownIngestPackError(packRaw);
  }
  const pack = normalized as IngestPackName;
  const files = PACK_FILES[pack].map((fileName) => digestBundleArtefact(fileName));
  const rows = files.reduce((acc, item) => acc + item.rows, 0);
  const manifestSha256 = createHash("sha256")
    .update(
      files.map((f) => `${f.fileName}:${f.rows}:${f.bytes}:${f.sha256}`).join("|"),
      "utf8",
    )
    .digest("hex");
  const cacheEpoch = invalidateBundleDataCache();
  const receipt: IngestPackReceipt = {
    pack,
    rows,
    manifestSha256,
    cacheEpoch,
    ingestedAt: new Date().toISOString(),
    files,
  };
  try {
    const dir = resolveReceiptDir();
    mkdirSync(dir, { recursive: true });
    writeFileSync(resolve(dir, `${pack}.json`), `${JSON.stringify(receipt, null, 2)}\n`, "utf8");
  } catch {
    // Read-only serverless root fallback: receipt remains reflected in response manifestSha256.
  }

  return {
    pack,
    rows,
    ms: Math.max(0, Date.now() - startedAt),
    manifestSha256,
  };
}
