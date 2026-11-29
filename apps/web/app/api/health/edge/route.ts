import { NextResponse } from "next/server";

export const runtime = "edge";
export const dynamic = "force-dynamic";

async function sha256Hex(value: string): Promise<string> {
  const bytes = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function constantTimeHexEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

async function hasEdgeOperatorAuth(request?: Request): Promise<boolean> {
  if (!request) return false;
  const cronSecret = process.env["CRON_SECRET"]?.trim();
  if (!cronSecret) return false;
  const rawAuth = request.headers.get("authorization") ?? "";
  const match = rawAuth.match(/^Bearer\s+(.+)$/i);
  const presented = match?.[1]?.trim();
  if (!presented) return false;
  const [aHex, bHex] = await Promise.all([sha256Hex(presented), sha256Hex(cronSecret)]);
  return constantTimeHexEqual(aHex, bHex);
}

/**
 * Edge health endpoint that intentionally never touches Neon / Postgres, so
 * external uptime monitors (Uptime Kuma) stay green across the 02:30-06:30 CT
 * Neon sleep window without waking compute.
 */
export async function GET(request?: Request): Promise<NextResponse> {
  const authorized = await hasEdgeOperatorAuth(request);
  const base = {
    ok: true,
    status: "healthy" as const,
    surface: "edge" as const,
    neonTouch: false as const,
    detail: authorized ? ("operator" as const) : ("public" as const),
  };

  const payload = authorized
    ? {
        ...base,
        deploymentSha:
          process.env["VERCEL_GIT_COMMIT_SHA"]?.trim() ||
          process.env["NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA"]?.trim() ||
          "local",
        observedAt: new Date().toISOString(),
      }
    : base;

  return NextResponse.json(payload, {
    status: 200,
    headers: {
      "Cache-Control": "no-store",
      Vary: "Authorization",
    },
  });
}
