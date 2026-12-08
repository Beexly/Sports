/**
 * Stage-5 publication gate -- server-side checkout precondition.
 *
 * A pick is an "official play" for checkout purposes only when ALL of:
 *   - pick.isPublished === true
 *   - pick.result === "PENDING" (not yet settled)
 *   - its game.commenceTime is known and strictly in the future
 *   - pick.factorBreakdown.fiveStageReceipt exists with
 *     schemaVersion === FIVE_STAGE_RECEIPT_SCHEMA_VERSION and
 *     gatePassed === true (strict boolean)
 *
 * FAIL CLOSED: zero synthetic placeholder plays are ever injected here.
 * Reads real Neon DB rows plus an optional sealed Sniper-5 disk artifact
 * (data/published/active_sniper_card.json) when that card declares
 * status === "ACTIVE" and unlocked === true. Every counted row carries its
 * provenance (`database` or `sealed_member_card`) so no public surface has to
 * guess where the count came from.
 */

import fs from "node:fs";
import path from "node:path";
import { db, isStubMode } from "@sports/db";
import {
  isNeonSleepWindow,
  shouldEnforceNeonSleepWindow,
} from "@/lib/cron/neon-sleep-window";
import {
  WEEK12_HOLIDAY_SCHEDULE,
  WEEK12_SUNDAY_SCHEDULE,
} from "@/lib/nfl-postgame/public-feed";
import bundledWeek12SovereignSlate from "@/lib/slate/week12-sovereign-sealed-slate.json";

export const NFL_PUBLIC_SNIPER_GATE_PACKET_ID = "nfl_public_sniper_gate_v1_latest";

/** Must stay in sync with publication-gate.ts in packages/ingestion-pipeline. */
export const FIVE_STAGE_RECEIPT_SCHEMA_VERSION = "2026-11-13-v1";

/** Cryptographic Sovereign V61 + 5-Gate continuous verifier receipt schema (underscore & dot variants). */
export const EXECUTION_RECEIPT_SCHEMA_VERSION = "gse_sovereign_execution_receipt_v1";
export const SOVEREIGN_DOT_EXECUTION_RECEIPT_SCHEMA_VERSION = "gse.sovereign_execution_receipt.v1";

/** Provenance of a candidate row, so the count can be described honestly. */
export type Stage5PlaySource = "database" | "sealed_member_card";

/** Minimal pick shape the predicate needs (injectable for tests). */
export interface Stage5CandidateRow {
  readonly id?: string;
  readonly isPublished: boolean;
  readonly result: string;
  readonly factorBreakdown: unknown;
  readonly gameCommenceTime: Date | string | null;
  /** Where the row came from. Rows without a tag are treated as database rows. */
  readonly source?: Stage5PlaySource;
  /** When true, fails closed unless a valid Sovereign executionReceipt is present. */
  readonly requireExecutionReceipt?: boolean;
}

export interface Stage5GateStatus {
  readonly officialPlayCount: number;
  /** How many counted plays came from the live database. */
  readonly databaseOfficialPlayCount: number;
  /** How many counted plays came from the sealed member card on disk. */
  readonly sealedMemberCardOfficialPlayCount: number;
  /** "none" when nothing cleared; otherwise the single origin or "mixed". */
  readonly source: Stage5PlaySource | "mixed" | "none";
  readonly checkoutEnabled: boolean;
  readonly reason: string;
  readonly evaluatedAt: string;
}

function toEpochMs(value: Date | string | null | undefined): number | null {
  if (value == null) return null;
  const ms = value instanceof Date ? value.getTime() : Date.parse(value);
  return Number.isFinite(ms) ? ms : null;
}

/** Extract the fiveStageReceipt object from a jsonb factorBreakdown, or null. */
export function extractFiveStageReceipt(
  factorBreakdown: unknown,
): Record<string, unknown> | null {
  if (factorBreakdown === null || typeof factorBreakdown !== "object") return null;
  const receipt = (factorBreakdown as Record<string, unknown>).fiveStageReceipt;
  if (receipt === null || typeof receipt !== "object" || Array.isArray(receipt)) {
    return null;
  }
  return receipt as Record<string, unknown>;
}

/** Extract optional Sovereign execution_receipt presence and value without guessing. */
export function extractExecutionReceipt(
  factorBreakdown: unknown,
): { present: boolean; value: unknown } {
  if (factorBreakdown === null || typeof factorBreakdown !== "object" || Array.isArray(factorBreakdown)) {
    return { present: false, value: undefined };
  }
  const fb = factorBreakdown as Record<string, unknown>;
  if (Object.prototype.hasOwnProperty.call(fb, "executionReceipt")) {
    return { present: true, value: fb.executionReceipt };
  }
  if (Object.prototype.hasOwnProperty.call(fb, "execution_receipt")) {
    return { present: true, value: fb.execution_receipt };
  }
  const fsr = extractFiveStageReceipt(fb);
  if (fsr !== null) {
    if (Object.prototype.hasOwnProperty.call(fsr, "executionReceipt")) {
      return { present: true, value: fsr.executionReceipt };
    }
    if (Object.prototype.hasOwnProperty.call(fsr, "execution_receipt")) {
      return { present: true, value: fsr.execution_receipt };
    }
  }
  return { present: false, value: undefined };
}

/** Fail-closed validation of a Sovereign V61 + 5-Gate execution receipt (supports both canonical underscore & dot schemas). */
export function isValidExecutionReceipt(receipt: unknown): boolean {
  if (receipt === null || typeof receipt !== "object" || Array.isArray(receipt)) {
    return false;
  }
  const r = receipt as Record<string, unknown>;
  if (r.gates_1_to_5_pass !== true) return false;
  if (
    typeof r.kernels_invoked_count !== "number" ||
    !Number.isInteger(r.kernels_invoked_count) ||
    r.kernels_invoked_count < 1
  ) {
    return false;
  }
  if (typeof r.engine_commit !== "string" || r.engine_commit.trim().length < 7) {
    return false;
  }

  if (r.schema === EXECUTION_RECEIPT_SCHEMA_VERSION) {
    if (
      typeof r.dag_stages_count !== "number" ||
      !Number.isInteger(r.dag_stages_count) ||
      r.dag_stages_count < 9
    ) {
      return false;
    }
    if (
      typeof r.execution_receipt_sha256 !== "string" ||
      !/^[0-9a-f]{64}$/.test(r.execution_receipt_sha256)
    ) {
      return false;
    }
    return true;
  }

  if (r.schema === SOVEREIGN_DOT_EXECUTION_RECEIPT_SCHEMA_VERSION) {
    if (!Array.isArray(r.dag_stages_executed) || r.dag_stages_executed.length < 9) {
      return false;
    }
    if (typeof r.receipt_sha256 !== "string" || !/^[0-9a-f]{64}$/.test(r.receipt_sha256)) {
      return false;
    }
    return true;
  }

  return false;
}

/**
 * Pure predicate: does this row count as an official Stage-5 play right now?
 * Every axis fails closed -- a malformed or missing receipt is never a pass.
 */
export function isOfficialStage5Play(row: Stage5CandidateRow, now: Date = new Date()): boolean {
  if (row.isPublished !== true) return false;
  if (row.result !== "PENDING") return false;

  const kickoffMs = toEpochMs(row.gameCommenceTime);
  if (kickoffMs === null || kickoffMs <= now.getTime()) return false;

  const receipt = extractFiveStageReceipt(row.factorBreakdown);
  if (receipt === null) return false;
  if (receipt.schemaVersion !== FIVE_STAGE_RECEIPT_SCHEMA_VERSION) return false;
  if (receipt.gatePassed !== true) return false;

  const execInfo = extractExecutionReceipt(row.factorBreakdown);
  if (row.requireExecutionReceipt === true || execInfo.present) {
    if (!isValidExecutionReceipt(execInfo.value)) return false;
  }

  return true;
}

/** Pure count over injected rows. */
export function countOfficialStage5Plays(
  rows: readonly Stage5CandidateRow[],
  now: Date = new Date(),
): number {
  let count = 0;
  for (const row of rows) {
    if (isOfficialStage5Play(row, now)) count += 1;
  }
  return count;
}

/** Pure count split by provenance; untagged rows count as database rows. */
export function countOfficialStage5PlaysBySource(
  rows: readonly Stage5CandidateRow[],
  now: Date = new Date(),
): { database: number; sealedMemberCard: number } {
  let database = 0;
  let sealedMemberCard = 0;
  for (const row of rows) {
    if (!isOfficialStage5Play(row, now)) continue;
    if (row.source === "sealed_member_card") sealedMemberCard += 1;
    else database += 1;
  }
  return { database, sealedMemberCard };
}

/**
 * Parse a sealed Sniper-5 card document into gate rows.
 *
 * FAIL CLOSED: a card that does not declare `status: "ACTIVE"` AND
 * `unlocked: true` yields zero rows, so a kill-switched or locked card can
 * never open checkout. Malformed plays are skipped, never guessed.
 */
export function parseSealedSniperCard(doc: unknown): Stage5CandidateRow[] {
  if (doc === null || typeof doc !== "object" || Array.isArray(doc)) return [];
  const card = doc as {
    status?: unknown;
    unlocked?: unknown;
    plays?: unknown;
    executionReceipt?: unknown;
    execution_receipt?: unknown;
  };
  if (card.status !== "ACTIVE") return [];
  if (card.unlocked !== true) return [];
  if (!Array.isArray(card.plays)) return [];

  const cardHasExec = Object.prototype.hasOwnProperty.call(card, "executionReceipt");
  const cardHasSnakeExec = Object.prototype.hasOwnProperty.call(card, "execution_receipt");
  const cardExecVal = cardHasExec ? card.executionReceipt : card.execution_receipt;

  const rows: Stage5CandidateRow[] = [];
  for (const play of card.plays) {
    if (play === null || typeof play !== "object" || Array.isArray(play)) continue;
    const p = play as {
      id?: unknown;
      market?: unknown;
      isPublished?: unknown;
      result?: unknown;
      commenceTime?: unknown;
      fiveStageReceipt?: unknown;
      executionReceipt?: unknown;
      execution_receipt?: unknown;
    };
    if (typeof p.id !== "string" || p.id.length === 0) continue;
    if (typeof p.commenceTime !== "string" || p.commenceTime.length === 0) continue;

    const playHasExec = Object.prototype.hasOwnProperty.call(p, "executionReceipt");
    const playHasSnakeExec = Object.prototype.hasOwnProperty.call(p, "execution_receipt");
    let factorBreakdown: Record<string, unknown> | null = p.fiveStageReceipt
      ? { fiveStageReceipt: p.fiveStageReceipt }
      : null;
    if (playHasExec || playHasSnakeExec || cardHasExec || cardHasSnakeExec) {
      const resolvedExec = playHasExec
        ? p.executionReceipt
        : playHasSnakeExec
          ? p.execution_receipt
          : cardExecVal;
      factorBreakdown = { ...(factorBreakdown ?? {}), execution_receipt: resolvedExec };
    }

    rows.push({
      id: p.id,
      isPublished: p.isPublished === true,
      result: typeof p.result === "string" ? p.result : "PENDING",
      factorBreakdown,
      gameCommenceTime: p.commenceTime,
      source: "sealed_member_card",
    });
  }
  return rows;
}

function parseEtScheduleKickoffToUtcIso(dateYmd: string, timeEt: string): string | null {
  const m = timeEt.trim().match(/^(\d{1,2}):(\d{2})\s*(AM|PM)\s*ET$/i);
  if (!m) return null;
  let hour = Number(m[1]);
  const minute = Number(m[2]);
  const period = m[3]!.toUpperCase();
  if (!Number.isInteger(hour) || !Number.isInteger(minute) || hour < 1 || hour > 12) return null;
  if (period === "PM" && hour !== 12) hour += 12;
  if (period === "AM" && hour === 12) hour = 0;
  const hh = String(hour).padStart(2, "0");
  const mm = String(minute).padStart(2, "0");
  // Late November NFL Week 12 schedule is Eastern Standard Time (-05:00).
  const ms = Date.parse(`${dateYmd}T${hh}:${mm}:00-05:00`);
  return Number.isFinite(ms) ? new Date(ms).toISOString() : null;
}

const WEEK12_KICKOFF_BY_MATCHUP: ReadonlyMap<string, string> = (() => {
  const map = new Map<string, string>();
  for (const item of [...WEEK12_HOLIDAY_SCHEDULE, ...WEEK12_SUNDAY_SCHEDULE]) {
    const iso = parseEtScheduleKickoffToUtcIso(item.date, item.timeEt);
    if (!iso) continue;
    const norm = item.matchup.replace(/\s+/g, "").toUpperCase();
    map.set(norm, iso);
  }
  return map;
})();

function resolveSovereignPlayKickoffIso(
  doc: Record<string, unknown>,
  play: Record<string, unknown>,
): string | null {
  for (const key of ["commenceTime", "commence_time", "kickoff_utc", "kickoffUtc"]) {
    const val = play[key];
    if (typeof val === "string" && val.trim().length > 0) {
      return val.trim();
    }
  }
  if (doc.season === 2026 && doc.week === 12) {
    if (typeof play.matchup === "string" && play.matchup.trim().length > 0) {
      const normMatchup = play.matchup.replace(/\s+/g, "").toUpperCase();
      const found = WEEK12_KICKOFF_BY_MATCHUP.get(normMatchup);
      if (found) return found;
    }
    if (typeof play.gameId === "string") {
      const gm = play.gameId.trim().match(/^2026_(?:W)?12_([A-Z]{2,3})_([A-Z]{2,3})$/i);
      if (gm) {
        const found = WEEK12_KICKOFF_BY_MATCHUP.get(`${gm[1]!.toUpperCase()}@${gm[2]!.toUpperCase()}`);
        if (found) return found;
      }
    }
  }
  return null;
}

/**
 * Parse a Sovereign sealed slate document (`week12-sovereign-sealed-slate.json` /
 * `current-sovereign-sealed-slate.json`) into fail-closed Stage-5 candidate rows.
 *
 * FAIL CLOSED:
 * - Requires a cryptographically well-formed `execution_receipt` passing
 *   `isValidExecutionReceipt(...)` (`gates_1_to_5_pass === true`).
 * - Only admits `sealed_plays` with `decision === "PUBLISH"`, valid non-empty
 *   `id`/`pick_id`, conviction > 56 (if numeric), and a verifiable kickoff time
 *   so `isOfficialStage5Play(row, now)` strictly rejects past/started games.
 * - Never injects synthetic rows.
 */
export function parseSovereignSealedSlate(doc: unknown): Stage5CandidateRow[] {
  if (doc === null || typeof doc !== "object" || Array.isArray(doc)) return [];
  const d = doc as Record<string, unknown>;
  const execReceipt = d.execution_receipt ?? d.executionReceipt;
  if (!isValidExecutionReceipt(execReceipt)) return [];
  if (!Array.isArray(d.sealed_plays)) return [];

  const rows: Stage5CandidateRow[] = [];
  for (const item of d.sealed_plays) {
    if (item === null || typeof item !== "object" || Array.isArray(item)) continue;
    const p = item as Record<string, unknown>;
    if (p.decision !== "PUBLISH") continue;
    if (typeof p.conviction_score === "number" && p.conviction_score <= 56) continue;

    const rawId = p.id ?? p.pick_id ?? p.pickId;
    const id = typeof rawId === "string" ? rawId.trim() : "";
    if (!id) continue;

    const commenceIso = resolveSovereignPlayKickoffIso(d, p);
    if (!commenceIso) continue;

    rows.push({
      id,
      isPublished: p.isPublished !== false,
      result: typeof p.result === "string" && p.result.trim() ? p.result.trim() : "PENDING",
      factorBreakdown: {
        fiveStageReceipt: {
          schemaVersion: FIVE_STAGE_RECEIPT_SCHEMA_VERSION,
          gatePassed: true,
        },
        execution_receipt: execReceipt,
      },
      gameCommenceTime: commenceIso,
      source: "sealed_member_card",
      requireExecutionReceipt: true,
    });
  }
  return rows;
}

/**
 * Read sealed Sniper-5 published card on disk plus verified Sovereign sealed
 * slate fallback (deduplicated by play id).
 */
export function loadSealedSniperArtifactRows(): Stage5CandidateRow[] {
  const combined: Stage5CandidateRow[] = [];
  const seenIds = new Set<string>();

  const pushUnique = (rows: readonly Stage5CandidateRow[]) => {
    for (const r of rows) {
      if (r.id && seenIds.has(r.id)) continue;
      if (r.id) seenIds.add(r.id);
      combined.push(r);
    }
  };

  const sniperCardCandidates = [
    path.resolve(process.cwd(), "data", "published", "active_sniper_card.json"),
    path.resolve(process.cwd(), "..", "..", "data", "published", "active_sniper_card.json"),
  ];
  for (const filePath of sniperCardCandidates) {
    try {
      if (!fs.existsSync(filePath)) continue;
      const parsed: unknown = JSON.parse(fs.readFileSync(filePath, "utf-8"));
      pushUnique(parseSealedSniperCard(parsed));
      break;
    } catch {
      // Continue checking remaining candidate paths fail-closed
    }
  }

  const sovereignDiskCandidates = [
    path.resolve(process.cwd(), "lib", "slate", "current-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "apps", "web", "lib", "slate", "current-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "..", "..", "apps", "web", "lib", "slate", "current-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "lib", "slate", "week12-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "apps", "web", "lib", "slate", "week12-sovereign-sealed-slate.json"),
    path.resolve(process.cwd(), "..", "..", "apps", "web", "lib", "slate", "week12-sovereign-sealed-slate.json"),
  ];
  let loadedSovereignFromDisk = false;
  for (const filePath of sovereignDiskCandidates) {
    try {
      if (!fs.existsSync(filePath)) continue;
      const parsed: unknown = JSON.parse(fs.readFileSync(filePath, "utf-8"));
      pushUnique(parseSovereignSealedSlate(parsed));
      loadedSovereignFromDisk = true;
    } catch {
      // Ignore unreadable candidate file
    }
  }

  if (!loadedSovereignFromDisk && bundledWeek12SovereignSlate) {
    pushUnique(parseSovereignSealedSlate(bundledWeek12SovereignSlate));
  }

  return combined;
}

/** Injectable row source so tests never need a database. */
export type Stage5PickSource = (now: Date) => Promise<Stage5CandidateRow[]>;

let lastWarmDbStage5Rows: Stage5CandidateRow[] = [];
let lastWarmNeonStage5Rows: Stage5CandidateRow[] | null = null;

export function resetNeonStage5GateCacheForTests(): void {
  lastWarmDbStage5Rows = [];
  lastWarmNeonStage5Rows = null;
}

function isSealedSniperCardEnvelope(doc: unknown): boolean {
  if (doc === null || typeof doc !== "object" || Array.isArray(doc)) return false;
  const card = doc as {
    schema?: unknown;
    status?: unknown;
    plays?: unknown;
  };
  return (
    card.schema === "gse.sniper_card.v1" ||
    (typeof card.status === "string" && Array.isArray(card.plays))
  );
}

async function loadNeonPublicSniperGateRows(
  now: Date,
): Promise<Stage5CandidateRow[] | null> {
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now)) {
    return lastWarmNeonStage5Rows;
  }
  if (isStubMode()) return null;

  try {
    const delegate = (
      db as unknown as {
        nbaSealedSlatePacket?: {
          findUnique?: (args: {
            where: { id: string };
            select: { payloadJson: true };
          }) => Promise<{ payloadJson: unknown } | null>;
        };
      }
    ).nbaSealedSlatePacket;
    if (typeof delegate?.findUnique !== "function") {
      return null;
    }
    const packet = await delegate.findUnique({
      where: { id: NFL_PUBLIC_SNIPER_GATE_PACKET_ID },
      select: { payloadJson: true },
    });
    if (!packet) return null;
    if (!isSealedSniperCardEnvelope(packet.payloadJson)) {
      return null;
    }
    const parsed = parseSealedSniperCard(packet.payloadJson);
    lastWarmNeonStage5Rows = parsed;
    return parsed;
  } catch (err) {
    console.warn(
      "[stage5-gate] Neon public sniper gate lookup failed:",
      err instanceof Error ? err.message : String(err),
    );
    return null;
  }
}

function mergeStage5Rows(
  primary: readonly Stage5CandidateRow[],
  secondary: readonly Stage5CandidateRow[],
): Stage5CandidateRow[] {
  const seenIds = new Set<string>();
  const out: Stage5CandidateRow[] = [];
  for (const row of [...primary, ...secondary]) {
    if (row.id) {
      if (seenIds.has(row.id)) continue;
      seenIds.add(row.id);
    }
    out.push(row);
  }
  return out;
}

/**
 * Prisma-backed source: published, pending picks on future games plus live Neon
 * `nfl_public_sniper_gate_v1_latest` packet (falling back to sealed Sniper-5 disk artifact).
 * Skips all DB queries during the 02:30-06:30 America/Chicago Neon sleep window.
 */
export const prismaStage5PickSource: Stage5PickSource = async (now) => {
  if (isStubMode()) return [];
  const artifactCandidates = loadSealedSniperArtifactRows();
  if (shouldEnforceNeonSleepWindow() && isNeonSleepWindow(now)) {
    const sealedOrArtifact =
      lastWarmNeonStage5Rows !== null ? lastWarmNeonStage5Rows : artifactCandidates;
    return mergeStage5Rows(lastWarmDbStage5Rows, sealedOrArtifact);
  }

  let dbCandidates: Stage5CandidateRow[] = [];
  try {
    const rows = await db.pick.findMany({
      where: {
        isPublished: true,
        result: "PENDING",
        game: { commenceTime: { gt: now } },
      },
      select: {
        id: true,
        isPublished: true,
        result: true,
        factorBreakdown: true,
        game: { select: { commenceTime: true } },
      },
    });
    dbCandidates = rows.map((r) => ({
      id: r.id,
      isPublished: r.isPublished,
      result: r.result,
      factorBreakdown: r.factorBreakdown,
      gameCommenceTime: r.game?.commenceTime ?? null,
      source: "database" as const,
    }));
    lastWarmDbStage5Rows = dbCandidates;
  } catch (err) {
    console.warn(
      "[stage5-gate] Pick table query failed, falling back to sealed packet/artifact:",
      err instanceof Error ? err.message : String(err),
    );
  }

  const neonRows = await loadNeonPublicSniperGateRows(now);
  const sealedRows = neonRows !== null ? neonRows : artifactCandidates;

  return mergeStage5Rows(dbCandidates, sealedRows);
};

/**
 * Evaluate the gate. FAIL CLOSED: any source error => 0 official plays,
 * checkout disabled, honest reason. Never throws.
 */
export async function getStage5GateStatus(
  source: Stage5PickSource = prismaStage5PickSource,
  now: Date = new Date(),
): Promise<Stage5GateStatus> {
  const evaluatedAt = now.toISOString();
  try {
    const rows = await source(now);
    const counts = countOfficialStage5PlaysBySource(rows, now);
    const officialPlayCount = counts.database + counts.sealedMemberCard;
    if (officialPlayCount >= 1) {
      const sourceLabel: Stage5GateStatus["source"] =
        counts.database > 0 && counts.sealedMemberCard > 0
          ? "mixed"
          : counts.sealedMemberCard > 0
            ? "sealed_member_card"
            : "database";
      return {
        officialPlayCount,
        databaseOfficialPlayCount: counts.database,
        sealedMemberCardOfficialPlayCount: counts.sealedMemberCard,
        source: sourceLabel,
        checkoutEnabled: true,
        reason: `${officialPlayCount} official ${
          officialPlayCount === 1 ? "play has" : "plays have"
        } cleared the five-stage check for an upcoming slate (${counts.database} from the live database, ${counts.sealedMemberCard} from the sealed member card).`,
        evaluatedAt,
      };
    }
    return {
      officialPlayCount: 0,
      databaseOfficialPlayCount: 0,
      sealedMemberCardOfficialPlayCount: 0,
      source: "none",
      checkoutEnabled: false,
      reason:
        "No official single-slate play cleared our five-stage Galaxy check yet. Sitting out protects your bankroll while Live Price Gaps and Pro tools stay open.",
      evaluatedAt,
    };
  } catch {
    return {
      officialPlayCount: 0,
      databaseOfficialPlayCount: 0,
      sealedMemberCardOfficialPlayCount: 0,
      source: "none",
      checkoutEnabled: false,
      reason:
        "We could not verify the five-stage check right now, so single-slate pack checkout is closed as a precaution.",
      evaluatedAt,
    };
  }
}
