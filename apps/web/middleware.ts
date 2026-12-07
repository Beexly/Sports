import { NextRequest, NextResponse } from "next/server";
import { checkWaitlistGate } from "@/lib/waitlist/access-gate";
import { isPublicStorefrontOrPreviewRoute } from "@/lib/conversion/week12-primetime-config";

/**
 * Middleware for route protection.
 *
 * NOTE: Session checking requires a DB query which is expensive in middleware.
 * Instead, we use a lighter pattern: protect routes via redirect at the page level
 * (checking auth() in Server Components), and use middleware only for basic routing.
 *
 * Admin routes are protected at both middleware level (basic check) and page level
 * (full auth + role check).
 *
 * Waitlist gate: /waitlist and /waitlist/* are optionally protected by Basic Auth
 * when GSE_WAITLIST_GATE_ENABLED=true AND GSE_WAITLIST_BASIC_FORCE=true (the
 * force flag is the second kill-switch — see lib/env/flags.ts waitlistGated).
 * Credentials live in server-side env vars only and are never exposed to the client.
 */

// Routes that require authentication (401 + WWW-Authenticate if no session cookie)
export const PROTECTED_ROUTES = ["/dashboard", "/admin", "/cockpit", "/account"] as const;

// Auth cookie name (NextAuth.js v5)
const AUTH_COOKIE_NAMES = [
  "authjs.session-token",
  "__Secure-authjs.session-token",
  "next-auth.session-token",
  "__Secure-next-auth.session-token",
];

const BOGUS_COOKIE_VALUES = new Set([
  "bogus",
  "invalid",
  "fake",
  "null",
  "undefined",
  "none",
  "false",
  "true",
  "0",
  "deleted",
  "expired",
]);

const BOGUS_TOKEN_SUBSTRING_RE =
  /(?:^|[^a-z0-9])(?:bogus|invalid|fake|dummy|placeholder|null|undefined|expired|deleted)(?:$|[^a-z0-9])/i;
const UUID_V4_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function isPlausibleJoseJwt(val: string): boolean {
  if (val.length < 36) return false;
  const parts = val.split(".");
  if (!parts[0]?.startsWith("eyJ")) return false;
  if (parts.length === 3) {
    return parts.every((seg) => seg.length > 0 && /^[A-Za-z0-9_-]+$/.test(seg));
  }
  if (parts.length === 5) {
    // RFC 7516 Section 3.1: Direct Encryption ("alg": "dir", used by NextAuth v5 @auth/core/jwt)
    // has an empty JWE Encrypted Key in parts[1], while header, IV, ciphertext, and tag are non-empty.
    const [hdr, encKey, iv, ciphertext, tag] = parts as [string, string, string, string, string];
    const validKey = encKey.length === 0 || /^[A-Za-z0-9_-]+$/.test(encKey);
    return (
      validKey &&
      [hdr, iv, ciphertext, tag].every((seg) => seg.length > 0 && /^[A-Za-z0-9_-]+$/.test(seg))
    );
  }
  return false;
}

function isPlausibleSessionCookie(raw: string | undefined): boolean {
  const val = raw?.trim() ?? "";
  if (val.length === 0) return false;
  if (isPlausibleJoseJwt(val)) return true;
  if (BOGUS_COOKIE_VALUES.has(val.toLowerCase())) return false;
  if (BOGUS_TOKEN_SUBSTRING_RE.test(val)) return false;

  const strictTokenFormat =
    process.env["NODE_ENV"] === "production" ||
    Boolean(process.env["AUTH_SECRET"]?.trim() || process.env["NEXTAUTH_SECRET"]?.trim());

  if (!strictTokenFormat) {
    return /^[A-Za-z0-9._~+/-]+=*$/.test(val);
  }

  return UUID_V4_RE.test(val);
}

function resolveSessionCookieValue(
  cookies: NextRequest["cookies"],
  baseName: string,
): string | undefined {
  const direct = cookies.get(baseName)?.value;
  if (direct && direct.trim().length > 0) {
    return direct;
  }

  const chunks: string[] = [];
  for (let i = 0; i < 32; i += 1) {
    const chunk = cookies.get(`${baseName}.${i}`)?.value;
    if (!chunk) {
      break;
    }
    chunks.push(chunk);
  }
  if (chunks.length === 0) {
    return undefined;
  }
  return chunks.join("");
}

export function middleware(req: NextRequest): NextResponse {
  const { pathname } = req.nextUrl;

  if (isPublicStorefrontOrPreviewRoute(pathname)) {
    return NextResponse.next();
  }

  // ── Free embed widgets: always public, never auth-redirected ─────────────
  // (DEC-017 free Edge Index.) Framing headers are NOT set here: next.config
  // owns them, and middleware cannot remove a header the framework appends
  // afterwards — the previous `res.headers.delete("X-Frame-Options")` was a
  // silent no-op. Left as an early return so an embed can never be bounced to
  // /auth/signin by a later gate.
  if (pathname === "/embed" || pathname.startsWith("/embed/")) {
    return NextResponse.next();
  }

  // ── Age attestation gate: REMOVED from the public surfaces (C-291) ────────
  // Founder decision 2026-09-09, verbatim: "AGE GATE SHOULD BE OPEN - WE ARE
  // NOT TAKING BETS OR MONEY AS OF YET SO KEEP IT ALL AGES", then "APPROVED".
  // The site publishes analysis and a public track record; it takes no wager.
  // The one-click 21+ cookie redirect (D-8 / S3) that used to 302 every
  // unattested visitor, crawlers included, off /board, /picks, /pricing,
  // /performance and the other AGE_GATED_PREFIXES therefore no longer runs
  // here. The hard DOB gate on paid checkout was also removed 2026-09-14
  // (ASTRA owner item 1: "Remove the age-21 requirement from subscriptions").
  // What stays: the /age-verify page itself and the AGE_GATED_PREFIXES
  // registry (lib/age-verify/surface.ts) for any surface that opts back in,
  // plus the responsible-play footer on every page. Re-enabling any of it is
  // a founder decision, not an env flag.

  // ── Waitlist Basic Auth gate ──────────────────────────────────────────────
  // Protects /waitlist and /waitlist/* only.
  // Active only when GSE_WAITLIST_GATE_ENABLED=true.
  // Returns 401 + WWW-Authenticate + Cache-Control: no-store on denial.
  const isWaitlistPath =
    pathname === "/waitlist" || pathname.startsWith("/waitlist/");

  if (isWaitlistPath) {
    const authHeader = req.headers.get("authorization");
    const result = checkWaitlistGate(authHeader);

    if (!result.allowed) {
      return new NextResponse("Access restricted", {
        status: 401,
        headers: {
          "WWW-Authenticate": 'Basic realm="GSE Waitlist", charset="UTF-8"',
          "Cache-Control": "no-store",
        },
      });
    }
  }

  // NOTE: the old FANTASY_PUBLIC_TOOLS_ENABLED middleware gate is gone.
  // It bounced every /fantasy/* tool back to the hub ("tabs not connected"),
  // and looped against the hub's legacy ?tool= redirect. Each tool page now
  // carries its own honest live/illustrative status; tier gates protect the
  // premium surfaces server-side.

  // Check if route requires auth
  const requiresAuth = PROTECTED_ROUTES.some(
    (route) => pathname === route || pathname.startsWith(`${route}/`)
  );

  if (requiresAuth) {
    // Dev-mode bypass: when DEV_FAKE_ADMIN=true, the auth() helper returns
    // a synthetic admin session, so we must NOT redirect here. Without this
    // bypass, the middleware would 307 to /auth/signin before the page
    // even runs. Hard-gated to non-production so a stray prod flag cannot
    // drop the cookie redirect (defense-in-depth; mirrors auth.ts).
    if (process.env["NODE_ENV"] !== "production" && process.env["DEV_FAKE_ADMIN"] === "true") {
      return NextResponse.next();
    }

    // Check for session cookie (including chunked NextAuth v5 .0/.1/... cookies;
    // actual cryptographic verification + role validation still happens at page level)
    const hasSession = AUTH_COOKIE_NAMES.some((name) =>
      isPlausibleSessionCookie(resolveSessionCookieValue(req.cookies, name)),
    );

    if (!hasSession) {
      const signinUrl = new URL("/auth/signin", req.url);
      signinUrl.searchParams.set("callbackUrl", pathname);
      const accept = (req.headers.get("accept") ?? "").toLowerCase();
      const secFetchMode = (req.headers.get("sec-fetch-mode") ?? "").toLowerCase();
      if (accept.includes("text/html") || secFetchMode === "navigate") {
        return NextResponse.redirect(signinUrl, {
          status: 307,
          headers: { "Cache-Control": "no-store" },
        });
      }
      return NextResponse.json(
        {
          error: "Authentication required",
          signinUrl: `${signinUrl.pathname}${signinUrl.search}`,
        },
        {
          status: 401,
          headers: {
            "WWW-Authenticate": 'Bearer realm="GSE Protected Surface"',
            "Cache-Control": "no-store",
          },
        },
      );
    }
  }

  return NextResponse.next();
}

export const config = {
  // Cost-leverage (2026-09-28): middleware used to run on EVERY page view
  // (match-all minus statics) just to reach a `NextResponse.next()` no-op for
  // public routes. The only real work here is (a) the /dashboard|/admin|/cockpit
  // cookie redirect, (b) the /waitlist Basic Auth gate, and (c) the /embed
  // early return — which is itself a no-op pass-through. Narrowing the matcher
  // to the paths that actually need middleware deletes a middleware invocation
  // on every public page view (Pro: 1M included, then $0.65/1M). Behavior is
  // unchanged: /embed/* and all other public paths never needed middleware.
  matcher: [
    "/dashboard/:path*",
    "/admin/:path*",
    "/cockpit/:path*",
    "/account/:path*",
    "/waitlist/:path*",
  ],
};
