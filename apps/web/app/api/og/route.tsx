import { ImageResponse } from "next/og";

export const runtime = "edge";

const SURFACE_COPY: Record<string, { badge: string; headline: string; subline: string }> = {
  home: {
    badge: "TONIGHT 8:00 PM ET NETFLIX · GB @ LAR + THANKSGIVING 5-GAME SLATE",
    headline: "Galaxy Sports Edge · Live NFL & Multi-Sport Board",
    subline:
      "$9 Tonight Pack (+$9 Pro Credit) · $14 Thanksgiving 5-Game · $39/mo Pro Founding · Free /ev Scanner",
  },
  ev: {
    badge: "LIVE MULTI-SPORT SCANNER · 3 OPEN PREVIEW EDGES",
    headline: "Real-Time Market Discrepancy & Matchup Scanner",
    subline:
      "Scored strictly out of 100 · Tonight GB @ LAR ($9) & Thanksgiving 5-Game ($14) Open Now",
  },
  packages: {
    badge: "INSTANT WHOP ACCESS · CODE SHARP20 FOR 20% OFF",
    headline: "Tonight GB @ LAR ($9) & 5-Game Thanksgiving Pack ($14)",
    subline:
      "Includes 72-hour $9 upgrade credit toward $39/mo Pro Founding · Public ledger at /record",
  },
  pricing: {
    badge: "FOUNDING MEMBERSHIP & SINGLE-SLATE PASSES",
    headline: "Pro Founding ($39/mo) · Elite ($79/mo) · Rest of Season ($149)",
    subline:
      "72h $9 Pack Upgrade Credit · 40% Member Referral Share · $0 Free Proof Room Available",
  },
  picks: {
    badge: "WEEK 12 HOLIDAY SLATE · FIVE-STAGE VERIFIED DESK",
    headline: "Official Sniper Card & Documented Pass Log",
    subline:
      "Every play scored out of 100 · Every pass published free · Settled ledger at /record",
  },
  record: {
    badge: "PUBLIC AUDITABLE LEDGER · TAMPER-EVIDENT RECEIPTS",
    headline: "Every Official Release & Pass Graded in Public",
    subline: "Wins, losses, timestamps, and methodology published openly on /record",
  },
};

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const pageKey = (searchParams.get("page") || "home").toLowerCase();
  const copy = SURFACE_COPY[pageKey] || SURFACE_COPY.home;

  return new ImageResponse(
    (
      <div
        style={{
          width: "1200px",
          height: "630px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "60px",
          backgroundColor: "#070b14",
          color: "#f8fafc",
          fontFamily: "sans-serif",
          border: "2px solid #1e293b",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
          <div
            style={{
              padding: "8px 18px",
              borderRadius: "999px",
              backgroundColor: "rgba(16, 185, 129, 0.18)",
              color: "#6ee7b7",
              fontSize: "20px",
              fontWeight: 700,
            }}
          >
            {copy.badge}
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
          <div style={{ fontSize: "60px", fontWeight: 800, lineHeight: 1.1, color: "#ffffff" }}>
            {copy.headline}
          </div>
          <div style={{ fontSize: "28px", lineHeight: 1.35, color: "#94a3b8" }}>
            {copy.subline}
          </div>
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: "1px solid #1e293b",
            paddingTop: "24px",
            fontSize: "22px",
            color: "#38bdf8",
          }}
        >
          <span>galaxysportsedge.com</span>
          <span style={{ color: "#cbd5e1" }}>We detect. You decide. · 1-800-GAMBLER</span>
        </div>
      </div>
    ),
    { width: 1200, height: 630 },
  );
}
