import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import { generateKeyPairSync, createSign } from "node:crypto";
import { NextRequest } from "next/server";
import { decode } from "next-auth/jwt";

const dbMocks = vi.hoisted(() => ({
  isStubMode: vi.fn<() => boolean>(() => false),
  accountFindUnique: vi.fn(),
  accountUpsert: vi.fn(),
  userFindUnique: vi.fn(),
  userCreate: vi.fn(),
  userUpdate: vi.fn(),
}));

vi.mock("@sports/db", () => ({
  isStubMode: dbMocks.isStubMode,
  db: {
    account: {
      findUnique: dbMocks.accountFindUnique,
      upsert: dbMocks.accountUpsert,
    },
    user: {
      findUnique: dbMocks.userFindUnique,
      create: dbMocks.userCreate,
      update: dbMocks.userUpdate,
    },
  },
}));

import {
  GOOGLE_JWKS_URL,
  GoogleIdTokenVerificationError,
  clearGoogleJwksCache,
  verifyGoogleIdToken,
} from "@/lib/auth/google-id-token-verifier";
import {
  NEXTAUTH_SESSION_COOKIE_SECURE,
  SIWG_NONCE_COOKIE_SECURE,
} from "@/lib/auth/siwg-session";
import { GET as googleAuthGet, POST as googleAuthPost } from "@/app/api/auth/google/route";
import { POST as logoutPost } from "@/app/api/auth/logout/route";

const CLIENT_ID = "96558622288-testclient.apps.googleusercontent.com";
const TEST_SECRET = "siwg-test-auth-secret-32-chars-minimum-value";

const { privateKey, publicKey } = generateKeyPairSync("rsa", { modulusLength: 2048 });
const exportedPublicJwk = publicKey.export({ format: "jwk" }) as {
  kty: string;
  n: string;
  e: string;
};
const TEST_KID = "test-google-rsa-key-1";
const TEST_JWK = {
  kid: TEST_KID,
  kty: "RSA",
  alg: "RS256",
  use: "sig",
  n: exportedPublicJwk.n,
  e: exportedPublicJwk.e,
};

function base64UrlEncodeJson(obj: Record<string, unknown>): string {
  return Buffer.from(JSON.stringify(obj), "utf8").toString("base64url");
}

function signTestJwt(
  payload: Record<string, unknown>,
  headerOverride: Record<string, unknown> = {},
  signingKey = privateKey,
): string {
  const header = { alg: "RS256", typ: "JWT", kid: TEST_KID, ...headerOverride };
  const encodedHeader = base64UrlEncodeJson(header);
  const encodedPayload = base64UrlEncodeJson(payload);
  const signingInput = `${encodedHeader}.${encodedPayload}`;
  const signer = createSign("RSA-SHA256");
  signer.update(signingInput);
  signer.end();
  const signature = signer.sign(signingKey).toString("base64url");
  return `${signingInput}.${signature}`;
}

function basePayload(nonce: string, overrides: Record<string, unknown> = {}): Record<string, unknown> {
  const nowSec = Math.floor(Date.now() / 1000);
  return {
    iss: "https://accounts.google.com",
    aud: CLIENT_ID,
    sub: "google-sub-12345",
    email: "Member@Example.com",
    email_verified: true,
    name: "Test Member",
    picture: "https://lh3.googleusercontent.com/a/avatar.png",
    iat: nowSec - 10,
    exp: nowSec + 300,
    nonce,
    ...overrides,
  };
}

describe("verifyGoogleIdToken cryptographic and claim checks", () => {
  it("verifies a valid RS256 Google ID token and canonicalizes email", async () => {
    const nonce = "nonce-valid-123";
    const token = signTestJwt(basePayload(nonce, { hd: "beexly.com" }));
    const verified = await verifyGoogleIdToken(token, {
      expectedClientId: CLIENT_ID,
      expectedNonce: nonce,
      expectedHostedDomain: "beexly.com",
      jwks: [TEST_JWK],
    });
    expect(verified.sub).toBe("google-sub-12345");
    expect(verified.email).toBe("member@example.com");
    expect(verified.emailVerified).toBe(true);
    expect(verified.hd).toBe("beexly.com");
  });

  it("rejects wrong RS256 signature, alg tampering, wrong aud/iss, expired exp, unverified email, homoglyph, and bad nonce", async () => {
    const otherKeyPair = generateKeyPairSync("rsa", { modulusLength: 2048 });
    const nonce = "nonce-expected-456";

    const invalidCases: Array<{ label: string; token: string; expectedStatus?: 401 | 403 }> = [
      {
        label: "wrong key signature",
        token: signTestJwt(basePayload(nonce), {}, otherKeyPair.privateKey),
      },
      {
        label: "HS256 algorithm confusion",
        token: signTestJwt(basePayload(nonce), { alg: "HS256" }),
      },
      {
        label: "wrong audience",
        token: signTestJwt(basePayload(nonce, { aud: "wrong-client.apps.googleusercontent.com" })),
      },
      {
        label: "wrong issuer",
        token: signTestJwt(basePayload(nonce, { iss: "https://evil.example" })),
      },
      {
        label: "expired exp",
        token: signTestJwt(basePayload(nonce, { exp: Math.floor(Date.now() / 1000) - 120 })),
      },
      {
        label: "email_verified false",
        token: signTestJwt(basePayload(nonce, { email_verified: false })),
      },
      {
        label: "non-ASCII homoglyph email",
        token: signTestJwt(basePayload(nonce, { email: "baxley.garrett\uff20gmail.com" })),
      },
      {
        label: "replayed or mismatched nonce",
        token: signTestJwt(basePayload("wrong-nonce")),
      },
    ];

    for (const c of invalidCases) {
      await expect(
        verifyGoogleIdToken(c.token, {
          expectedClientId: CLIENT_ID,
          expectedNonce: nonce,
          jwks: [TEST_JWK],
        }),
        c.label,
      ).rejects.toThrow(GoogleIdTokenVerificationError);
    }
  });

  it("returns 403 when Google Workspace hd restriction does not match", async () => {
    const nonce = "nonce-hd-check";
    const token = signTestJwt(basePayload(nonce, { hd: "gmail.com" }));
    let caught: unknown;
    try {
      await verifyGoogleIdToken(token, {
        expectedClientId: CLIENT_ID,
        expectedNonce: nonce,
        expectedHostedDomain: "beexly.com",
        jwks: [TEST_JWK],
      });
    } catch (err) {
      caught = err;
    }
    expect(caught).toBeInstanceOf(GoogleIdTokenVerificationError);
    expect((caught as GoogleIdTokenVerificationError).statusCode).toBe(403);
  });
});

describe("Pattern A BFF /api/auth/google and /api/auth/logout endpoints", () => {
  beforeEach(() => {
    clearGoogleJwksCache();
    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("GOOGLE_CLIENT_ID", CLIENT_ID);
    vi.stubEnv("AUTH_SECRET", TEST_SECRET);
    vi.stubEnv("NEXT_PUBLIC_APP_URL", "https://www.galaxysportsedge.com");
    dbMocks.isStubMode.mockReturnValue(false);
    dbMocks.accountFindUnique.mockReset();
    dbMocks.accountUpsert.mockReset();
    dbMocks.userFindUnique.mockReset();
    dbMocks.userCreate.mockReset();
    dbMocks.userUpdate.mockReset();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: string | URL) => {
        if (String(input) === GOOGLE_JWKS_URL) {
          return new Response(JSON.stringify({ keys: [TEST_JWK] }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response("not found", { status: 404 });
      }),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.unstubAllEnvs();
  });

  it("GET /api/auth/google sets HttpOnly SameSite=Lax nonce cookie and no-store headers", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/auth/google", {
      method: "GET",
    });
    const res = await googleAuthGet(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store, private");

    const body = (await res.json()) as {
      enabled: boolean;
      clientId: string;
      nonce: string;
      authenticated: boolean;
    };
    expect(body.enabled).toBe(true);
    expect(body.clientId).toBe(CLIENT_ID);
    expect(body.nonce.length).toBe(64);
    expect(body.authenticated).toBe(false);

    const cookie = res.cookies.get(SIWG_NONCE_COOKIE_SECURE);
    expect(cookie?.value).toBe(body.nonce);
    expect(cookie?.httpOnly).toBe(true);
    expect(cookie?.secure).toBe(true);
    expect(cookie?.sameSite).toBe("lax");
  });

  it("POST /api/auth/google links pre-existing founder row, mints Auth.js JWE cookie, routes to /cockpit, and clears nonce", async () => {
    const nonce = "founder-nonce-777";
    const idToken = signTestJwt(
      basePayload(nonce, {
        sub: "google-founder-sub-1",
        email: "baxley.garrett@gmail.com",
        name: "Garrett Baxley",
      }),
    );

    dbMocks.accountFindUnique.mockResolvedValue(null);
    dbMocks.userFindUnique.mockResolvedValue({
      id: "founder-db-id-1",
      email: "baxley.garrett@gmail.com",
      name: "Garrett",
      image: null,
      role: "USER",
      emailVerified: null,
    });
    dbMocks.userUpdate.mockResolvedValue({ id: "founder-db-id-1", role: "ADMIN" });
    dbMocks.accountUpsert.mockResolvedValue({ id: "acc-1" });

    const req = new NextRequest("https://www.galaxysportsedge.com/api/auth/google", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://www.galaxysportsedge.com",
        Cookie: `${SIWG_NONCE_COOKIE_SECURE}=${nonce}`,
      },
      body: JSON.stringify({ credential: idToken }),
    });

    const res = await googleAuthPost(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      ok: boolean;
      isFounder: boolean;
      role: string;
      redirectTo: string;
    };
    expect(body).toEqual({
      ok: true,
      authenticated: true,
      isFounder: true,
      role: "ADMIN",
      redirectTo: "/cockpit",
    });

    expect(dbMocks.accountUpsert).toHaveBeenCalledTimes(1);
    const sessionCookie = res.cookies.get(NEXTAUTH_SESSION_COOKIE_SECURE);
    expect(sessionCookie?.value).toBeTruthy();
    expect(sessionCookie?.httpOnly).toBe(true);
    expect(sessionCookie?.secure).toBe(true);

    const decoded = await decode({
      token: sessionCookie!.value,
      secret: TEST_SECRET,
      salt: NEXTAUTH_SESSION_COOKIE_SECURE,
    });
    expect(decoded?.sub).toBe("founder-db-id-1");
    expect(decoded?.email).toBe("baxley.garrett@gmail.com");
    expect(decoded?.role).toBe("ADMIN");

    const clearedNonce = res.cookies.get(SIWG_NONCE_COOKIE_SECURE);
    expect(clearedNonce?.maxAge).toBe(0);
  });

  it("allows allowlisted founder sign-in when Postgres raises P1001 sleep error, while failing closed for non-founders", async () => {
    const nonce = "db-sleep-nonce-999";
    const sleepErr = Object.assign(new Error("Can't reach database server"), { code: "P1001" });
    dbMocks.accountFindUnique.mockRejectedValue(sleepErr);

    const founderReq = new NextRequest("https://www.galaxysportsedge.com/api/auth/google", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://www.galaxysportsedge.com",
        Cookie: `${SIWG_NONCE_COOKIE_SECURE}=${nonce}`,
      },
      body: JSON.stringify({
        credential: signTestJwt(
          basePayload(nonce, { sub: "founder-sub-sleep", email: "baxley.garrett@gmail.com" }),
        ),
      }),
    });

    const founderRes = await googleAuthPost(founderReq);
    expect(founderRes.status).toBe(200);
    const founderJson = (await founderRes.json()) as { isFounder: boolean; role: string; redirectTo: string };
    expect(founderJson.isFounder).toBe(true);
    expect(founderJson.role).toBe("ADMIN");
    expect(founderJson.redirectTo).toBe("/cockpit");

    const memberReq = new NextRequest("https://www.galaxysportsedge.com/api/auth/google", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://www.galaxysportsedge.com",
        Cookie: `${SIWG_NONCE_COOKIE_SECURE}=${nonce}`,
      },
      body: JSON.stringify({
        credential: signTestJwt(basePayload(nonce, { email: "customer@example.com" })),
      }),
    });

    const memberRes = await googleAuthPost(memberReq);
    expect(memberRes.status).toBe(503);
  });

  it("rejects cross-origin POSTs on /api/auth/google and /api/auth/logout with 403", async () => {
    const googleCross = new NextRequest("https://www.galaxysportsedge.com/api/auth/google", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Origin: "https://evil.example",
      },
      body: JSON.stringify({ credential: "fake" }),
    });
    expect((await googleAuthPost(googleCross)).status).toBe(403);

    const logoutCross = new NextRequest("https://www.galaxysportsedge.com/api/auth/logout", {
      method: "POST",
      headers: { Origin: "https://evil.example" },
    });
    expect((await logoutPost(logoutCross)).status).toBe(403);
  });

  it("POST /api/auth/logout expires session and nonce cookies cleanly", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/auth/logout", {
      method: "POST",
      headers: { Origin: "https://www.galaxysportsedge.com" },
    });
    const res = await logoutPost(req);
    expect(res.status).toBe(200);
    expect(res.cookies.get(NEXTAUTH_SESSION_COOKIE_SECURE)?.maxAge).toBe(0);
    expect(res.cookies.get("authjs.session-token")?.maxAge).toBe(0);
    expect(res.cookies.get(SIWG_NONCE_COOKIE_SECURE)?.maxAge).toBe(0);
  });
});
