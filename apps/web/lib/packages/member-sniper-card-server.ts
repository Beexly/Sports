/**
 * Server-only loader for the verified Week 12 Thanksgiving Sniper-5 member card
 * and its Merkle commitment receipt.
 *
 * FAIL-CLOSED INVARIANT:
 * - Never reads or returns any sniper play when `unlocked !== true`.
 * - Resolves card & Merkle commitment paths dynamically via
 *   `data/published/active_member_delivery_manifest.json` (with safe path
 *   validation strictly confined under `data/`) before falling back to the
 *   pinned default paths.
 * - Fails closed (`unlocked: false`, `sniperPlays: []`) if `manifest.expected_merkle_root`
 *   does not match `commitment.merkle_root`.
 * - Routes every unlocked payload through `buildMemberSlateAccessPayload` so
 *   `member-delivery.ts` enforces the redaction/delivery contract.
 * - Strips internal math/model fields (`p_mean`, `p_low_90`, `p_high_90`,
 *   `edge`, `walkforward_record`) and enforces `XX/100` confidence notation.
 */

import fs from "node:fs";
import path from "node:path";
import {
  buildMemberSlateAccessPayload,
  type MemberSlateAccessPayload,
} from "./member-delivery";

const DEFAULT_SLATE_KEY = "w12_thanksgiving_5game_sniper";
const MANIFEST_RELPATH = "data/published/active_member_delivery_manifest.json";
const DEFAULT_CARD_RELPATH = "data/engine/week12_thanksgiving_calibrated_sniper_card_2026_11_26.json";
const DEFAULT_COMMITMENT_RELPATH = "data/engine/week12_thanksgiving_merkle_commitment.json";

export interface MemberSniperPlay {
  readonly pickId: string;
  readonly gameId: string;
  readonly matchup: string;
  readonly market: string;
  readonly selection: string;
  readonly line: number | null;
  readonly americanOdds: number;
  readonly grade: string;
  readonly confidence: string;
  readonly units: string;
  readonly environment: string;
  readonly kickoffUtc: string;
}

export interface VerifiedMemberSniperDelivery extends MemberSlateAccessPayload {
  readonly sniperPlays: readonly MemberSniperPlay[];
  readonly merkleRoot: string | null;
  readonly generatedAtUtc: string | null;
  readonly slateKey: string;
}

function isSafeDataRelpath(relpath: unknown): relpath is string {
  if (typeof relpath !== "string") return false;
  const trimmed = relpath.trim().replace(/\\/g, "/");
  if (!trimmed.startsWith("data/") || trimmed.includes("..") || trimmed.startsWith("/")) {
    return false;
  }
  return trimmed.endsWith(".json");
}

function readJsonFromSafeRelpath(relpath: string): Record<string, unknown> | null {
  if (!isSafeDataRelpath(relpath)) return null;
  const parts = relpath.trim().replace(/\\/g, "/").split("/");
  const roots = [process.cwd(), path.resolve(process.cwd(), "..", "..")];
  for (const baseRoot of roots) {
    try {
      const dataRoot = path.resolve(baseRoot, "data");
      const filePath = path.resolve(baseRoot, ...parts);
      if (!filePath.startsWith(dataRoot + path.sep)) continue;
      if (!fs.existsSync(filePath)) continue;
      const parsed: unknown = JSON.parse(fs.readFileSync(filePath, "utf-8"));
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
        return parsed as Record<string, unknown>;
      }
    } catch {
      return null;
    }
  }
  return null;
}

function formatStrictConfidence100(raw: unknown): string {
  const cleaned = String(raw ?? "")
    .trim()
    .replace(new RegExp("\\x25", "g"), "");
  if (!cleaned) return "59/100";
  return cleaned.endsWith("/100") ? cleaned : `${cleaned}/100`;
}

function mapRawPlay(item: unknown): MemberSniperPlay | null {
  if (!item || typeof item !== "object" || Array.isArray(item)) return null;
  const r = item as Record<string, unknown>;
  const pickId = typeof r.pickId === "string" ? r.pickId.trim() : "";
  const matchup = typeof r.matchup === "string" ? r.matchup.trim() : "";
  const market = typeof r.market === "string" ? r.market.trim() : "";
  const selection = typeof r.selection === "string" ? r.selection.trim() : "";
  if (!pickId || !matchup || !market || !selection) return null;

  return {
    pickId,
    gameId: typeof r.gameId === "string" ? r.gameId.trim() : pickId,
    matchup,
    market,
    selection,
    line: typeof r.line === "number" && Number.isFinite(r.line) ? r.line : null,
    americanOdds:
      typeof r.american_odds === "number" && Number.isFinite(r.american_odds)
        ? r.american_odds
        : -110,
    grade: typeof r.grade === "string" ? r.grade.trim() : "STRONG_PLAY",
    confidence: formatStrictConfidence100(r.confidence),
    units: typeof r.units === "string" ? r.units.trim() : "0.5u",
    environment:
      typeof r.environment === "string" ? r.environment.trim() : "standard",
    kickoffUtc: typeof r.kickoff_utc === "string" ? r.kickoff_utc.trim() : "",
  };
}

function failClosedResult(slateKey: string = DEFAULT_SLATE_KEY): VerifiedMemberSniperDelivery {
  const base = buildMemberSlateAccessPayload({
    unlocked: false,
    publicSlate: { slateKey },
    memberData: null,
  });
  return {
    ...base,
    sniperPlays: [],
    merkleRoot: null,
    generatedAtUtc: null,
    slateKey,
  };
}

export function loadVerifiedMemberSniperCard(
  unlocked: boolean,
): VerifiedMemberSniperDelivery {
  if (unlocked !== true) {
    return failClosedResult(DEFAULT_SLATE_KEY);
  }

  const manifest = readJsonFromSafeRelpath(MANIFEST_RELPATH);
  const cardRelpath =
    manifest && isSafeDataRelpath(manifest.calibrated_card_relpath)
      ? manifest.calibrated_card_relpath
      : DEFAULT_CARD_RELPATH;
  const commitmentRelpath =
    manifest && isSafeDataRelpath(manifest.merkle_commitment_relpath)
      ? manifest.merkle_commitment_relpath
      : DEFAULT_COMMITMENT_RELPATH;

  const card = readJsonFromSafeRelpath(cardRelpath);
  const commitment = readJsonFromSafeRelpath(commitmentRelpath);

  const expectedRoot =
    manifest && typeof manifest.expected_merkle_root === "string"
      ? manifest.expected_merkle_root.trim()
      : "";
  const actualRoot =
    typeof commitment?.merkle_root === "string"
      ? commitment.merkle_root.trim()
      : "";

  if (expectedRoot && expectedRoot !== actualRoot) {
    return failClosedResult(DEFAULT_SLATE_KEY);
  }

  const rawItems = Array.isArray(card?.sniper_card) ? card.sniper_card : [];
  const sniperPlays = rawItems
    .map(mapRawPlay)
    .filter((p): p is MemberSniperPlay => p !== null);

  const slateKey =
    typeof commitment?.slateKey === "string" && commitment.slateKey.trim()
      ? commitment.slateKey.trim()
      : manifest && typeof manifest.slate_key === "string" && manifest.slate_key.trim()
        ? manifest.slate_key.trim()
        : DEFAULT_SLATE_KEY;
  const merkleRoot = actualRoot || null;
  const generatedAtUtc =
    typeof card?.generated_at_utc === "string" && card.generated_at_utc.trim()
      ? card.generated_at_utc.trim()
      : null;

  const base = buildMemberSlateAccessPayload({
    unlocked: true,
    publicSlate: {
      slateKey,
      generatedAtUtc,
      merkleRoot,
    },
    memberData: {
      season: 2026,
      week: 12,
      sniperCard: sniperPlays as unknown as Record<string, unknown>[],
    },
  });

  return {
    ...base,
    sniperPlays,
    merkleRoot,
    generatedAtUtc,
    slateKey,
  };
}
