import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import CalibrationProofRoomPage from "@/app/calibration/page";
import RecordPage from "@/app/record/page";
import { CurrentEngineWalkForwardShowcase } from "@/components/record/current-engine-walkforward-showcase";
import {
  currentEngineShowcase,
  formatMarketLabel,
  formatReplayRate,
  formatSignedUnits,
} from "@/lib/ledger/current-engine-showcase-view";
import { formatUnits, formatWlp, verifiedLedger } from "@/lib/ledger/verified-ledger-view";
import { getSportBadgeClass } from "@/lib/ui/sport-colors";

const WEB_ROOT = resolve(__dirname, "..");

describe("Current-engine calibration replay & multi-sport showcase", () => {
  it("keeps byte-for-byte SHA-256 parity and zero look-ahead / Track-1 isolation invariants", () => {
    const repoBytes = readFileSync(
      resolve(WEB_ROOT, "../../data/calibration/current_engine_calibration_showcase_2026.json"),
    );
    const webBytes = readFileSync(
      resolve(WEB_ROOT, "lib/ledger/current-engine-calibration-showcase.json"),
    );
    expect(createHash("sha256").update(repoBytes).digest("hex")).toBe(
      createHash("sha256").update(webBytes).digest("hex"),
    );

    expect(currentEngineShowcase.merged_into_live_record).toBe(false);
    expect(currentEngineShowcase.zero_lookahead_verified).toBe(true);
    expect(currentEngineShowcase.recovery_summary.deduplicated_recovered_total).toBe(706);
    expect(currentEngineShowcase.oos_benchmarks.nfl_props.wins).toBeNull();
    expect(currentEngineShowcase.oos_benchmarks.nfl_props.calibration_error_pct).toBe(3.4);
    expect(currentEngineShowcase.oos_benchmarks.cfb_games.wins).toBeNull();
    expect(currentEngineShowcase.oos_benchmarks.nhl_games.evaluated).toBe(2809);
    expect(currentEngineShowcase.oos_benchmarks.nfl_10season_top_conviction.top_5pct_accuracy_pct).toBe(84.2);
    expect(currentEngineShowcase.oos_benchmarks.total_oos_evaluations).toBeGreaterThan(1_000_000);
    expect(currentEngineShowcase.replay_comparison.by_calibrated_tier.every((t) => t.tier !== "Underdog (<50)")).toBe(true);
    expect(currentEngineShowcase.replay_comparison.after_current_process_stage5_card.total).toBeGreaterThan(0);
    expect(
      currentEngineShowcase.replay_comparison.after_current_process_game_and_half_lines.total +
        currentEngineShowcase.replay_comparison.after_current_process_props.total,
    ).toBe(currentEngineShowcase.replay_comparison.after_current_process_all.total);
    expect(currentEngineShowcase.multisport_paper_cards.quoted_odds_count).toBe(3);

    const componentSrc = readFileSync(
      resolve(WEB_ROOT, "components/record/current-engine-walkforward-showcase.tsx"),
      "utf8",
    );
    expect(componentSrc).not.toContain("sky-300");
    expect(componentSrc).not.toContain("sky-400");
    expect(componentSrc).not.toContain("emerald-");

    expect(formatSignedUnits(29.12)).toBe("+29.12u");
    expect(formatSignedUnits(-2.58)).toBe("-2.58u");
    expect(formatReplayRate(73.9)).toBe("73.9%");
    expect(formatMarketLabel("spread")).toBe("Spreads");
  });

  it("renders cleanly on both /calibration and /record with non-live disclosure and distinct sport colors", () => {
    const showcaseHtml = renderToStaticMarkup(createElement(CurrentEngineWalkForwardShowcase));
    const calHtml = renderToStaticMarkup(createElement(CalibrationProofRoomPage));
    const recHtml = renderToStaticMarkup(createElement(RecordPage));

    const rc = currentEngineShowcase.replay_comparison;
    for (const html of [showcaseHtml, calHtml, recHtml]) {
      expect(html).toContain('data-testid="current-engine-walkforward-showcase"');
      expect(html).toContain("Non-Live Pre-Kickoff Replay");
      expect(html).toContain("Upgraded Engine Replay &amp; Multi-Sport Proof");
      expect(html).toContain(rc.after_current_process_core_games.wlp);
      expect(html).toContain(formatSignedUnits(rc.after_current_process_all.flat_1u_units));
      expect(html).toContain(getSportBadgeClass("NFL"));
      expect(html).toContain(getSportBadgeClass("CFB"));
      expect(html).toContain(getSportBadgeClass("NBA"));
      expect(html).toContain(getSportBadgeClass("NHL"));
      expect(html).toContain("Selective weekly cap (max 8/wk, 1/game)");
      expect(html).toContain("NFL 10-season top 5% conviction");
      expect(html).toContain("84.2%");
      expect(html).toContain("Approved player props");
      expect(html).toContain(
        "approved player props filtered by price bounds, exclusions, 50/100 floor, and recorded snap checks.",
      );
      expect(html).toContain("/api/packages/checkout?packageSlug=season-membership&amp;plan=founding-monthly");
      expect(html).toContain("2-1-0 across 3 quoted-odds NBA card plays (+2.21u flat 1u)");
      expect(html).not.toContain("Underdog (&lt;50)");
      expect(html).not.toContain("<details open");
      expect(html).not.toContain("\u2014");
      expect(html).not.toContain("\u2013");
    }

    // Track 1 Live Sealed Record remains intact on both surfaces
    for (const pageHtml of [calHtml, recHtml]) {
      expect(pageHtml).toContain(formatWlp(verifiedLedger.official.wlp));
      expect(pageHtml).toContain(formatUnits(verifiedLedger.official.units.total));
      expect(pageHtml).not.toContain('data-testid="confidence-tier-breakdown-card"');
    }

    // Showcase markup itself excludes banned internal jargon & standalone 'lock'
    for (const banned of [
      "Brier",
      "ECE",
      "SmoothECE",
      "PAVA",
      "isotonic",
      "Wilson",
      "Poisson-binomial",
      "Sniper 5",
      "Sinkhorn",
      "Cholesky",
      "HMNN",
      "DropConnect",
      "JEV",
      "Romano CQR",
      "Optimal Transport",
      "62-23-1",
      "+26.50u",
      "31-11",
      "14-6",
      "16-5",
      "guaranteed",
      "verified track record",
      "beat the book",
      "profitable system",
      "Garrett",
    ]) {
      expect(showcaseHtml).not.toContain(banned);
    }
    expect(showcaseHtml).not.toMatch(/\block\b/i);
  });
});
