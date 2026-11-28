import crypto from "node:crypto";
import { describe, expect, it } from "vitest";
import {
  isTerminalV2PricingEnabled,
  STRIPE_AUP_SOFTWARE_DESCRIPTOR,
  TERMINAL_V2_TIERS,
} from "../lib/pricing/terminal-v2-tiers";
import {
  signGseEntV2Cookie,
  verifyGseEntV2Cookie,
} from "../lib/auth/gse-ent-v2-cookie";
import {
  verifyWhopV2LiteralSecretHmac,
  WHOP_V2_PINNED_API_VERSION_DATE,
} from "../lib/integrations/whop-v2-webhook";

describe("Terminal V2 pricing & gating", () => {
  it("defaults pricing gate to false and defines Open Field / Pro / Elite annual economics", () => {
    expect(isTerminalV2PricingEnabled({})).toBe(false);
    expect(isTerminalV2PricingEnabled({ NEXT_PUBLIC_TERMINAL_V2_PRICING_ENABLED: "true" })).toBe(true);
    const pro = TERMINAL_V2_TIERS.find((t) => t.id === "GSE_PRO");
    const elite = TERMINAL_V2_TIERS.find((t) => t.id === "GSE_ELITE");
    expect(pro?.monthlyUsd).toBe(39);
    expect(pro?.annualUsd).toBe(299);
    expect(elite?.monthlyUsd).toBe(79);
    expect(elite?.annualUsd).toBe(599);
    expect(STRIPE_AUP_SOFTWARE_DESCRIPTOR).toContain("No Wagers Accepted");
  });

  it("signs, verifies, expires, and revokes gse_ent_v2 cookies", () => {
    const secret = "test_cookie_signing_secret_2026_v2";
    const tok = signGseEntV2Cookie(
      { userId: "usr_1", tier: "GSE_ELITE", interval: "year", status: "ACTIVE" },
      { nowSec: 1_000_000, ttlSec: 900, secret },
    );
    const ok = verifyGseEntV2Cookie(tok, { nowSec: 1_000_100, secret });
    expect(ok?.tier).toBe("GSE_ELITE");
    expect(verifyGseEntV2Cookie(tok, { nowSec: 1_000_901, secret })).toBeNull();
    expect(
      verifyGseEntV2Cookie(tok, {
        nowSec: 1_000_100,
        secret,
        isRevoked: (id) => id === "usr_1",
      }),
    ).toBeNull();
  });

  it("verifies Whop webhooks with literal UTF-8 ws_ secret and deduplicates webhook-id", () => {
    expect(WHOP_V2_PINNED_API_VERSION_DATE).toBe("2026-08-14");
    const secret = "ws_literal_secret_not_base64_2026";
    const nowSec = 1_795_300_000;
    const webhookId = "msg_v2_test_001";
    const rawBody = JSON.stringify({
      id: webhookId,
      type: "membership.activated",
      api_version: "v1",
      api_version_date: "2026-08-14",
      timestamp: String(nowSec),
      account_id: "acct_whop_1",
      data: { user: { id: "u_whop_1", email: "member@example.com" } },
    });
    const sig = crypto
      .createHmac("sha256", Buffer.from(secret, "utf8"))
      .update(`${webhookId}.${nowSec}.${rawBody}`, "utf8")
      .digest("base64");

    const first = verifyWhopV2LiteralSecretHmac({
      rawBody,
      webhookId,
      webhookTimestamp: String(nowSec),
      webhookSignature: `v1,${sig}`,
      secret,
      nowSec,
    });
    expect(first.duplicate).toBe(false);
    expect(first.envelope.account_id).toBe("acct_whop_1");

    const second = verifyWhopV2LiteralSecretHmac({
      rawBody,
      webhookId,
      webhookTimestamp: String(nowSec),
      webhookSignature: `v1,${sig}`,
      secret,
      nowSec,
    });
    expect(second.duplicate).toBe(true);
  });
});
