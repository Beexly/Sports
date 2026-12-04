import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  evaluateEntitlementPolicy,
  sanitizeAgUiEventForTier,
  serializeAgUiSseEvent,
} from "../index.js";

describe("AG-UI fail-closed Casbin entitlement & zero-jargon redaction", () => {
  it("enforces fail-closed defaults on unknown and free tiers", () => {
    assert.equal(evaluateEntitlementPolicy("unknown_tier", "stage5:official_picks", "read").allowed, false);
    assert.equal(evaluateEntitlementPolicy("free", "blueprint:public_environment", "read").allowed, true);
    assert.equal(evaluateEntitlementPolicy("free", "stage5:official_picks", "read").allowed, false);
    assert.equal(evaluateEntitlementPolicy("free", "stage5:fair_odds", "read").allowed, false);
    assert.equal(evaluateEntitlementPolicy("pro", "stage5:official_picks", "read").allowed, true);
    assert.equal(evaluateEntitlementPolicy("pro", "stage5:official_picks", "publish").allowed, false);
    assert.equal(evaluateEntitlementPolicy("admin", "stage5:official_picks", "publish").allowed, true);
  });

  it("redacts Stage 5 payloads on STATE_SNAPSHOT and STATE_DELTA for non-pro tiers", () => {
    const snapEvent = {
      type: "STATE_SNAPSHOT" as const,
      timestampMs: 1700000000000,
      snapshot: {
        matchup: "KC @ LA",
        chaosScore: 52,
        official_picks: [{ selection: "KC -3.5", price: -110 }],
        fair_odds: 0.56,
        nested: { kellyFraction: 0.025, roof: "dome" },
      },
    };

    const freeSafe = sanitizeAgUiEventForTier(snapEvent, "free");
    assert.equal(freeSafe.type, "STATE_SNAPSHOT");
    assert.equal("official_picks" in freeSafe.snapshot, false);
    assert.equal("fair_odds" in freeSafe.snapshot, false);
    assert.equal((freeSafe.snapshot.nested as Record<string, unknown>).roof, "dome");
    assert.equal("kellyFraction" in (freeSafe.snapshot.nested as Record<string, unknown>), false);
    assert.equal(freeSafe.snapshot.stage5Redacted, true);

    const sseFree = serializeAgUiSseEvent(snapEvent, "guest");
    assert.ok(sseFree.startsWith("data: ") && sseFree.endsWith("\n\n"));
    assert.equal(sseFree.includes("KC -3.5"), false);

    const deltaEvent = {
      type: "STATE_DELTA" as const,
      timestampMs: 1700000000001,
      delta: [
        { op: "replace" as const, path: "/chaosScore", value: 55 },
        { op: "add" as const, path: "/official_picks/0", value: { selection: "HOU +3" } },
      ],
    };
    const freeDelta = sanitizeAgUiEventForTier(deltaEvent, "free");
    assert.equal(freeDelta.type, "STATE_DELTA");
    assert.equal(freeDelta.delta[0].value, 55);
    assert.equal(freeDelta.delta[1].op, "remove");
    assert.equal(freeDelta.delta[1].value, undefined);

    const proSnap = sanitizeAgUiEventForTier(snapEvent, "pro");
    assert.equal(proSnap.type, "STATE_SNAPSHOT");
    assert.ok(Array.isArray(proSnap.snapshot.official_picks));
  });

  it("scrubs technical jargon from consumer TEXT_MESSAGE_CONTENT deltas", () => {
    const msg = {
      type: "TEXT_MESSAGE_CONTENT" as const,
      timestampMs: 1700000000002,
      messageId: "m1",
      delta: "High EPA and CPOE spike driven by Sinkhorn weights over 10,000 worlds.",
    };
    const clean = sanitizeAgUiEventForTier(msg, "pro");
    assert.equal(clean.type, "TEXT_MESSAGE_CONTENT");
    assert.equal(/\b(EPA|CPOE|Sinkhorn)\b/i.test(clean.delta), false);
    assert.equal(/10,000\s+worlds/i.test(clean.delta), false);
  });
});
