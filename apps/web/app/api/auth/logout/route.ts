/**
 * First-party Sign-Out POST route.
 *
 * Clears Auth.js / NextAuth session cookies (including chunked variants)
 * and SiwG nonce cookies after same-origin verification. Invoked alongside
 * `google.accounts.id.disableAutoSelect()` on client sign-out so users are
 * not trapped in an automatic One Tap re-login loop.
 */
import { NextRequest, NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import {
  LEGACY_SESSION_COOKIES,
  SIWG_NONCE_COOKIE_DEV,
  SIWG_NONCE_COOKIE_SECURE,
  isSecureRequest,
  verifySameOriginMutation,
} from "@/lib/auth/siwg-session";
import { capturePostHogServerEvent } from "@/lib/telemetry/posthog-server";

export const dynamic = "force-dynamic";

const NO_STORE_HEADERS = {
  "Cache-Control": "no-store, private",
} as const;

export async function POST(req: NextRequest) {
  const originVerdict = verifySameOriginMutation(req);
  if (!originVerdict.ok) {
    return NextResponse.json(
      { error: originVerdict.reason },
      { status: 403, headers: NO_STORE_HEADERS },
    );
  }

  const hasSessionCookie = LEGACY_SESSION_COOKIES.some((name) =>
    Boolean(req.cookies.get(name)?.value),
  );
  const existingSession = hasSessionCookie ? await auth().catch(() => null) : null;
  if (existingSession?.user?.id) {
    void capturePostHogServerEvent("member_logout", existingSession.user.id, {
      provider: "google",
    });
  }

  const secure = isSecureRequest(req);
  const res = NextResponse.json(
    {
      ok: true,
      signedOut: true,
      redirectTo: "/auth/signin?signedOut=1",
    },
    { headers: NO_STORE_HEADERS },
  );

  for (const baseName of LEGACY_SESSION_COOKIES) {
    const cookieSecure = baseName.startsWith("__Secure-") || secure;
    res.cookies.set(baseName, "", {
      httpOnly: true,
      secure: cookieSecure,
      sameSite: "lax",
      path: "/",
      maxAge: 0,
    });
    for (let i = 0; i < 8; i += 1) {
      res.cookies.set(`${baseName}.${i}`, "", {
        httpOnly: true,
        secure: cookieSecure,
        sameSite: "lax",
        path: "/",
        maxAge: 0,
      });
    }
  }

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
