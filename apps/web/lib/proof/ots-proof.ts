/**
 * OpenTimestamps (.ots) commitment helpers for the read-only Proof API.
 *
 * Pure module: deterministic commitment serialization over 64-hex SHA-256
 * digests (Merkle roots or receipt hashes). Reports "bitcoin-attested" ONLY
 * when a Bitcoin block-header attestation is verified in the .ots tree;
 * otherwise reports "calendar-pending" honestly.
 */

import {
  buildDetachedOts,
  bytesToHex,
  deserializeDetached,
  isBitcoinAttested,
  otsStatus,
} from "@sports/prediction-engine";

export interface OtsProofEnvelope {
  readonly digestHex: string;
  readonly otsBytes: Uint8Array;
  readonly otsHex: string;
  readonly otsBase64: string;
  readonly status: "bitcoin-attested" | "calendar-pending";
  readonly bitcoinAttested: boolean;
  readonly bitcoinBlocks: readonly number[];
  readonly pendingCalendars: readonly string[];
  readonly note: string;
}

const SHA256_HEX_RE = /^[0-9a-f]{64}$/i;

export function isValidSha256Hex(raw: string): boolean {
  return SHA256_HEX_RE.test(raw.trim());
}

/**
 * Build a deterministic, upgradeable OpenTimestamps (.ots) commitment envelope
 * for a 64-character hexadecimal SHA-256 digest.
 */
export function buildOtsProofEnvelope(digestHex: string): OtsProofEnvelope {
  const cleanHex = digestHex.trim().toLowerCase();
  if (!isValidSha256Hex(cleanHex)) {
    throw new Error("Invalid SHA-256 digestHex; expected 64 hex characters.");
  }
  const otsBytes = buildDetachedOts(cleanHex);
  const detached = deserializeDetached(otsBytes);
  const statusInfo = otsStatus(detached);
  const bitcoinAttested = isBitcoinAttested(detached);
  const status: OtsProofEnvelope["status"] = bitcoinAttested
    ? "bitcoin-attested"
    : "calendar-pending";
  const note = bitcoinAttested
    ? `Anchored to Bitcoin block header(s): ${statusInfo.bitcoin.join(", ")}.`
    : "OpenTimestamps commitment is calendar-pending; upgrade via public calendar servers to obtain a Bitcoin block-header attestation.";

  return {
    digestHex: cleanHex,
    otsBytes,
    otsHex: bytesToHex(otsBytes),
    otsBase64: Buffer.from(otsBytes).toString("base64"),
    status,
    bitcoinAttested,
    bitcoinBlocks: statusInfo.bitcoin,
    pendingCalendars: statusInfo.pendingCalendars,
    note,
  };
}
