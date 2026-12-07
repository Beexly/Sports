/**
 * Sign In With Google (Pattern A BFF) session and user reconciliation helpers.
 *
 * Bridges cryptographically verified GIS ID tokens into standard Auth.js /
 * NextAuth v5 JWE HttpOnly session cookies so downstream Server Components,
 * middleware, and API routes resolve the exact same session contract.
 */
import type { NextRequest } from "next/server";
import { encode } from "next-auth/jwt";
import { isAdminEmail, type UserRole } from "@/lib/auth";
import type { VerifiedGoogleIdentity } from "@/lib/auth/google-id-token-verifier";
import { logEntitlementFailClosed } from "@/lib/entitlement-observability";
import { SITE_URL } from "@/lib/seo/site-url";

export const SIWG_NONCE_COOKIE_SECURE = "__Secure-gse-siwg-nonce";
export const SIWG_NONCE_COOKIE_DEV = "gse-siwg-nonce";
export const NEXTAUTH_SESSION_COOKIE_SECURE = "__Secure-authjs.session-token";
export const NEXTAUTH_SESSION_COOKIE_DEV = "authjs.session-token";

export const LEGACY_SESSION_COOKIES: readonly string[] = [
  "__Secure-authjs.session-token",
  "authjs.session-token",
  "__Secure-next-auth.session-token",
  "next-auth.session-token",
];

const SESSION_MAX_AGE_SEC = 24 * 60 * 60;
const DEV_FALLBACK_AUTH_SECRET = "gse-dev-only-siwg-secret-do-not-use-in-prod";

export interface SiwgDbClient {
  account: {
    findUnique(args: {
      where: {
        provider_providerAccountId: {
          provider: string;
          providerAccountId: string;
        };
      };
      include: {
        user: {
          select: {
            id: true;
            email: true;
            name: true;
            image: true;
            role: true;
            emailVerified: true;
          };
        };
      };
    }): Promise<{
      user: {
        id: string;
        email: string;
        name: string | null;
        image: string | null;
        role: UserRole;
        emailVerified: Date | null;
      };
    } | null>;
    upsert(args: {
      where: {
        provider_providerAccountId: {
          provider: string;
          providerAccountId: string;
        };
      };
      create: {
        userId: string;
        type: string;
        provider: string;
        providerAccountId: string;
      };
      update: {
        userId: string;
      };
    }): Promise<unknown>;
  };
  user: {
    findUnique(args: {
      where: { email: string };
      select: {
        id: true;
        email: true;
        name: true;
        image: true;
        role: true;
        emailVerified: true;
      };
    }): Promise<{
      id: string;
      email: string;
      name: string | null;
      image: string | null;
      role: UserRole;
      emailVerified: Date | null;
    } | null>;
    create(args: {
      data: {
        email: string;
        name: string | null;
        image: string | null;
        emailVerified: Date;
        role: UserRole;
      };
      select: {
        id: true;
        role: true;
      };
    }): Promise<{ id: string; role: UserRole }>;
    update(args: {
      where: { id: string };
      data: {
        emailVerified?: Date;
        name?: string | null;
        image?: string | null;
        role?: UserRole;
      };
      select: {
        id: true;
        role: true;
      };
    }): Promise<{ id: string; role: UserRole }>;
  };
}

export interface ReconciledGoogleUser {
  readonly userId: string;
  readonly role: UserRole;
  readonly isFounder: boolean;
  readonly isNewUser: boolean;
}

export function resolveGoogleClientId(env: NodeJS.ProcessEnv = process.env): string | null {
  const raw =
    env["GOOGLE_CLIENT_ID"]?.trim() ||
    env["NEXT_PUBLIC_GOOGLE_CLIENT_ID"]?.trim() ||
    "";
  if (!raw || raw === "dev-noop") {
    return null;
  }
  return raw;
}

export function resolveAuthSecret(env: NodeJS.ProcessEnv = process.env): string | null {
  const configured = env["AUTH_SECRET"]?.trim() || env["NEXTAUTH_SECRET"]?.trim() || "";
  if (configured.length > 0) {
    return configured;
  }
  if (env["NODE_ENV"] !== "production") {
    return DEV_FALLBACK_AUTH_SECRET;
  }
  return null;
}

export function isSecureRequest(
  req: Pick<NextRequest, "nextUrl" | "headers">,
): boolean {
  if (req.nextUrl.protocol === "https:") {
    return true;
  }
  const forwardedProto = req.headers
    .get("x-forwarded-proto")
    ?.split(",")[0]
    ?.trim()
    .toLowerCase();
  if (forwardedProto === "https") {
    return true;
  }
  return originOfUrl(req.headers.get("origin"))?.startsWith("https://") ?? false;
}

function originOfUrl(raw: string | null | undefined): string | null {
  if (!raw) return null;
  try {
    return new URL(raw).origin;
  } catch {
    return null;
  }
}

export function verifySameOriginMutation(
  req: Pick<NextRequest, "nextUrl" | "headers">,
): { ok: true } | { ok: false; reason: string } {
  const actual =
    originOfUrl(req.headers.get("origin")) ??
    originOfUrl(req.headers.get("referer"));
  if (!actual) {
    return { ok: false, reason: "Origin or Referer header missing or invalid." };
  }

  const allowed = new Set<string>([
    "https://www.galaxysportsedge.com",
    "https://galaxysportsedge.com",
  ]);
  const siteOrigin = originOfUrl(SITE_URL);
  if (siteOrigin) {
    allowed.add(siteOrigin);
  }
  const appUrlOrigin = originOfUrl(process.env["NEXT_PUBLIC_APP_URL"]);
  if (appUrlOrigin) {
    allowed.add(appUrlOrigin);
  }
  const vercelUrl = process.env["VERCEL_URL"]?.trim();
  if (vercelUrl) {
    allowed.add(`https://${vercelUrl}`);
  }
  if (process.env["NODE_ENV"] !== "production") {
    allowed.add(req.nextUrl.origin);
    allowed.add("http://localhost:3000");
    allowed.add("http://127.0.0.1:3000");
  }

  if (!allowed.has(actual)) {
    return { ok: false, reason: `Cross-origin request rejected: ${actual}` };
  }
  return { ok: true };
}

function isDatabaseUnavailableError(err: unknown): boolean {
  const code =
    typeof err === "object" && err !== null && "code" in err
      ? String((err as { code?: unknown }).code ?? "")
      : "";
  const message = err instanceof Error ? err.message : String(err);
  return (
    code === "P1001" ||
    code === "P1002" ||
    code === "P1017" ||
    message.includes("Can't reach database server") ||
    message.includes("Connection terminated") ||
    message.includes("ETIMEDOUT") ||
    message.includes("ECONNREFUSED")
  );
}

export async function reconcileVerifiedGoogleUser(
  dbClient: SiwgDbClient,
  identity: VerifiedGoogleIdentity,
  options?: { readonly stubMode?: boolean; readonly now?: Date },
): Promise<ReconciledGoogleUser> {
  const isFounder = isAdminEmail(identity.email);
  const now = options?.now ?? new Date();

  if (options?.stubMode) {
    return {
      userId: isFounder ? `founder:${identity.sub}` : `google:${identity.sub}`,
      role: isFounder ? "ADMIN" : "USER",
      isFounder,
      isNewUser: false,
    };
  }

  try {
    const existingAccount = await dbClient.account.findUnique({
      where: {
        provider_providerAccountId: {
          provider: "google",
          providerAccountId: identity.sub,
        },
      },
      include: {
        user: {
          select: {
            id: true,
            email: true,
            name: true,
            image: true,
            role: true,
            emailVerified: true,
          },
        },
      },
    });

    if (existingAccount?.user) {
      const u = existingAccount.user;
      const targetRole: UserRole = isFounder ? "ADMIN" : u.role;
      const needsUpdate =
        !u.emailVerified ||
        (!u.name && identity.name !== null) ||
        (!u.image && identity.picture !== null) ||
        u.role !== targetRole;
      if (needsUpdate) {
        await dbClient.user.update({
          where: { id: u.id },
          data: {
            ...(u.emailVerified ? {} : { emailVerified: now }),
            ...(!u.name && identity.name ? { name: identity.name } : {}),
            ...(!u.image && identity.picture ? { image: identity.picture } : {}),
            ...(u.role !== targetRole ? { role: targetRole } : {}),
          },
          select: { id: true, role: true },
        });
      }
      return {
        userId: u.id,
        role: targetRole,
        isFounder: isFounder || targetRole === "ADMIN",
        isNewUser: false,
      };
    }

    const existingUser = await dbClient.user.findUnique({
      where: { email: identity.email },
      select: {
        id: true,
        email: true,
        name: true,
        image: true,
        role: true,
        emailVerified: true,
      },
    });

    let userId: string;
    let role: UserRole;
    let isNewUser = false;

    if (existingUser) {
      const targetRole: UserRole = isFounder ? "ADMIN" : existingUser.role;
      const updated = await dbClient.user.update({
        where: { id: existingUser.id },
        data: {
          ...(existingUser.emailVerified ? {} : { emailVerified: now }),
          ...(!existingUser.name && identity.name ? { name: identity.name } : {}),
          ...(!existingUser.image && identity.picture ? { image: identity.picture } : {}),
          ...(existingUser.role !== targetRole ? { role: targetRole } : {}),
        },
        select: { id: true, role: true },
      });
      userId = updated.id;
      role = isFounder ? "ADMIN" : updated.role;
    } else {
      const created = await dbClient.user.create({
        data: {
          email: identity.email,
          name: identity.name,
          image: identity.picture,
          emailVerified: now,
          role: isFounder ? "ADMIN" : "USER",
        },
        select: { id: true, role: true },
      });
      userId = created.id;
      role = isFounder ? "ADMIN" : created.role;
      isNewUser = true;
    }

    await dbClient.account.upsert({
      where: {
        provider_providerAccountId: {
          provider: "google",
          providerAccountId: identity.sub,
        },
      },
      create: {
        userId,
        type: "oidc",
        provider: "google",
        providerAccountId: identity.sub,
      },
      update: { userId },
    });

    return {
      userId,
      role,
      isFounder: isFounder || role === "ADMIN",
      isNewUser,
    };
  } catch (err) {
    if (isFounder && isDatabaseUnavailableError(err)) {
      logEntitlementFailClosed("siwg:founder-db-fallback", identity.sub, err);
      return {
        userId: `founder:${identity.sub}`,
        role: "ADMIN",
        isFounder: true,
        isNewUser: false,
      };
    }
    throw err;
  }
}

export async function mintNextAuthSessionCookie(params: {
  readonly userId: string;
  readonly email: string;
  readonly name: string | null;
  readonly picture: string | null;
  readonly role: UserRole;
  readonly secure: boolean;
  readonly secret: string;
}): Promise<{
  readonly name: string;
  readonly value: string;
  readonly maxAge: number;
}> {
  const cookieName = params.secure
    ? NEXTAUTH_SESSION_COOKIE_SECURE
    : NEXTAUTH_SESSION_COOKIE_DEV;
  const value = await encode({
    token: {
      sub: params.userId,
      email: params.email,
      name: params.name,
      picture: params.picture,
      role: params.role,
    },
    secret: params.secret,
    salt: cookieName,
    maxAge: SESSION_MAX_AGE_SEC,
  });

  return {
    name: cookieName,
    value,
    maxAge: SESSION_MAX_AGE_SEC,
  };
}
