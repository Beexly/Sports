/**
 * Server-side Google Identity Services (GIS) ID token verifier.
 *
 * Implements fail-closed RFC 7515/7519 verification against Google's public
 * JWKs using Node's native crypto module:
 *   - RS256 cryptographic signature verification
 *   - iss in {"https://accounts.google.com", "accounts.google.com"}
 *   - exact aud match to configured Google OAuth Client ID
 *   - exp and iat lifetime checks with bounded clock skew
 *   - constant-time nonce replay check against HttpOnly server cookie
 *   - email_verified === true and plain-ASCII email normalization
 *   - optional Google Workspace hd hosted-domain enforcement (403 on mismatch)
 */
import {
  createPublicKey,
  createVerify,
  timingSafeEqual,
  type JsonWebKey as NodeJsonWebKey,
} from "node:crypto";
import { canonicalEmail, isAsciiEmail } from "@/lib/auth/email-guard";

export const GOOGLE_JWKS_URL = "https://www.googleapis.com/oauth2/v3/certs";
export const GOOGLE_ISSUERS: ReadonlySet<string> = new Set([
  "https://accounts.google.com",
  "accounts.google.com",
]);

const JWKS_CACHE_TTL_MS = 300_000;
const MAX_TOKEN_AGE_SEC = 3600;

export interface GoogleJwk extends NodeJsonWebKey {
  readonly kid?: string;
  readonly kty: string;
  readonly alg?: string;
  readonly n?: string;
  readonly e?: string;
  readonly use?: string;
}

export interface VerifyGoogleIdTokenOptions {
  readonly expectedClientId: string;
  readonly expectedNonce: string;
  readonly expectedHostedDomain?: string | null;
  readonly jwks?: ReadonlyArray<GoogleJwk>;
  readonly fetchImpl?: typeof fetch;
  readonly nowSec?: number;
  readonly clockSkewSec?: number;
}

export interface VerifiedGoogleIdentity {
  readonly sub: string;
  readonly email: string;
  readonly emailVerified: true;
  readonly name: string | null;
  readonly picture: string | null;
  readonly hd: string | null;
  readonly issuer: string;
  readonly audience: string;
  readonly issuedAt: number;
  readonly expiresAt: number;
}

export class GoogleIdTokenVerificationError extends Error {
  readonly statusCode: 401 | 403;

  constructor(message: string, statusCode: 401 | 403 = 401) {
    super(message);
    this.name = "GoogleIdTokenVerificationError";
    this.statusCode = statusCode;
  }
}

let cachedJwks: ReadonlyArray<GoogleJwk> | null = null;
let cachedJwksFetchedAtMs = 0;

export function clearGoogleJwksCache(): void {
  cachedJwks = null;
  cachedJwksFetchedAtMs = 0;
}

function base64UrlDecode(segment: string): Buffer {
  if (!/^[A-Za-z0-9_-]+$/.test(segment)) {
    throw new GoogleIdTokenVerificationError("Malformed Google ID token base64url segment.", 401);
  }
  const pad = segment.length % 4 === 0 ? "" : "=".repeat(4 - (segment.length % 4));
  const b64 = segment.replace(/-/g, "+").replace(/_/g, "/") + pad;
  return Buffer.from(b64, "base64");
}

function parseJsonSegment<T>(segment: string, label: string): T {
  try {
    return JSON.parse(base64UrlDecode(segment).toString("utf8")) as T;
  } catch (err) {
    if (err instanceof GoogleIdTokenVerificationError) {
      throw err;
    }
    throw new GoogleIdTokenVerificationError(`Malformed Google ID token ${label} JSON.`, 401);
  }
}

function constantTimeEquals(a: string, b: string): boolean {
  const bufA = Buffer.from(a, "utf8");
  const bufB = Buffer.from(b, "utf8");
  if (bufA.length !== bufB.length) {
    return false;
  }
  return timingSafeEqual(bufA, bufB);
}

async function fetchGoogleJwks(fetchImpl: typeof fetch): Promise<ReadonlyArray<GoogleJwk>> {
  const res = await fetchImpl(GOOGLE_JWKS_URL, {
    signal: AbortSignal.timeout(10_000),
  });
  if (!res.ok) {
    throw new GoogleIdTokenVerificationError(
      `Failed to fetch Google JWKS: HTTP ${res.status}`,
      401,
    );
  }
  const body = (await res.json()) as { keys?: unknown };
  if (!Array.isArray(body.keys)) {
    throw new GoogleIdTokenVerificationError("Invalid Google JWKS payload.", 401);
  }
  return body.keys as GoogleJwk[];
}

async function resolveGoogleKey(
  kid: string,
  options: VerifyGoogleIdTokenOptions,
): Promise<GoogleJwk> {
  if (options.jwks) {
    const matched = options.jwks.find((k) => k.kid === kid);
    if (!matched) {
      throw new GoogleIdTokenVerificationError(
        `No matching Google JWK found for kid "${kid}".`,
        401,
      );
    }
    return matched;
  }

  if (options.fetchImpl) {
    const keys = await fetchGoogleJwks(options.fetchImpl);
    const matched = keys.find((k) => k.kid === kid);
    if (!matched) {
      throw new GoogleIdTokenVerificationError(
        `No matching Google JWK found for kid "${kid}".`,
        401,
      );
    }
    return matched;
  }

  const nowMs = Date.now();
  if (cachedJwks && nowMs - cachedJwksFetchedAtMs < JWKS_CACHE_TTL_MS) {
    const cachedMatch = cachedJwks.find((k) => k.kid === kid);
    if (cachedMatch) {
      return cachedMatch;
    }
  }

  const freshKeys = await fetchGoogleJwks(fetch);
  cachedJwks = freshKeys;
  cachedJwksFetchedAtMs = nowMs;
  const freshMatch = freshKeys.find((k) => k.kid === kid);
  if (!freshMatch) {
    throw new GoogleIdTokenVerificationError(
      `No matching Google JWK found for kid "${kid}".`,
      401,
    );
  }
  return freshMatch;
}

export async function verifyGoogleIdToken(
  idToken: string | null | undefined,
  options: VerifyGoogleIdTokenOptions,
): Promise<VerifiedGoogleIdentity> {
  const expectedClientId = options.expectedClientId?.trim() ?? "";
  if (!expectedClientId || expectedClientId === "dev-noop") {
    throw new GoogleIdTokenVerificationError("Google OAuth client ID is not configured.", 401);
  }

  const expectedNonce = options.expectedNonce?.trim() ?? "";
  if (!expectedNonce) {
    throw new GoogleIdTokenVerificationError("Missing server nonce for Google ID token check.", 401);
  }

  const token = idToken?.trim() ?? "";
  if (!token) {
    throw new GoogleIdTokenVerificationError("Missing Google ID token credential.", 401);
  }

  const parts = token.split(".");
  if (parts.length !== 3) {
    throw new GoogleIdTokenVerificationError("Malformed Google ID token structure.", 401);
  }
  const [headerB64, payloadB64, sigB64] = parts;
  if (!headerB64 || !payloadB64 || !sigB64) {
    throw new GoogleIdTokenVerificationError("Malformed Google ID token segments.", 401);
  }

  const header = parseJsonSegment<{ alg?: unknown; kid?: unknown }>(headerB64, "header");
  const payload = parseJsonSegment<{
    iss?: unknown;
    aud?: unknown;
    sub?: unknown;
    exp?: unknown;
    iat?: unknown;
    nonce?: unknown;
    email?: unknown;
    email_verified?: unknown;
    name?: unknown;
    picture?: unknown;
    hd?: unknown;
  }>(payloadB64, "payload");

  if (header.alg !== "RS256") {
    throw new GoogleIdTokenVerificationError(
      `Unsupported Google ID token alg "${String(header.alg)}"; expected RS256.`,
      401,
    );
  }
  if (typeof header.kid !== "string" || header.kid.trim().length === 0) {
    throw new GoogleIdTokenVerificationError("Google ID token header missing kid.", 401);
  }

  const jwk = await resolveGoogleKey(header.kid.trim(), options);
  if (jwk.kty !== "RSA" || typeof jwk.n !== "string" || typeof jwk.e !== "string") {
    throw new GoogleIdTokenVerificationError("Matching Google JWK is not a valid RSA key.", 401);
  }

  const signatureBytes = base64UrlDecode(sigB64);
  const publicKey = createPublicKey({
    key: {
      kty: "RSA",
      n: jwk.n,
      e: jwk.e,
    } as NodeJsonWebKey,
    format: "jwk",
  });
  const verifier = createVerify("RSA-SHA256");
  verifier.update(`${headerB64}.${payloadB64}`);
  verifier.end();
  if (!verifier.verify(publicKey, signatureBytes)) {
    throw new GoogleIdTokenVerificationError("Invalid Google ID token RS256 signature.", 401);
  }

  if (typeof payload.iss !== "string" || !GOOGLE_ISSUERS.has(payload.iss)) {
    throw new GoogleIdTokenVerificationError(
      `Invalid Google ID token issuer "${String(payload.iss)}".`,
      401,
    );
  }
  if (typeof payload.aud !== "string" || payload.aud !== expectedClientId) {
    throw new GoogleIdTokenVerificationError(
      `Invalid Google ID token audience "${String(payload.aud)}".`,
      401,
    );
  }

  const nowSec = options.nowSec ?? Math.floor(Date.now() / 1000);
  const skew = options.clockSkewSec ?? 30;
  if (typeof payload.exp !== "number" || !Number.isFinite(payload.exp) || nowSec > payload.exp + skew) {
    throw new GoogleIdTokenVerificationError("Google ID token is expired.", 401);
  }
  if (
    typeof payload.iat !== "number" ||
    !Number.isFinite(payload.iat) ||
    payload.iat > nowSec + skew ||
    nowSec - payload.iat > MAX_TOKEN_AGE_SEC
  ) {
    throw new GoogleIdTokenVerificationError("Google ID token iat claim is outside allowed window.", 401);
  }

  if (typeof payload.nonce !== "string" || !constantTimeEquals(payload.nonce, expectedNonce)) {
    throw new GoogleIdTokenVerificationError("Google ID token nonce mismatch or replay detected.", 401);
  }

  if (payload.email_verified !== true) {
    throw new GoogleIdTokenVerificationError("Google account email is not verified.", 401);
  }
  if (typeof payload.email !== "string" || !isAsciiEmail(payload.email)) {
    throw new GoogleIdTokenVerificationError("Google account email is missing or non-ASCII.", 401);
  }

  const sub = typeof payload.sub === "string" ? payload.sub.trim() : "";
  if (!sub) {
    throw new GoogleIdTokenVerificationError("Google ID token missing sub claim.", 401);
  }

  const hd = typeof payload.hd === "string" && payload.hd.trim().length > 0 ? payload.hd.trim() : null;
  const expectedHd = options.expectedHostedDomain?.trim() ?? "";
  if (expectedHd.length > 0) {
    if (!hd || hd.toLowerCase() !== expectedHd.toLowerCase()) {
      throw new GoogleIdTokenVerificationError("Unauthorized Google Workspace domain.", 403);
    }
  }

  return {
    sub,
    email: canonicalEmail(payload.email),
    emailVerified: true,
    name: typeof payload.name === "string" && payload.name.trim().length > 0 ? payload.name.trim() : null,
    picture:
      typeof payload.picture === "string" && payload.picture.trim().length > 0
        ? payload.picture.trim()
        : null,
    hd,
    issuer: payload.iss,
    audience: payload.aud,
    issuedAt: payload.iat,
    expiresAt: payload.exp,
  };
}
