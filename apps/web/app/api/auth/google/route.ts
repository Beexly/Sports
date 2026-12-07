/**
 * Pattern A (Backend For Frontend - IETF RFC OAuth 2.0 Browser-Based Apps 6.1)
 * Sign In With Google endpoint.
 *
 * GET  -> Generates a single-use cryptographic nonce stored in an HttpOnly cookie.
 * POST -> Verifies GIS ID token RS256 signature + nonce cookie, reconciles user/account,
 *         elevates allowlisted founders, and sets an HttpOnly Auth.js session cookie.
 */
import { randomBytes } from "node:crypto";
import { NextRequest, NextResponse } from "next/server";
import { db, isStubMode } from "@sports/db";
import { auth } from "@/lib/auth";
import { safeCallbackUrl } from "@/lib/auth/callback-url-guard";
import {
  GoogleIdTokenVerificationError,
  verifyGoogleIdToken,
} from "@/lib/auth/google-id-token-verifier";
import {
  LEGACY_SESSION_COOKIES,
  SIWG_NONCE_COOKIE_DEV,
  SIWG_NONCE_COOKIE_SECURE,
  type SiwgDbClient,
  isSecureRequest,
  mintNextAuthSessionCookie,
  reconcileVerifiedGoogleUser,
  resolveAuthSecret,
  resolveGoogleClientId,
  verifySameOriginMutation,
} from "@/lib/auth/siwg-session";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

export const dynamic = "force-dynamic";

const NO_STORE_HEADERS = {
  "Cache-Control": "no-store, private",
} as const;

export async function GET(req: NextRequest) {
  const clientId = resolveGoogleClientId();
  const hasSessionCookie = LEGACY_SESSION_COOKIES.some((name) =>
    Boolean(req.cookies.get(name)?.value),
  );
  const existingSession = hasSessionCookie ? await auth().catch(() => null) : null;
  const nonce = randomBytes(32).toString("hex");
  const secure = isSecureRequest(req);
  const cookieName = secure ? SIWG_NONCE_COOKIE_SECURE : SIWG_NONCE_COOKIE_DEV;

  const res = NextResponse.json(
    {
      enabled: Boolean(clientId),
      clientId,
      nonce,
      authenticated: Boolean(existingSession?.user),
    },
    { headers: NO_STORE_HEADERS },
  );

  res.cookies.set(cookieName, nonce, {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: 600,
  });

  return res;
}

export async function POST(req: NextRequest) {
  const originVerdict = verifySameOriginMutation(req);
  if (!originVerdict.ok) {
    return NextResponse.json(
      { error: originVerdict.reason },
      { status: 403, headers: NO_STORE_HEADERS },
    );
  }

  const clientId = resolveGoogleClientId();
  const authSecret = resolveAuthSecret();
  if (!clientId || !authSecret) {
    return NextResponse.json(
      { error: "Google sign-in is not configured on this server." },
      { status: 503, headers: NO_STORE_HEADERS },
    );
  }

  let body: { credential?: unknown; callbackUrl?: unknown };
  try {
    body = (await req.json()) as { credential?: unknown; callbackUrl?: unknown };
  } catch {
    return NextResponse.json(
      { error: "Malformed JSON request body." },
      { status: 400, headers: NO_STORE_HEADERS },
    );
  }

  const credential = typeof body.credential === "string" ? body.credential.trim() : "";
  if (!credential) {
    return NextResponse.json(
      { error: "Missing Google ID token credential." },
      { status: 400, headers: NO_STORE_HEADERS },
    );
  }

  const nonceCookie =
    req.cookies.get(SIWG_NONCE_COOKIE_SECURE)?.value ??
    req.cookies.get(SIWG_NONCE_COOKIE_DEV)?.value ??
    "";
  if (!nonceCookie) {
    return NextResponse.json(
      { error: "Missing sign-in nonce cookie. Reload and try again." },
      { status: 401, headers: NO_STORE_HEADERS },
    );
  }

  let identity;
  try {
    identity = await verifyGoogleIdToken(credential, {
      expectedClientId: clientId,
      expectedNonce: nonceCookie,
      expectedHostedDomain: process.env["GOOGLE_ALLOWED_WORKSPACE_DOMAIN"],
    });
  } catch (err) {
    const status =
      err instanceof GoogleIdTokenVerificationError ? err.statusCode : 401;
    const message =
      err instanceof Error ? err.message : "Invalid Google credential token.";
    return NextResponse.json(
      { error: message },
      { status, headers: NO_STORE_HEADERS },
    );
  }

  let reconciled;
  try {
    reconciled = await reconcileVerifiedGoogleUser(
      db as unknown as SiwgDbClient,
      identity,
      { stubMode: isStubMode() },
    );
  } catch {
    return NextResponse.json(
      { error: "Authentication store temporarily unavailable. Please retry in a moment." },
      { status: 503, headers: NO_STORE_HEADERS },
    );
  }

  void capturePostHogServerEvent(
    reconciled.isNewUser ? "member_signup" : "member_login",
    reconciled.userId,
    {
      provider: "google_gis_bff",
      is_new_user: reconciled.isNewUser,
    },
  );

  const secure = isSecureRequest(req);
  const sessionCookie = await mintNextAuthSessionCookie({
    userId: reconciled.userId,
    email: identity.email,
    name: identity.name,
    picture: identity.picture,
    role: reconciled.role,
    secure,
    secret: authSecret,
  });

  const rawCallbackUrl =
    typeof body.callbackUrl === "string" ? body.callbackUrl.trim() : "";
  const redirectTo =
    rawCallbackUrl.length > 0
      ? safeCallbackUrl(rawCallbackUrl)
      : reconciled.isFounder
        ? "/cockpit"
        : "/dashboard";

  const res = NextResponse.json(
    {
      ok: true,
      authenticated: true,
      isFounder: reconciled.isFounder,
      role: reconciled.role,
      redirectTo,
    },
    { headers: NO_STORE_HEADERS },
  );

  res.cookies.set(sessionCookie.name, sessionCookie.value, {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: sessionCookie.maxAge,
  });

  // Single-use nonce replay cleanup.
  res.cookies.set(SIWG_NONCE_COOKIE_SECURE, "", {
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });
  res.cookies.set(SIWG_NONCE_COOKIE_DEV, "", {
    httpOnly: true,
    secure,
    sameSite: "lax",
    path: "/",
    maxAge: 0,
  });

  return res;
}
