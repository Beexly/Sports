import { ImageResponse } from "next/og";
import { BRAND_MONOGRAM, BRAND_NAME, GSE_BRAND_TOKENS } from "@/lib/brand";
import { getActiveSlateMeta } from "@/lib/packages/current-slate-meta";

export const runtime = "edge";
export const alt = `${BRAND_NAME} - NFL Packages & Membership Plans`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/**
 * Dynamic OpenGraph card for `/packages`.
 * Canonical GSE Brand Tokens (#0B0F19 obsidian, #00E5FF cyan, #F5B700 gold, #F8FAFC white).
 */
export default async function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: 1200,
          height: 630,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "56px 64px",
          backgroundColor: GSE_BRAND_TOKENS.obsidian,
          color: GSE_BRAND_TOKENS.white,
          fontFamily: "system-ui, sans-serif",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            borderBottom: `1px solid ${GSE_BRAND_TOKENS.border}`,
            paddingBottom: "24px",
          }}
        >
          <span
            style={{
              fontSize: 18,
              letterSpacing: "0.22em",
              color: GSE_BRAND_TOKENS.cyan,
              textTransform: "uppercase",
            }}
          >
            {BRAND_MONOGRAM} - {BRAND_NAME.toUpperCase()}
          </span>
          <span
            style={{
              fontSize: 16,
              letterSpacing: "0.14em",
              color: GSE_BRAND_TOKENS.gold,
              textTransform: "uppercase",
            }}
          >
            {getActiveSlateMeta().slateLabel.toUpperCase()} - CODE SHARP20
          </span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "18px" }}>
          <div
            style={{
              fontSize: 64,
              lineHeight: 1.0,
              fontWeight: 800,
              letterSpacing: "-0.02em",
              color: GSE_BRAND_TOKENS.white,
            }}
          >
            Two doors. One standard.
          </div>
          <div
            style={{
              fontSize: 27,
              lineHeight: 1.35,
              color: GSE_BRAND_TOKENS.muted,
              maxWidth: "980px",
            }}
          >
            $39 Credit-Back Sunday Slate - $149 Rest-of-Season All-Access - $39/mo Pro Founding - Free Whop War Room
          </div>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            borderTop: `1px solid ${GSE_BRAND_TOKENS.border}`,
            paddingTop: "22px",
            fontSize: 18,
            color: GSE_BRAND_TOKENS.cyan,
          }}
        >
          <span>Five-stage check before release - free pass discipline on every sit-out</span>
          <span style={{ color: GSE_BRAND_TOKENS.white }}>galaxysportsedge.com/packages</span>
        </div>
      </div>
    ),
    { ...size },
  );
}
