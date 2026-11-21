import crypto from "node:crypto";
import type { TerminalV2Interval, TerminalV2TierId } from "@/lib/pricing/terminal-v2-tiers";

export const GSE_ENT_V2_COOKIE_NAME = "gse_ent_v2";
export const GSE_ENT_V2_TTL_SECONDS = 900; // 15 minutes

export interface GseEntitlementCookiePayload {
  userId: string;
  tier: TerminalV2TierId;
  interval: TerminalV2Interval;
  status: "ACTIVE" | "PAST_DUE_GRACE" | "CANCELED" | "REVOKED";
  exp: number;
}

function getCookieSecret(secretOverride?: string): string {
  const raw =
    secretOverride ??
    process.env["GSE_ENT_V2_COOKIE_SECRET"] ??
    process.env["NEXTAUTH_SECRET"] ??
    (process.env["NODE_ENV"] === "production" ? "" : "gse-dev-entitlement-cookie-secret-v2");
  if (!raw || raw.trim().length < 16) {
    throw new Error("GSE_ENT_V2_COOKIE_SECRET is missing or too short");
  }
  return raw;
}

export function signGseEntV2Cookie(
  payload: Omit<GseEntitlementCookiePayload, "exp">,
  opts?: { nowSec?: number; ttlSec?: number; secret?: string },
): string {
  const nowSec = opts?.nowSec ?? Math.floor(Date.now() / 1000);
  const ttlSec = opts?.ttlSec ?? GSE_ENT_V2_TTL_SECONDS;
  const full: GseEntitlementCookiePayload = {
    ...payload,
    exp: nowSec + ttlSec,
  };
  const bodyB64 = Buffer.from(JSON.stringify(full), "utf8").toString("base64url");
  const sigB64 = crypto
    .createHmac("sha256", Buffer.from(getCookieSecret(opts?.secret), "utf8"))
    .update(bodyB64, "utf8")
    .digest("base64url");
  return `${bodyB64}.${sigB64}`;
}

export function verifyGseEntV2Cookie(
  token: string | undefined | null,
  opts?: { nowSec?: number; secret?: string; isRevoked?: (userId: string) => boolean },
): GseEntitlementCookiePayload | null {
  if (!token || !token.includes(".")) return null;
  const [bodyB64, sigB64] = token.split(".", 2);
  if (!bodyB64 || !sigB64) return null;

  let expectedSig: Buffer;
  let actualSig: Buffer;
  try {
    expectedSig = crypto
      .createHmac("sha256", Buffer.from(getCookieSecret(opts?.secret), "utf8"))
      .update(bodyB64, "utf8")
      .digest();
    actualSig = Buffer.from(sigB64, "base64url");
  } catch {
    return null;
  }

  if (expectedSig.length !== actualSig.length || !crypto.timingSafeEqual(expectedSig, actualSig)) {
    return null;
  }

  try {
    const parsed = JSON.parse(Buffer.from(bodyB64, "base64url").toString("utf8")) as GseEntitlementCookiePayload;
    const nowSec = opts?.nowSec ?? Math.floor(Date.now() / 1000);
    if (!parsed.userId || !Number.isFinite(parsed.exp) || parsed.exp <= nowSec) {
      return null;
    }
    if (parsed.status === "REVOKED" || opts?.isRevoked?.(parsed.userId)) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}
