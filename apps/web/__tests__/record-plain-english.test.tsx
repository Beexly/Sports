import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import RecordPage from "@/app/record/page";
import {
  formatUnits,
  formatWlp,
  verifiedLedger,
} from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";
import { HONESTY_CONTRAST } from "@/lib/competitive/honesty-contrast";

const WEB_ROOT = resolve(__dirname, "..");

function stripDetailsBlocks(html: string): string {
  return html.replace(/<details\b[\s\S]*?<\/details>/gi, " ");
}

describe("/record Plain-English Trust Layer, Hero Display & 200-Bet Law", () => {
  it("renders the dominant hero W-L-P and unit totals dynamically with the live pill and View Week Breakdown toggle", () => {
    const html = renderToStaticMarkup(createElement(RecordPage));
    const expectedWlp = formatWlp(verifiedLedger.official.wlp);
    const expectedUnits = formatUnits(verifiedLedger.official.units.total);

    expect(html).toContain('data-testid="hero-wlp-pill"');
    expect(html).toContain('data-testid="hero-wlp-display"');
    expect(html).toContain('data-testid="hero-units-display"');
    expect(html).toContain(expectedWlp);
    expect(html).toContain(expectedUnits);
    expect(html).toContain(PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS);
    expect(html).toContain("View Week Breakdown");
    expect(html).toContain(
      "Every official pick is digitally time-stamped and locked before kickoff - so nothing can ever be edited, deleted, or faked after a game starts.",
    );
  });

  it("renders the deepened 4-stage 200-Bet Law track, breakdown grid, inline SVG cumulative unit curve, and Why 200 Plays Matters card", () => {
    const html = renderToStaticMarkup(createElement(RecordPage));
    const gate = verifiedLedger.official.gate;
    const remaining = Math.max(0, gate.target - gate.clvBackedSettled);

    expect(html).toContain('data-testid="calibration-progress-card"');
    expect(html).toContain(`${gate.clvBackedSettled}/${gate.target}`);
    expect(html).toContain(`${remaining} plays to unlock`);

    for (const milestone of [
      "50 Early Signal",
      "100 Halfway Sample",
      "150 Tightening Variance",
      "200 Official Win-% Unlocked",
    ]) {
      expect(html).toContain(milestone);
    }

    expect(html).toContain('data-testid="settled-breakdown-grid"');
    expect(html).toContain("Settled W-L-P");
    expect(html).toContain("Net Units");
    expect(html).toContain("Return on Risked Units");
    expect(html).toContain("Spreads");
    expect(html).toContain("Totals");
    expect(html).toContain("Props &amp; Primetime");
    expect(html).toContain("<svg");
    expect(html).toContain('data-testid="why-200-plays-matters"');
    expect(html).toContain("Why 200 Plays Matters");
  });

  it("keeps raw cryptographic/audit jargon out of visible main cards and inside collapsed technical proof containers", () => {
    const html = renderToStaticMarkup(createElement(RecordPage));
    expect(html).toContain("Verify Pre-Kickoff Receipt (Technical Proof)");
    expect(html).toContain('data-testid="technical-receipt-accordion"');
    expect(html).not.toContain("<details open");

    const visibleMainCopy = stripDetailsBlocks(html);
    for (const forbiddenVisibleTerm of [
      "contentHash",
      "Merkle leaf",
      "canonical payload",
      "frozenAt",
      "verifiedLedger",
      "PRE-KICKOFF SHA-256",
      "Holiday Merkle Sniper",
      "pick_proof_receipts",
      "npm run verify:ledger",
      "HYPOTHETICAL_WALK_FORWARD_BACKTEST_NOT_LIVE",
      "OpenTimestamps",
      "OTS",
      "Brier",
      "ECE",
      "Sniper 5",
    ]) {
      expect(
        visibleMainCopy,
        `Visible main /record copy must not expose "${forbiddenVisibleTerm}"`,
      ).not.toContain(forbiddenVisibleTerm);
    }
  });

  it("uses dynamic PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS in /record/opengraph-image.tsx (never hardcoded +25.82u)", () => {
    const ogSrc = readFileSync(resolve(WEB_ROOT, "app/record/opengraph-image.tsx"), "utf8");
    expect(ogSrc).toContain("PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS");
    expect(ogSrc).not.toContain("+25.82u");
  });

  it("enforces US sportsbook terminology ('spread' instead of 'handicap') in honesty-contrast and load-gate-slate", () => {
    const honestyText = HONESTY_CONTRAST.map((item) => item.weDo).join(" ");
    expect(honestyText.toLowerCase()).not.toContain("handicap");
    expect(honestyText.toLowerCase()).toContain("spread");

    const loadGateSrc = readFileSync(resolve(WEB_ROOT, "lib/board/load-gate-slate.ts"), "utf8");
    expect(loadGateSrc).toContain("quoted spread (spread absent from the quote)");
    expect(loadGateSrc).toContain("matching spread (pick taken at");
    expect(loadGateSrc).not.toContain("quoted handicap (spread");
    expect(loadGateSrc).not.toContain("matching handicap (pick");
  });
});
