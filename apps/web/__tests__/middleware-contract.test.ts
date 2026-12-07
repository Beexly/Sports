import { describe, it, expect, afterEach, vi } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { NextRequest } from "next/server";

import { middleware } from "@/middleware";

/**
 * apps/web/middleware.ts route-protection contract.
 *
 * The middleware does a cheap cookie check for /dashboard, /admin, and
 * /cockpit routes; full auth + role check still happens at the page level.
 *
 * This file used to assert the contract by grepping middleware.ts's TEXT for
 * tokens like "PROTECTED_ROUTES", the cookie names, and "DEV_FAKE_ADMIN" —
 * proof the tokens exist somewhere in the file, not proof the middleware
 * actually redirects, actually recognizes a cookie, or actually confines the
 * dev bypass to non-production. Invoke the real `middleware()` export with
 * constructed requests instead, and assert on its real response.
 */

const repoRoot = resolve(__dirname, "..");
const src = readFileSync(resolve(repoRoot, "middleware.ts"), "utf8");

afterEach(() => {
  vi.unstubAllEnvs();
});

function reqTo(
  path: string,
  opts: { cookie?: string; accept?: string; secFetchMode?: string } = {},
): NextRequest {
  const headers: Record<string, string> = {};
  if (opts.cookie) headers["cookie"] = opts.cookie;
  if (opts.accept) headers["accept"] = opts.accept;
  if (opts.secFetchMode) headers["sec-fetch-mode"] = opts.secFetchMode;
  return new NextRequest(`https://gse.test${path}`, { headers });
}

function isUnauthorizedChallenge(
  res: ReturnType<typeof middleware>,
): boolean {
  const wwwAuth = res.headers.get("www-authenticate") ?? "";
  const cacheControl = res.headers.get("cache-control") ?? "";
  return res.status === 401 && wwwAuth.length > 0 && cacheControl.includes("no-store");
}

function isAuthBlockedOrRedirected(
  res: ReturnType<typeof middleware>,
  callbackPath: string,
): boolean {
  if (res.status === 401) return true;
  if (res.status < 300 || res.status >= 400) return false;
  const location = res.headers.get("location");
  if (!location) return false;
  const url = new URL(location);
  return url.pathname === "/auth/signin" && url.searchParams.get("callbackUrl") === callbackPath;
}

describe("middleware route protection", () => {
  it("answers 401 with WWW-Authenticate on unauthenticated non-HTML requests while preserving 307 redirect on HTML browser navigations (S2)", () => {
    for (const path of ["/dashboard", "/admin", "/cockpit", "/account"]) {
      const probeRes = middleware(reqTo(path, { accept: "application/json" }));
      expect(
        isUnauthorizedChallenge(probeRes),
        `${path} non-HTML probe must answer 401 with WWW-Authenticate`,
      ).toBe(true);

      const htmlRes = middleware(
        reqTo(path, { accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" }),
      );
      expect(htmlRes.status, `${path} HTML browser navigation must 307 redirect`).toBe(307);
      const location = htmlRes.headers.get("location") ?? "";
      const locUrl = new URL(location);
      expect(locUrl.pathname).toBe("/auth/signin");
      expect(locUrl.searchParams.get("callbackUrl")).toBe(path);

      const bogusCookieRes = middleware(
        reqTo(path, { cookie: "next-auth.session-token=bogus", accept: "application/json" }),
      );
      expect(
        isUnauthorizedChallenge(bogusCookieRes),
        `${path} bogus cookie probe must still answer 401 with WWW-Authenticate`,
      ).toBe(true);

      const compoundBogusRes = middleware(
        reqTo(path, {
          cookie: "next-auth.session-token=bogus_session_token_12345",
          accept: "application/json",
        }),
      );
      expect(
        isUnauthorizedChallenge(compoundBogusRes),
        `${path} compound bogus_session_token_12345 probe must answer 401 with WWW-Authenticate`,
      ).toBe(true);
    }

    vi.stubEnv("NODE_ENV", "production");
    const shortProdCookie = middleware(
      reqTo("/admin", { cookie: "authjs.session-token=short", accept: "application/json" }),
    );
    expect(isUnauthorizedChallenge(shortProdCookie)).toBe(true);

    const arbitraryProdOpaque = middleware(
      reqTo("/admin", {
        cookie: "authjs.session-token=arbitrary_non_jwt_string_1234567890",
        accept: "application/json",
      }),
    );
    expect(isUnauthorizedChallenge(arbitraryProdOpaque)).toBe(true);

    const plausibleJws = middleware(
      reqTo("/admin", {
        cookie: "authjs.session-token=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyXzEifQ.c2lnbmF0dXJlX2Jhc2U2NHVybA",
        accept: "application/json",
      }),
    );
    expect(isUnauthorizedChallenge(plausibleJws)).toBe(false);

    const plausibleDirJwe = middleware(
      reqTo("/admin", {
        cookie:
          "__Secure-authjs.session-token=eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIn0..aXZfMTIzNDU2Nzg5MDEy.Y2lwaGVydGV4dF9wYXlsb2FkX2Jhc2U2NHVybA.YXV0aF90YWdfMTIzNDU2",
        accept: "application/json",
      }),
    );
    expect(isUnauthorizedChallenge(plausibleDirJwe)).toBe(false);
  });

  it("lets a request to a protected route's sub-path through when it carries a session cookie", () => {
    const validUuid = "11111111-1111-4111-8111-111111111111";
    for (const cookieName of [
      "authjs.session-token",
      "__Secure-authjs.session-token",
      "next-auth.session-token",
      "__Secure-next-auth.session-token",
    ]) {
      // Under CI (NEXTAUTH_SECRET set), strict token format accepts UUIDv4/JWT session cookies.
      const strictRes = middleware(reqTo("/dashboard/settings", { cookie: `${cookieName}=${validUuid}` }));
      expect(
        isAuthBlockedOrRedirected(strictRes, "/dashboard/settings"),
        `a ${cookieName} cookie must pass middleware to page-level auth`,
      ).toBe(false);

      // Without secret in dev mode, opaque non-bogus cookies pass through.
      vi.stubEnv("NODE_ENV", "test");
      vi.stubEnv("NEXTAUTH_SECRET", "");
      vi.stubEnv("AUTH_SECRET", "");
      const devRes = middleware(reqTo("/dashboard/settings", { cookie: `${cookieName}=t` }));
      expect(
        isAuthBlockedOrRedirected(devRes, "/dashboard/settings"),
        `a ${cookieName} cookie must pass middleware to page-level auth in dev mode`,
      ).toBe(false);
    }
  });

  it("does not AUTH-gate unprotected routes, cookie or not", () => {
    for (const cookie of [undefined, "authjs.session-token=t"]) {
      const res = middleware(reqTo("/pricing", cookie ? { cookie } : {}));
      expect(isAuthBlockedOrRedirected(res, "/pricing")).toBe(false);
    }
  });

  it("does NOT age-gate the betting-analysis surfaces (C-291, founder decision 2026-09-09: all ages, no wagers taken)", () => {
    // Before C-291 every unattested visitor, crawlers included, was 307'd to
    // /age-verify off these prefixes. The founder opened them: the site
    // publishes analysis and a record, it takes no bet and no wager money.
    for (const path of ["/board", "/picks", "/performance", "/today", "/stats", "/pricing"]) {
      const res = middleware(reqTo(path));
      expect(res.status, `${path} must pass through`).not.toBe(307);
      expect(res.headers.get("location"), `${path} must not redirect`).toBeNull();
    }
  });

  it("an attested visitor is unaffected, and /age-verify itself still renders", () => {
    const attested = middleware(reqTo("/board", { cookie: "gse_age_ok=1" }));
    expect(attested.status).not.toBe(307);

    // The page stays reachable for any surface that opts back into the gate.
    const verify = middleware(reqTo("/age-verify"));
    expect(verify.status).not.toBe(307);
  });

  it("does not age-gate non-betting surfaces", () => {
    for (const path of ["/", "/faq", "/about", "/responsible-play", "/data"]) {
      const res = middleware(reqTo(path));
      expect(res.status, `${path} must pass through`).not.toBe(307);
    }
  });

  it("never redirects /embed, cookie or not", () => {
    for (const cookie of [undefined, "authjs.session-token=t"]) {
      const res = middleware(reqTo("/embed/edge-index/abc123", { cookie }));
      expect(res.status).not.toBe(307);
      expect(res.headers.get("location")).toBeNull();
    }
  });

  it("DEV_FAKE_ADMIN bypasses the 401 auth gate outside production, never inside it", () => {
    vi.stubEnv("NODE_ENV", "development");
    vi.stubEnv("DEV_FAKE_ADMIN", "true");
    const devRes = middleware(reqTo("/admin"));
    expect(isUnauthorizedChallenge(devRes), "dev bypass must skip 401").toBe(false);

    vi.stubEnv("NODE_ENV", "production");
    vi.stubEnv("DEV_FAKE_ADMIN", "true");
    const prodRes = middleware(reqTo("/admin"));
    expect(
      isUnauthorizedChallenge(prodRes),
      "a stray DEV_FAKE_ADMIN=true in production must NOT bypass the 401 gate",
    ).toBe(true);
  });

  it("page-level role check is the source of truth (middleware is shallow)", () => {
    // Design-intent documentation, not independently executable — the
    // behavioral half (middleware does ONLY a cookie-presence check, no role
    // lookup) is covered by the tests above never hitting a role check.
    expect(src).toMatch(/role check|page level|page-level/i);
  });

  it("reassembles chunked NextAuth v5 session tokens (.0 + .1) across protected routes", () => {
    vi.stubEnv("NODE_ENV", "production");
    const jwe = `eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIn0..${"a".repeat(24)}.${"b".repeat(60)}.${"c".repeat(22)}`;
    const splitAt = Math.floor(jwe.length / 2);
    const chunkCookie = `authjs.session-token.0=${jwe.slice(0, splitAt)}; authjs.session-token.1=${jwe.slice(splitAt)}`;

    for (const path of ["/cockpit", "/dashboard", "/admin", "/account"]) {
      const okRes = middleware(reqTo(path, { cookie: chunkCookie, accept: "application/json" }));
      expect(okRes.status, `${path} with valid chunked JWE must not return 401`).toBe(200);
      expect(isUnauthorizedChallenge(okRes)).toBe(false);
    }

    const bogusChunkRes = middleware(
      reqTo("/cockpit", {
        cookie: "authjs.session-token.0=bogus; authjs.session-token.1=token",
        accept: "application/json",
      }),
    );
    expect(isUnauthorizedChallenge(bogusChunkRes)).toBe(true);
  });
});
