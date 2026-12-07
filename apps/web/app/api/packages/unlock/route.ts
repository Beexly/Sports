import { NextResponse } from "next/server";
import { getPackageBySlug } from "@/lib/packages/catalog";
import {
  LIVE_SLATE_COACH_WRITEUPS,
  WEEK12_SUNDAY_COACH_WRITEUPS,
  WEEK13_SUNDAY_COACH_WRITEUPS,
  filterWriteupsForWindowSlot,
  getActiveUpcomingWriteups,
  type CoachGameWriteup,
} from "@/lib/writeups/coach-writeup-engine";
import { verifyPackagePurchase } from "@/lib/packages/verify-purchase";
import { signUnlockCookie, verifyUnlockCookie } from "@/lib/packages/unlock-cookie";
import { loadVerifiedMemberSniperCardAsync } from "@/lib/packages/member-sniper-card-server";
import { auth } from "@/lib/auth";

const CANONICAL_ORIGIN = "https://www.galaxysportsedge.com";
const ALLOWED_ORIGINS = new Set([
  "https://www.galaxysportsedge.com",
  "https://galaxysportsedge.com",
]);

function resolveUnlockCorsOrigin(req: Request): string {
  const raw = req.headers.get("origin");
  if (raw) {
    try {
      const parsed = new URL(raw);
      if (ALLOWED_ORIGINS.has(parsed.origin)) return parsed.origin;
      if (
        process.env.NODE_ENV !== "production" &&
        (parsed.hostname === "localhost" || parsed.hostname === "127.0.0.1") &&
        (parsed.protocol === "http:" || parsed.protocol === "https:")
      ) {
        return parsed.origin;
      }
    } catch {
      // Ignore malformed Origin header
    }
  }
  return CANONICAL_ORIGIN;
}

function buildUnlockCorsHeaders(req: Request): Record<string, string> {
  return {
    "Access-Control-Allow-Origin": resolveUnlockCorsOrigin(req),
    "Access-Control-Allow-Credentials": "true",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization",
    Vary: "Origin, Cookie",
  };
}

export async function OPTIONS(req: Request) {
  return new NextResponse(null, { status: 204, headers: buildUnlockCorsHeaders(req) });
}

function extractCookieValue(cookieHeader: string, cookieName: string): string | null {
  if (!cookieHeader || !cookieName) return null;
  for (const part of cookieHeader.split(";")) {
    const eqIdx = part.indexOf("=");
    if (eqIdx === -1) continue;
    const key = part.slice(0, eqIdx).trim();
    if (key === cookieName) {
      const raw = part.slice(eqIdx + 1).trim();
      try {
        return raw ? decodeURIComponent(raw) : null;
      } catch {
        return raw || null;
      }
    }
  }
  return null;
}

async function handleUnlockRequest(
  req: Request,
  input: {
    slug: string | null;
    sessionId: string | null;
    whopToken: string | null;
  },
) {
  const corsHeaders = buildUnlockCorsHeaders(req);
  try {
    const { slug, sessionId, whopToken } = input;

    const cookieHeader = req.headers.get("cookie") || "";
    const rawSlugCookie = slug ? extractCookieValue(cookieHeader, `gse_unlock_${slug}`) : null;
    const verifiedCookie = slug
      ? verifyUnlockCookie(rawSlugCookie, slug)
      : { valid: false, sessionId: null };
    const cookieToken = verifiedCookie.valid ? verifiedCookie.sessionId : null;
    const effectiveSessionId =
      sessionId || (cookieToken && cookieToken.startsWith("cs_") ? cookieToken : null);
    const effectiveWhopToken =
      whopToken || (cookieToken && !cookieToken.startsWith("cs_") ? cookieToken : null);

    if (!slug) {
      return NextResponse.json(
        { unlocked: false, error: "Missing required 'package' parameter." },
        { status: 400, headers: corsHeaders },
      );
    }

    const pkg = getPackageBySlug(slug);
    if (!pkg) {
      return NextResponse.json(
        { unlocked: false, error: `Package '${slug}' not found.` },
        { status: 404, headers: corsHeaders },
      );
    }

    const session = await auth().catch(() => null);
    const verification = await verifyPackagePurchase({
      sessionId: effectiveSessionId,
      whopToken: effectiveWhopToken,
      slug: pkg.slug,
      email: session?.user?.email ?? null,
      userId: session?.user?.id ?? null,
    });

    if (!verification.authorized) {
      return NextResponse.json(
        {
          unlocked: false,
          error:
            "Unauthorized. A verified paid Stripe session_id or active Whop membership token is required.",
        },
        { status: 401, headers: corsHeaders },
      );
    }

    // Match relevant active upcoming writeups for package window (falling back to Week 13, then Week 12 Sunday/MNF writeups, then archived slot writeups)
    const activePool = getActiveUpcomingWriteups();
    const filteredWriteups = filterWriteupsForWindowSlot(
      activePool.length > 0 ? activePool : WEEK13_SUNDAY_COACH_WRITEUPS,
      pkg.windowSlot,
    );
    const week13Fallback =
      filteredWriteups.length > 0
        ? filteredWriteups
        : filterWriteupsForWindowSlot(WEEK13_SUNDAY_COACH_WRITEUPS, pkg.windowSlot);
    const sundayFallback =
      week13Fallback.length > 0
        ? week13Fallback
        : filterWriteupsForWindowSlot(WEEK12_SUNDAY_COACH_WRITEUPS, pkg.windowSlot);
    const writeups: CoachGameWriteup[] =
      sundayFallback.length > 0
        ? sundayFallback
        : filterWriteupsForWindowSlot(LIVE_SLATE_COACH_WRITEUPS, pkg.windowSlot);
    const memberSlate = await loadVerifiedMemberSniperCardAsync(true);

    const res = NextResponse.json(
      {
        unlocked: true,
        authSource: verification.authSource,
        package: pkg,
        writeups,
        memberSlate,
      },
      { headers: corsHeaders },
    );

    const cookieSessionValue =
      verification.authSource === "whop"
        ? effectiveWhopToken || effectiveSessionId
        : effectiveSessionId;
    if (cookieSessionValue) {
      const signedCookieVal = signUnlockCookie({
        sessionId: cookieSessionValue,
        slug: pkg.slug,
      });
      if (signedCookieVal) {
        const isProd = process.env.NODE_ENV === "production";
        res.cookies.set(`gse_unlock_${pkg.slug}`, signedCookieVal, {
          httpOnly: true,
          secure: isProd,
          path: "/",
          maxAge: 60 * 60 * 24 * 30,
          sameSite: "lax",
        });
      }
    }

    return res;
  } catch {
    // The declaration was unused (eslint no-unused-vars) and the message was
    // deliberately generic: a public unlock endpoint does not echo internals.
    return NextResponse.json(
      { unlocked: false, error: "Internal server error" },
      { status: 500, headers: corsHeaders },
    );
  }
}

export async function GET(req: Request) {
  const { searchParams } = new URL(req.url);
  return handleUnlockRequest(req, {
    slug: searchParams.get("package") || searchParams.get("slug"),
    sessionId: searchParams.get("session_id"),
    whopToken: searchParams.get("whop_token") || searchParams.get("token"),
  });
}

export async function POST(req: Request) {
  const body = (await req.json().catch(() => ({}))) as Record<string, unknown>;
  const str = (key: string): string | null =>
    typeof body[key] === "string" && body[key].trim().length > 0
      ? body[key].trim()
      : null;

  return handleUnlockRequest(req, {
    slug: str("package") || str("slug") || str("packageSlug"),
    sessionId: str("sessionId") || str("session_id"),
    whopToken: str("whopToken") || str("whop_token") || str("token"),
  });
}
