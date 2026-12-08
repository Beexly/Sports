import { NextResponse } from "next/server";
import { cronAuthError } from "@/lib/cron/authorize";

export const dynamic = "force-dynamic";
export const runtime = "nodejs";
export const maxDuration = 30;

/**
 * Fail-closed X bot outbox endpoint called by workers/twitter-bot/worker.mjs.
 *
 * Holds in draft-only mode unless MUTE_BOT==="false",
 * MUSE_X_PUBLISH_APPROVED==="true", AND DRAFT_ONLY==="false".
 * Exposes no external delivery client directly.
 */
export async function POST(request: Request): Promise<NextResponse> {
  const authError = cronAuthError(request);
  if (authError) {
    return authError;
  }

  const muteBot = (process.env.MUTE_BOT ?? "true").toLowerCase() !== "false";
  const museApproved =
    (process.env.MUSE_X_PUBLISH_APPROVED ?? "false").toLowerCase() === "true";
  const draftOnly = (process.env.DRAFT_ONLY ?? "true").toLowerCase() !== "false";
  const liveEnabled = !muteBot && museApproved && !draftOnly;

  if (!liveEnabled) {
    return NextResponse.json(
      {
        ok: true,
        status: "DRAFT_ONLY_HELD",
        published: 0,
        held: true,
        draftOnly: true,
        externalDelivery: false,
        flags: { muteBot, museApproved, draftOnly },
        reason: "Fail-closed draft/mute gate active; inspect approved drafts in cockpit.",
        checkedAt: new Date().toISOString(),
      },
      { status: 200 },
    );
  }

  return NextResponse.json(
    {
      ok: true,
      status: "READY_NO_PENDING_OUTBOX",
      published: 0,
      held: false,
      draftOnly: false,
      externalDelivery: false,
      flags: { muteBot, museApproved, draftOnly },
      checkedAt: new Date().toISOString(),
    },
    { status: 200 },
  );
}
