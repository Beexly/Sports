/**
 * Public pass-reason guard.
 *
 * The ingestion publisher stores operator text in GateDecision.reason —
 * including the sealed selection in parentheses and internal flag names — and
 * the web board used to render it verbatim. These tests pin the public
 * contract: no selection, no internal flags, no mid-token truncation, and no
 * rewriting of genuine plain-English refusals.
 */
import { describe, expect, it } from "vitest";
import { publicGateReason } from "./pass-reason";

/** The exact shape measured on production 2026-11-27 (/api/board/state). */
const LIVE_SELECTION_LEAK =
  'Pick held unpublished (SPREAD Florida Panthers -1.5): PUBLIC_PICKS_ENABLED gate closed; PUBLIC_PICKS_ENABLED is not "true"; no sealed pregame verdict for this game; walk-forward emission gate has not passed; fiveStageReceipt.schemaVersion m';

const INTERNAL_TOKENS = [
  "PUBLIC_PICKS_ENABLED",
  "fiveStageReceipt",
  "schemaVersion",
  "emission gate",
  "sealed pregame verdict",
  "Pick held unpublished",
  "publication blocked",
];

describe("publicGateReason", () => {
  it("publishes no selection, line, or internal flag from a real held-pick reason", () => {
    const out = publicGateReason(LIVE_SELECTION_LEAK);

    expect(out).not.toContain("Florida Panthers");
    expect(out).not.toContain("-1.5");
    expect(out).not.toContain("SPREAD");
    expect(out).not.toMatch(/[()]/);
    for (const token of INTERNAL_TOKENS) {
      expect(out.toLowerCase()).not.toContain(token.toLowerCase());
    }
  });

  it("never ends mid-token the way the 240-char writer bound did", () => {
    const out = publicGateReason(LIVE_SELECTION_LEAK);
    expect(out.trim().endsWith("m")).toBe(false);
    expect(out).toMatch(/[.!]$/);
  });

  it("names the global cause when release is paused, not a per-game data gap", () => {
    // Production 2026-11-29: 13 held NFL rows carried this exact shape and were
    // publicly told "we don't have a final pregame call on this game yet" while
    // still shipping an edgeIndex of 52-80 — the model HAD scored them. The
    // pause is site-wide; the individual game is not the deficiency.
    expect(publicGateReason(LIVE_SELECTION_LEAK)).toBe(
      "Held before publication: public release is paused right now.",
    );
    expect(publicGateReason('publication blocked: PUBLIC_PICKS_ENABLED is not "true"')).toBe(
      "Held before publication: public release is paused right now.",
    );
  });

  it("keeps the per-game cause when a global pause is not cited", () => {
    expect(
      publicGateReason(
        "Pick held unpublished (SPREAD WAS -6.5): no sealed pregame verdict for this game; walk-forward emission gate has not passed",
      ),
    ).toBe("Held before publication: this market hasn't cleared our final release check.");
    expect(
      publicGateReason("Pick held unpublished (TOTAL OVER 6.5): no sealed pregame verdict for this game"),
    ).toBe("Held before publication: we don't have a final pregame call on this game yet.");
    expect(
      publicGateReason("Pick held unpublished (TOTAL OVER 6.5): walk-forward emission gate has not passed"),
    ).toBe("Held before publication: this market hasn't cleared our final release check.");
    expect(
      publicGateReason("Pick held unpublished (SPREAD X -1.5): fiveStageReceipt.schemaVersion must be 2026-11"),
    ).toBe("Held before publication: the pregame receipt for this market isn't finalized.");
  });

  it("falls back to generic customer copy for unrecognised operator text", () => {
    expect(publicGateReason("Pick held unpublished (ML +140): publication blocked")).toBe(
      "Held before publication: it did not clear every publish gate.",
    );
  });

  it("passes genuine plain-English refusals through verbatim", () => {
    const plain =
      "Line within market efficiency band; model conviction below publishing threshold";
    expect(publicGateReason(plain)).toBe(plain);
    expect(publicGateReason("Not enough sportsbooks are pricing this game yet.")).toBe(
      "Not enough sportsbooks are pricing this game yet.",
    );
  });

  it("answers empty input with the shared honest default", () => {
    expect(publicGateReason(null)).toBe("We haven't scored this game yet.");
    expect(publicGateReason(undefined)).toBe("We haven't scored this game yet.");
    expect(publicGateReason("   ")).toBe("We haven't scored this game yet.");
  });
});