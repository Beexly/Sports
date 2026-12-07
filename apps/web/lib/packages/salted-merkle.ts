import crypto from "node:crypto";

export const SALTED_MERKLE_SCHEMA_V2 = "gse_merkle_slate_commitment_v2";
export const LEGACY_MERKLE_SCHEMA_V1 = "gse_merkle_slate_commitment_v1";

const SALT_HEX_RE = /^[0-9a-f]{32,}$/;
const SHA256_HEX_RE = /^[0-9a-f]{64}$/;

export interface PickCommitmentInput {
  readonly pickId?: unknown;
  readonly id?: unknown;
  readonly gameId?: unknown;
  readonly matchup?: unknown;
  readonly market?: unknown;
  readonly selection?: unknown;
  readonly recommended?: unknown;
  readonly lockLine?: unknown;
  readonly line?: unknown;
  readonly lockPrice?: unknown;
  readonly americanOdds?: unknown;
  readonly american_odds?: unknown;
  readonly grade?: unknown;
  readonly tier?: unknown;
  readonly kickoff_utc?: unknown;
  readonly kickoffUtc?: unknown;
  readonly kickoffAt?: unknown;
}

export interface SaltedMerkleLeaf {
  readonly pickId: string;
  readonly contentHash: string;
  readonly frozenAt: string;
  readonly kickoffAt: string | null;
  readonly grade: string;
  readonly canonicalPayload?: string;
}

export interface SaltedMerkleCommitment {
  readonly schema: string;
  readonly slateKey: string;
  readonly frozenAtUtc: string;
  readonly committed_count?: number;
  readonly merkle_root: string;
  readonly leaves: readonly SaltedMerkleLeaf[];
}

export interface SaltedMerkleVerificationResult {
  readonly valid: boolean;
  readonly schema?: string;
  readonly merkle_root?: string;
  readonly committed_count?: number;
  readonly reason?: string;
}

function sha256Hex(message: string): string {
  return crypto.createHash("sha256").update(message, "utf8").digest("hex");
}

function formatScalar(val: unknown): string {
  if (val === null || val === undefined) return "";
  if (typeof val === "boolean") return val ? "true" : "false";
  if (typeof val === "number") {
    if (!Number.isFinite(val)) return String(val);
    return Number.isInteger(val) ? String(Math.trunc(val)) : String(val);
  }
  return String(val);
}

export function normalizeSaltHex(saltHex: unknown): string {
  if (typeof saltHex !== "string") {
    throw new Error("Salted Merkle leaf requires hex string salt (>= 32 hex chars).");
  }
  const cleaned = saltHex.trim().toLowerCase();
  if (!SALT_HEX_RE.test(cleaned)) {
    throw new Error(
      "Invalid Merkle leaf salt: must be at least 32 hex characters (128 bits).",
    );
  }
  return cleaned;
}

export function resolvePickId(
  pick: PickCommitmentInput | Record<string, unknown>,
  fallbackIdx?: number,
  slateKey = "nfl_sniper_card",
): string {
  const raw = pick.pickId ?? pick.id;
  if (raw !== undefined && raw !== null && String(raw).trim()) {
    return String(raw).trim();
  }
  if (fallbackIdx !== undefined) {
    return `${slateKey}_${fallbackIdx + 1}`;
  }
  return "";
}

export function canonicalizePickPayload(
  pick: PickCommitmentInput | Record<string, unknown>,
): string {
  const gameId = String(pick.gameId ?? pick.matchup ?? "");
  const market = String(pick.market ?? "");
  const selection = String(pick.selection ?? pick.recommended ?? "");
  const rawLine = pick.lockLine !== undefined && pick.lockLine !== null ? pick.lockLine : pick.line;
  const rawOdds =
    pick.lockPrice !== undefined && pick.lockPrice !== null
      ? pick.lockPrice
      : pick.americanOdds !== undefined && pick.americanOdds !== null
        ? pick.americanOdds
        : pick.american_odds;
  const grade = String(pick.grade ?? pick.tier ?? "STRONG_PLAY");
  const kickoff = String(pick.kickoff_utc ?? pick.kickoffUtc ?? pick.kickoffAt ?? "");
  return [
    gameId,
    market,
    selection,
    formatScalar(rawLine),
    formatScalar(rawOdds),
    grade,
    kickoff,
  ].join("|");
}

export function computeV1LeafHash(
  pickId: string,
  canonicalPayload: string | Record<string, unknown>,
): string {
  const canon =
    typeof canonicalPayload === "string"
      ? canonicalPayload
      : canonicalizePickPayload(canonicalPayload);
  return sha256Hex(`leaf:${pickId}:${canon}`);
}

export function computeSaltedLeafHash(
  pickId: string,
  saltHex: string,
  canonicalPayload: string | Record<string, unknown>,
): string {
  if (!String(pickId ?? "").trim()) {
    throw new Error("pickId is required for salted Merkle leaf hash.");
  }
  const normSalt = normalizeSaltHex(saltHex);
  const canon =
    typeof canonicalPayload === "string"
      ? canonicalPayload
      : canonicalizePickPayload(canonicalPayload);
  return sha256Hex(`leaf_v2:${pickId}:${normSalt}:${canon}`);
}

export function computeMerkleRoot(leafHashes: readonly string[]): string {
  if (leafHashes.length === 0) {
    return sha256Hex("empty-slate");
  }
  let layer = leafHashes.map((h) => String(h).trim().toLowerCase());
  while (layer.length > 1) {
    const next: string[] = [];
    for (let i = 0; i < layer.length; i += 2) {
      const left = layer[i]!;
      const right = i + 1 < layer.length ? layer[i + 1]! : layer[i]!;
      next.push(sha256Hex(`node:${left}:${right}`));
    }
    layer = next;
  }
  return layer[0]!;
}

export function buildPublicSaltedCommitment(params: {
  readonly plays: readonly Record<string, unknown>[];
  readonly salts: Readonly<Record<string, string>>;
  readonly frozenAtUtc: string;
  readonly slateKey?: string;
}): SaltedMerkleCommitment {
  const slateKey = params.slateKey ?? "nfl_sniper_card";
  const frozenMs = Date.parse(params.frozenAtUtc);
  if (!Number.isFinite(frozenMs)) {
    throw new Error(`Invalid frozenAtUtc timestamp: ${params.frozenAtUtc}`);
  }

  const leaves: SaltedMerkleLeaf[] = [];
  const leafHashes: string[] = [];

  for (let idx = 0; idx < params.plays.length; idx += 1) {
    const play = params.plays[idx]!;
    const pickId = resolvePickId(play, idx, slateKey);
    const kickRaw = play["kickoff_utc"] ?? play["kickoffUtc"] ?? play["kickoffAt"];
    if (typeof kickRaw === "string" && kickRaw.trim()) {
      const kickMs = Date.parse(kickRaw);
      if (Number.isFinite(kickMs) && frozenMs >= kickMs) {
        throw new Error(
          `Pre-kickoff violation on ${pickId}: frozenAt (${params.frozenAtUtc}) >= kickoff (${kickRaw}).`,
        );
      }
    }
    const salt = params.salts[pickId];
    if (!salt) {
      throw new Error(`Missing per-pick salt for ${pickId}.`);
    }
    const canon = canonicalizePickPayload(play);
    const contentHash = computeSaltedLeafHash(pickId, salt, canon);
    leafHashes.push(contentHash);
    leaves.push({
      pickId,
      contentHash,
      frozenAt: params.frozenAtUtc,
      kickoffAt: typeof kickRaw === "string" && kickRaw ? kickRaw : null,
      grade: String(play["grade"] ?? play["tier"] ?? "STRONG_PLAY"),
    });
  }

  const merkleRoot = computeMerkleRoot(leafHashes);
  return {
    schema: SALTED_MERKLE_SCHEMA_V2,
    slateKey,
    frozenAtUtc: params.frozenAtUtc,
    committed_count: leaves.length,
    merkle_root: merkleRoot,
    leaves,
  };
}

export function verifySaltedMerkleCommitment(
  commitment: Record<string, unknown> | SaltedMerkleCommitment | null | undefined,
  plays: readonly Record<string, unknown>[],
  salts?: Readonly<Record<string, unknown>> | null,
): SaltedMerkleVerificationResult {
  if (!commitment || typeof commitment !== "object") {
    return { valid: false, reason: "MISSING_COMMITMENT" };
  }
  const c = commitment as Record<string, unknown>;
  const schema = String(c["schema"] ?? "").trim();
  if (schema !== SALTED_MERKLE_SCHEMA_V2 && schema !== LEGACY_MERKLE_SCHEMA_V1) {
    return { valid: false, reason: `UNSUPPORTED_SCHEMA:${schema || "MISSING"}` };
  }

  const rawRoot = String(c["merkle_root"] ?? "").trim().toLowerCase();
  if (!SHA256_HEX_RE.test(rawRoot)) {
    return { valid: false, reason: "INVALID_MERKLE_ROOT_FORMAT" };
  }

  const leaves = c["leaves"];
  if (!Array.isArray(leaves) || leaves.length === 0) {
    return { valid: false, reason: "EMPTY_COMMITMENT_LEAVES" };
  }

  const committedCount = c["committed_count"];
  if (committedCount !== undefined && Number(committedCount) !== leaves.length) {
    return { valid: false, reason: "COMMITTED_COUNT_MISMATCH" };
  }

  if (plays.length !== leaves.length) {
    return { valid: false, reason: `PLAY_COUNT_MISMATCH:${plays.length}!=${leaves.length}` };
  }

  const playsById = new Map<string, Record<string, unknown>>();
  for (const p of plays) {
    const pid = resolvePickId(p);
    if (!pid) {
      return { valid: false, reason: "PLAY_MISSING_PICK_ID" };
    }
    if (playsById.has(pid)) {
      return { valid: false, reason: `DUPLICATE_PLAY_PICK_ID:${pid}` };
    }
    playsById.set(pid, p);
  }

  const leafHashes: string[] = [];
  for (const rawLeaf of leaves) {
    if (!rawLeaf || typeof rawLeaf !== "object" || Array.isArray(rawLeaf)) {
      return { valid: false, reason: "MALFORMED_LEAF" };
    }
    const leaf = rawLeaf as Record<string, unknown>;
    const pid = String(leaf["pickId"] ?? "").trim();
    const expectedHash = String(leaf["contentHash"] ?? "").trim().toLowerCase();
    if (!pid || !SHA256_HEX_RE.test(expectedHash)) {
      return { valid: false, reason: `INVALID_LEAF_ENTRY:${pid}` };
    }
    const play = playsById.get(pid);
    if (!play) {
      return { valid: false, reason: `MISSING_PLAY_FOR_LEAF:${pid}` };
    }
    const canon = canonicalizePickPayload(play);

    let actualHash: string;
    if (schema === SALTED_MERKLE_SCHEMA_V2) {
      if (!salts || typeof salts !== "object" || !(pid in salts)) {
        return { valid: false, reason: `MISSING_SALT:${pid}` };
      }
      try {
        actualHash = computeSaltedLeafHash(pid, String(salts[pid] ?? ""), canon);
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        return { valid: false, reason: `INVALID_SALT:${pid}:${msg}` };
      }
    } else {
      const storedCanon = leaf["canonicalPayload"];
      if (typeof storedCanon === "string" && storedCanon !== canon) {
        return { valid: false, reason: `CANONICAL_PAYLOAD_MISMATCH:${pid}` };
      }
      actualHash = computeV1LeafHash(pid, canon);
    }

    if (actualHash !== expectedHash) {
      return { valid: false, reason: `LEAF_HASH_MISMATCH:${pid}` };
    }
    leafHashes.push(actualHash);
  }

  const computedRoot = computeMerkleRoot(leafHashes);
  if (computedRoot !== rawRoot) {
    return { valid: false, reason: "MERKLE_ROOT_MISMATCH" };
  }

  return {
    valid: true,
    schema,
    merkle_root: computedRoot,
    committed_count: leaves.length,
  };
}
