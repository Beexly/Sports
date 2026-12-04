import { ImageResponse } from "next/og";
import { BRAND_MONOGRAM, CLOSING_LINE, GSE_BRAND_TOKENS, HELPLINE } from "@/lib/brand";

export const runtime = "edge";

const SURFACE_COPY: Record<string, { badge: string; headline: string; subline: string }> = {
  home: {
    badge: "WEEKLY NFL & MULTI-SPORT BOARD · PRO FOUNDING ($39/MO)",
    headline: "Galaxy Sports Edge · Live NFL & Multi-Sport Board",
    subline:
      "$29 Sunday Standard & $39 Credit-Back Slate · $149 Rest-of-Season · $39/mo Pro Founding (SHARP20 on memberships) · Free War Room",
  },
  ev: {
    badge: "LIVE MULTI-SPORT SCANNER · OPEN PREVIEW EDGES",
    headline: "Real-Time Market Discrepancy & Matchup Scanner",
    subline:
      "Scored strictly out of 100 · $39 Credit-Back Sunday Slate & Pro Founding ($39/mo) Available Now",
  },
  packages: {
    badge: "INSTANT WHOP ACCESS - CODE SHARP20 ON MEMBERSHIPS",
    headline: "$29 Standard & $39 Credit-Back Slate - $149 Rest-of-Season",
    subline:
      "Credit-Back gives a free same-tier replacement pack for 7 days (use it or lose it) - Public ledger at /record",
  },
  pricing: {
    badge: "FOUNDING MEMBERSHIP · CODE SHARP20 (NON-STACKABLE) · FREE WAR ROOM",
    headline: "$39 Credit-Back Sunday Slate · $149 Rest-of-Season Pass",
    subline:
      "Pro Founding ($39/mo) · Elite ($79/mo) · Rest-of-Season ($149) · $0 Free Whop War Room",
  },
  picks: {
    badge: "FIVE-STAGE VERIFIED DESK · SNIPER 5",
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

const DEFAULT_COPY = {
  badge: "WEEKLY NFL & MULTI-SPORT BOARD · PRO FOUNDING ($39/MO)",
  headline: "Galaxy Sports Edge · Live NFL & Multi-Sport Board",
  subline:
    "$29 Sunday Standard & $39 Credit-Back Slate · $149 Rest-of-Season Pass · $39/mo Pro Founding · Free Whop War Room",
} as const;

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const rawPage = searchParams.get("page");
  const pageKey = (rawPage || "home").trim().toLowerCase();
  if (rawPage !== null && !(pageKey in SURFACE_COPY)) {
    return Response.json(
      { error: "Unknown OG surface" },
      { status: 404, headers: { "Cache-Control": "public, max-age=60" } },
    );
  }
  const copy = SURFACE_COPY[pageKey] ?? DEFAULT_COPY;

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
          backgroundColor: GSE_BRAND_TOKENS.obsidian,
          color: GSE_BRAND_TOKENS.white,
          fontFamily: "sans-serif",
          border: `2px solid ${GSE_BRAND_TOKENS.border}`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: "16px" }}>
          <div
            style={{
              padding: "8px 18px",
              borderRadius: "999px",
              backgroundColor: "rgba(0, 229, 255, 0.14)",
              border: `1px solid ${GSE_BRAND_TOKENS.cyan}`,
              color: GSE_BRAND_TOKENS.cyan,
              fontSize: "20px",
              fontWeight: 700,
            }}
          >
            {copy.badge}
          </div>
          <div
            style={{
              padding: "8px 16px",
              borderRadius: "8px",
              border: `1px solid ${GSE_BRAND_TOKENS.gold}`,
              color: GSE_BRAND_TOKENS.gold,
              fontSize: "20px",
              fontWeight: 800,
              letterSpacing: "0.14em",
            }}
          >
            {BRAND_MONOGRAM}
          </div>
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
          <div style={{ fontSize: "56px", fontWeight: 800, lineHeight: 1.1, color: GSE_BRAND_TOKENS.white }}>
            {copy.headline}
          </div>
          <div style={{ fontSize: "26px", lineHeight: 1.35, color: GSE_BRAND_TOKENS.muted }}>
            {copy.subline}
          </div>
        </div>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: `1px solid ${GSE_BRAND_TOKENS.border}`,
            paddingTop: "24px",
            fontSize: "22px",
            color: GSE_BRAND_TOKENS.cyan,
          }}
        >
          <span>galaxysportsedge.com</span>
          <span style={{ color: GSE_BRAND_TOKENS.white }}>{`${CLOSING_LINE} · ${HELPLINE.number}`}</span>
        </div>
      </div>
    ),
    {
      width: 1200,
      height: 630,
      headers: {
        "Cache-Control": "public, max-age=86400, s-maxage=86400, stale-while-revalidate=604800",
      },
    },
  );
}
