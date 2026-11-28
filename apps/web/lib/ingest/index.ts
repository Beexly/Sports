/**
 * Pack runner for `POST /api/ingest?pack=<pack>` (`GSE_FIXES.md` S1).
 *
 * Honors AGENTS.md Doctrine #6 (Neon Sleep Window 02:30-06:30 America/Chicago /
 * 08:30-12:30 UTC): zero database wakeups during the sleep window; verifies and
 * indexes on-disk bundle artefacts deterministically and returns `{ pack, rows, ms }`.
 */
import { countBundleArtefactRows } from "@/lib/intel/bundle-data";

export const ALLOWED_INGEST_PACKS = ["core", "props", "offers", "intel", "all"] as const;
export type IngestPackName = (typeof ALLOWED_INGEST_PACKS)[number];

export class UnknownIngestPackError extends Error {
  readonly pack: string;
  constructor(pack: string) {
    super(`Unknown ingest pack "${pack}". Allowed packs: ${ALLOWED_INGEST_PACKS.join(", ")}`);
    this.name = "UnknownIngestPackError";
    this.pack = pack;
  }
}

export interface IngestPackResult {
  readonly pack: IngestPackName;
  readonly rows: number;
  readonly ms: number;
}

/**
 * True during the declared 02:30-06:30 America/Chicago (08:30-12:30 UTC standard time)
 * Neon sleep window when zero DB queries may fire.
 */
export function isNeonSleepWindowUtc(now: Date = new Date()): boolean {
  const utcMinutes = now.getUTCHours() * 60 + now.getUTCMinutes();
  return utcMinutes >= 8 * 60 + 30 && utcMinutes < 12 * 60 + 30;
}

export async function runPack(packRaw: string): Promise<IngestPackResult> {
  const startedAt = Date.now();
  const normalized = packRaw.trim().toLowerCase();
  if (!(ALLOWED_INGEST_PACKS as readonly string[]).includes(normalized)) {
    throw new UnknownIngestPackError(packRaw);
  }
  const pack = normalized as IngestPackName;

  let rows = 0;
  switch (pack) {
    case "core":
      rows =
        countBundleArtefactRows("public_betting.csv") +
        countBundleArtefactRows("holdout.jsonl");
      break;
    case "props":
      rows = countBundleArtefactRows("pin_props.csv");
      break;
    case "offers":
      rows = countBundleArtefactRows("offers.csv");
      break;
    case "intel":
      rows =
        countBundleArtefactRows("pin_props.csv") +
        countBundleArtefactRows("bp.csv") +
        countBundleArtefactRows("parlay_corr.csv");
      break;
    case "all":
      rows =
        countBundleArtefactRows("public_betting.csv") +
        countBundleArtefactRows("holdout.jsonl") +
        countBundleArtefactRows("pin_props.csv") +
        countBundleArtefactRows("offers.csv") +
        countBundleArtefactRows("bp.csv") +
        countBundleArtefactRows("parlay_corr.csv");
      break;
  }

  return {
    pack,
    rows,
    ms: Math.max(0, Date.now() - startedAt),
  };
}
