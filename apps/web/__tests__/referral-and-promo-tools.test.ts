import { describe, expect, it } from "vitest";
import { InMemoryStoreCreditStore } from "@/lib/billing/store-credit-ledger";
import {
  buildFtcCompliantShareCopy,
  InMemoryReferralRegistry,
  normalizeReferralEmail,
  settleReferralCreditBackPass,
  UPGRADE_CREDIT_CENTS,
} from "@/lib/referrals/referral-ladder";

describe("Double-opt-in referral ladder & anti-fraud gates", () => {
  it("normalizes Gmail dots and +aliases and blocks disposable inbox domains", () => {
    expect(normalizeReferralEmail("A.l.i.c.e+promo99@googlemail.com")).toEqual({
      ok: true,
      canonicalEmail: "alice@gmail.com",
    });
    expect(normalizeReferralEmail("fraud@mailinator.com")).toEqual({
      ok: false,
      canonicalEmail: null,
      reason: "disposable_domain_blocked",
    });
  });

  it("enforces double-opt-in verification, self-referral block, deduplication, and IP velocity cap", () => {
    const reg = new InMemoryReferralRegistry({ maxPerIp24h: 3 });
    const now = 1_795_900_000_000;

    // Self-referral via +alias is blocked
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "a.lice+self@googlemail.com",
        emailVerified: true,
        ipHash: "ip_1",
        occurredAtMs: now,
      }).reason,
    ).toBe("self_referral_blocked");

    // Unverified opt-in does not increment verifiedCount
    const unverified = reg.recordAttempt({
      referrerEmail: "alice@gmail.com",
      refereeEmail: "bob@example.com",
      emailVerified: false,
      ipHash: "ip_1",
      occurredAtMs: now,
    });
    expect(unverified.counted).toBe(false);
    expect(unverified.verifiedCount).toBe(0);

    // 5 verified referrals across distinct IPs unlock TIER_5_CREDIT_BACK_SLATE_PASS
    for (let i = 1; i <= 5; i++) {
      const res = reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: `friend${i}@example.com`,
        emailVerified: true,
        ipHash: `ip_${Math.ceil(i / 2)}`,
        occurredAtMs: now + i * 1000,
      });
      expect(res.counted).toBe(true);
    }
    expect(reg.verifiedCountFor("alice+check@gmail.com")).toBe(5);

    // Duplicate referee via +alias blocked
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "friend1+dup@example.com",
        emailVerified: true,
        ipHash: "ip_99",
        occurredAtMs: now + 9000,
      }).reason,
    ).toBe("duplicate_referee_blocked");

    // 4th attempt on same IP within 24h hits velocity cap
    for (let j = 1; j <= 3; j++) {
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: `vel${j}@example.com`,
        emailVerified: true,
        ipHash: "ip_shared",
        occurredAtMs: now + 10_000 + j,
      });
    }
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "vel4@example.com",
        emailVerified: true,
        ipHash: "ip_shared",
        occurredAtMs: now + 10_010,
      }).reason,
    ).toBe("ip_velocity_cap_exceeded");
  });

  it("places FTC 16 CFR 255 material-connection disclosure BEFORE the referral URL", () => {
    const copy = buildFtcCompliantShareCopy("garrett42");
    const disclosureIdx = copy.toLowerCase().indexOf("full disclosure:");
    const urlIdx = copy.indexOf("https://");
    expect(disclosureIdx).toBeGreaterThan(-1);
    expect(urlIdx).toBeGreaterThan(disclosureIdx);
  });

  it("wires the 5-referral Credit-Back Replacement Slate Pass directly to store-credit-ledger.ts", async () => {
    const store = new InMemoryStoreCreditStore();
    const settledNeg = await settleReferralCreditBackPass({
      referralAwardId: "ref_5_alice",
      slateKey: "nfl-2026-w12-sunday",
      equivalentPackPriceCents: 1400,
      choice: "upgrade-credit",
      plays: [
        { pickId: "p1", result: "WIN", americanPrice: -110 },
        { pickId: "p2", result: "LOSS", americanPrice: -110 },
      ],
      store,
    });
    expect(settledNeg.minted).toBe(true);
    expect(settledNeg.reason).toBe("minted");
    expect(settledNeg.record?.grantedCents).toBe(UPGRADE_CREDIT_CENTS);
  });
});
