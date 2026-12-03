import { NextResponse } from "next/server";
import { recordPurchaseLedgerEntry } from "@/lib/packages/purchase-ledger";
import { sendAlertEmail, type EmailSendDetail } from "@/lib/watchlist/channels/email-channel";
import { absoluteUrl } from "@/lib/seo/site-url";

export async function POST(req: Request) {
  try {
    const body = await req.json().catch(() => ({}));
    const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";

    if (!email || !email.includes("@")) {
      return NextResponse.json({ ok: false, error: "Valid email is required" }, { status: 400 });
    }

    // Record free teaser unlock in ledger
    const freeUnlockSession = `teaser_email_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
    await recordPurchaseLedgerEntry({
      sessionId: freeUnlockSession,
      packageSlug: "teaser-email-unlock",
      customerEmail: email,
      amountCents: 0,
      currency: "usd",
      metadata: { source: "inline-teaser-email-capture" },
    });

    const welcomeBody = [
      "Welcome to Galaxy Sports Edge. Your free NFL board & trench updates are unlocked.",
      "",
      "Useful live boards before kickoff:",
      `- Live NFL Injury & Snap Watch: ${absoluteUrl("/stats/injuries")}`,
      `- Line Movement & Weather Watch: ${absoluteUrl("/tools/line-movement")}`,
      `- Audited Record & Proof Receipts: ${absoluteUrl("/record")}`,
      `- Full Sunday Slate Card (20% off with code SHARP20): ${absoluteUrl("/packages")}`,
    ].join("\n");

    let welcomeEmailStatus: EmailSendDetail = "not_configured";
    try {
      const sendRes = await sendAlertEmail(
        email,
        "Galaxy Sports Edge: Your Live NFL Board Links + SHARP20",
        welcomeBody,
        process.env,
        "teaser-signup",
      );
      welcomeEmailStatus = sendRes.detail;
    } catch {
      welcomeEmailStatus = "send_failed";
    }

    const res = NextResponse.json({
      ok: true,
      message: "Free trench x-ray teasers unlocked.",
      email,
      sessionId: freeUnlockSession,
      welcomeEmailStatus,
    });

    res.cookies.set("gse_teaser_unlocked", "1", {
      path: "/",
      maxAge: 60 * 60 * 24 * 30, // 30 days
      sameSite: "lax",
    });

    return res;
  } catch (err) {
    return NextResponse.json(
      { ok: false, error: err instanceof Error ? err.message : "Internal error" },
      { status: 500 },
    );
  }
}
