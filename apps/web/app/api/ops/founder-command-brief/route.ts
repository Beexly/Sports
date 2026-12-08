import { NextResponse } from "next/server";
import { auth } from "@/lib/auth";
import { isAdminSession } from "@/lib/auth/require-admin";
import { authorizeCronRequest } from "@/lib/cron/authorize";
import { loadFounderCommandBrief } from "@/lib/ops/founder-command-brief";

export const dynamic = "force-dynamic";

const NO_STORE_HEADERS = { "Cache-Control": "no-store" } as const;

export async function GET(request: Request): Promise<NextResponse> {
  const cronAuth = authorizeCronRequest(request, { mode: "bearer_only" });
  let isAuthorized = cronAuth.ok;

  if (!isAuthorized) {
    try {
      const session = await auth();
      isAuthorized = isAdminSession(session);
    } catch (err) {
      console.warn(
        "[founder-command-brief] Session lookup failed:",
        err instanceof Error ? err.message : String(err),
      );
      isAuthorized = false;
    }
  }

  if (!isAuthorized) {
    return NextResponse.json(
      { ok: false, error: "unauthorized" },
      { status: 401, headers: NO_STORE_HEADERS },
    );
  }

  const data = await loadFounderCommandBrief();
  return NextResponse.json(data, { status: 200, headers: NO_STORE_HEADERS });
}
