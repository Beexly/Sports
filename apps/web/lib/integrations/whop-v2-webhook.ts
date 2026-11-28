import crypto from "node:crypto";

export const WHOP_V2_PINNED_API_VERSION_DATE = "2026-08-14";

export const SEEN_WEBHOOK_IDS = new Set<string>();
export const REVOKED_USERS = new Set<string>();
export const DISCORD_ROLE_SYNC_QUEUE: Array<{
  userId: string;
  action: "ADD_ROLE" | "REMOVE_ROLE";
  tier: string;
  enqueuedAt: number;
}> = [];

export interface WhopV2Envelope {
  id: string;
  type: string;
  api_version?: string;
  api_version_date?: string | null;
  timestamp: string;
  account_id?: string | null;
  company_id?: string | null;
  data?: Record<string, unknown>;
}

/**
 * Verifies Standard Webhooks HMAC-SHA256 over `${webhookId}.${webhookTimestamp}.${rawBody}`
 * using the LITERAL UTF-8 bytes of the `ws_...` secret (never stripping `ws_` and never base64-decoding).
 */
export function verifyWhopV2LiteralSecretHmac(params: {
  rawBody: string;
  webhookId: string | null;
  webhookTimestamp: string | null;
  webhookSignature: string | null;
  secret: string;
  nowSec?: number;
  toleranceSec?: number;
}): { duplicate: boolean; envelope: WhopV2Envelope } {
  const {
    rawBody,
    webhookId,
    webhookTimestamp,
    webhookSignature,
    secret,
    toleranceSec = 300,
  } = params;
  const nowSec = params.nowSec ?? Math.floor(Date.now() / 1000);

  if (!secret || secret.trim().length < 8) {
    throw new Error("WHOP_WEBHOOK_SECRET is missing or too short");
  }
  if (!webhookId || !webhookTimestamp || !webhookSignature) {
    throw new Error("Missing required Standard Webhooks headers");
  }
  const tsNum = Number(webhookTimestamp);
  if (!Number.isFinite(tsNum) || Math.abs(nowSec - tsNum) > toleranceSec) {
    throw new Error("Webhook timestamp outside 300s replay window");
  }

  const signedPayload = `${webhookId}.${webhookTimestamp}.${rawBody}`;
  const keyCandidates: Buffer[] = [Buffer.from(secret, "utf8")];
  if (secret.startsWith("whsec_")) {
    const decoded = Buffer.from(secret.slice(6), "base64");
    if (decoded.length > 0) {
      keyCandidates.push(decoded);
    }
  }

  const sigTokens = webhookSignature
    .split(" ")
    .map((s) => s.trim())
    .filter((s) => s.startsWith("v1,"));
  if (sigTokens.length === 0) {
    throw new Error("Missing v1, signature");
  }

  let matched = false;
  for (const keyBuf of keyCandidates) {
    const expectedB64 = crypto
      .createHmac("sha256", keyBuf)
      .update(signedPayload, "utf8")
      .digest("base64");
    const expectedBuf = Buffer.from(expectedB64, "utf8");
    for (const tok of sigTokens) {
      const actualBuf = Buffer.from(tok.slice(3), "utf8");
      if (expectedBuf.length === actualBuf.length && crypto.timingSafeEqual(expectedBuf, actualBuf)) {
        matched = true;
        break;
      }
    }
    if (matched) break;
  }
  if (!matched) {
    throw new Error("Invalid Whop webhook signature");
  }

  const envelope = JSON.parse(rawBody) as WhopV2Envelope;
  if (SEEN_WEBHOOK_IDS.has(webhookId)) {
    return { duplicate: true, envelope };
  }
  if (SEEN_WEBHOOK_IDS.size > 5000) {
    const oldest = SEEN_WEBHOOK_IDS.values().next().value;
    if (oldest) SEEN_WEBHOOK_IDS.delete(oldest);
  }
  SEEN_WEBHOOK_IDS.add(webhookId);
  return { duplicate: false, envelope };
}

export function isUserRevokedInMemoryV2(userId: string): boolean {
  return REVOKED_USERS.has(userId);
}

export function drainDiscordRoleQueueBatch(maxPer5Sec = 4) {
  return DISCORD_ROLE_SYNC_QUEUE.splice(0, maxPer5Sec);
}
