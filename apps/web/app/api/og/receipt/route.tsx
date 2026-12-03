import { ImageResponse } from "next/og";
import { NextResponse } from "next/server";
import { BRAND_MONOGRAM, CLOSING_LINE, GSE_BRAND_TOKENS, HELPLINE } from "@/lib/brand";
import { loadVerifiedFinalReceipt } from "@/lib/og/receipt-card-data";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url);
  const res = await loadVerifiedFinalReceipt({
    pickId: searchParams.get("pickId"),
    gameId: searchParams.get("gameId"),
  });

  if (!res.ok) {
    return NextResponse.json(
      { error: res.error },
      { status: res.status, headers: { "Cache-Control": "no-store" } },
    );
  }

  const receipt = res.data;
  const resultAccent =
    receipt.result === "WIN"
      ? GSE_BRAND_TOKENS.cyan
      : receipt.result === "PUSH"
        ? GSE_BRAND_TOKENS.gold
        : GSE_BRAND_TOKENS.muted;

  // Satori (the @vercel/og renderer) rejects any element with more than one
  // child that does not declare an explicit display. Every text line below is a
  // single string child. When adding text, keep it one template literal (or set
  // display: "flex" on the element), or the route 500s on every valid receipt.
  const img = new ImageResponse(
    (
      <div
        style={{
          width: "1200px",
          height: "630px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "54px 60px",
          backgroundColor: GSE_BRAND_TOKENS.obsidian,
          color: GSE_BRAND_TOKENS.white,
          fontFamily: "sans-serif",
          border: `2px solid ${GSE_BRAND_TOKENS.border}`,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
            <div
              style={{
                padding: "8px 16px",
                borderRadius: "8px",
                border: `1.5px solid ${GSE_BRAND_TOKENS.gold}`,
                backgroundColor: "rgba(245, 183, 0, 0.12)",
                color: GSE_BRAND_TOKENS.gold,
                fontSize: "22px",
                fontWeight: 800,
                letterSpacing: "0.14em",
              }}
            >
              {BRAND_MONOGRAM}
            </div>
            <div
              style={{
                padding: "8px 18px",
                borderRadius: "999px",
                border: `1px solid ${GSE_BRAND_TOKENS.cyan}`,
                backgroundColor: "rgba(0, 229, 255, 0.12)",
                color: GSE_BRAND_TOKENS.cyan,
                fontSize: "18px",
                fontWeight: 700,
                letterSpacing: "0.1em",
              }}
            >
              {`POST-GAME VERIFIED RECEIPT · ${receipt.statusLabel}`}
            </div>
          </div>

          <div
            style={{
              fontSize: "18px",
              color: GSE_BRAND_TOKENS.muted,
              letterSpacing: "0.08em",
            }}
          >
            {`${receipt.sportName.toUpperCase()} · ${receipt.settledDateIso}`}
          </div>
        </div>

        <div
          style={{
            display: "flex",
            flexDirection: "column",
            gap: "24px",
            padding: "32px",
            borderRadius: "16px",
            backgroundColor: GSE_BRAND_TOKENS.surface,
            border: `1px solid ${GSE_BRAND_TOKENS.border}`,
          }}
        >
          <div
            style={{
              display: "flex",
              alignItems: "baseline",
              justifyContent: "space-between",
              gap: "24px",
            }}
          >
            <div style={{ fontSize: "40px", fontWeight: 800, color: GSE_BRAND_TOKENS.white }}>
              {`${receipt.awayTeam} @ ${receipt.homeTeam}`}
            </div>
            <div
              style={{
                fontSize: "40px",
                fontWeight: 800,
                color: GSE_BRAND_TOKENS.gold,
              }}
            >
              {`FINAL ${receipt.awayScore} - ${receipt.homeScore}`}
            </div>
          </div>

          <div
            style={{
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              borderTop: `1px solid ${GSE_BRAND_TOKENS.border}`,
              paddingTop: "22px",
            }}
          >
            <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
              <span
                style={{
                  fontSize: "16px",
                  color: GSE_BRAND_TOKENS.muted,
                  letterSpacing: "0.14em",
                }}
              >
                {`${receipt.pickType} · LINE ${receipt.lineLabel} · SCORE ${receipt.confidenceLabel}`}
              </span>
              <span style={{ fontSize: "34px", fontWeight: 800, color: GSE_BRAND_TOKENS.white }}>
                {receipt.selection}
              </span>
            </div>

            <div
              style={{
                padding: "12px 26px",
                borderRadius: "10px",
                border: `2px solid ${resultAccent}`,
                color: resultAccent,
                fontSize: "30px",
                fontWeight: 900,
                letterSpacing: "0.14em",
              }}
            >
              {receipt.result}
            </div>
          </div>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: `1px solid ${GSE_BRAND_TOKENS.border}`,
            paddingTop: "20px",
            fontSize: "20px",
          }}
        >
          <span style={{ color: GSE_BRAND_TOKENS.cyan, fontWeight: 700 }}>
            {receipt.receiptHashShort
              ? `galaxysportsedge.com · SHA256:${receipt.receiptHashShort}`
              : "galaxysportsedge.com"}
          </span>
          <span style={{ color: GSE_BRAND_TOKENS.muted }}>
            {`${CLOSING_LINE} · ${HELPLINE.number}`}
          </span>
        </div>
      </div>
    ),
    { width: 1200, height: 630 },
  );

  img.headers.set("Cache-Control", "public, max-age=3600, s-maxage=86400");
  return img;
}
