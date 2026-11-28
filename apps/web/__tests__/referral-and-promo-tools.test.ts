import { NextRequest } from "next/server";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { InMemoryStoreCreditStore } from "@/lib/billing/store-credit-ledger";
import {
  buildFtcCompliantShareCopy,
  InMemoryReferralRegistry,
  normalizeReferralEmail,
  settleReferralCreditBackPass,
  UPGRADE_CREDIT_CENTS,
} from "@/lib/referrals/referral-ladder";
import { PromoEvClient } from "@/app/tools/promo-ev/promo-ev-client";
import { RewardsClient } from "@/app/rewards/rewards-client";

const authMocks = vi.hoisted(() => ({ auth: vi.fn() }));
vi.mock("@/lib/auth", () => ({ auth: authMocks.auth }));

afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
  authMocks.auth.mockReset();
});

describe("Double-opt-in referral ladder & anti-fraud gates", () => {
  it("normalizes Gmail dots/+aliases, strips trailing DNS dots, rejects leading '+alice', and blocks disposable domains + subdomains", () => {
    expect(normalizeReferralEmail("A.l.i.c.e+promo99@googlemail.com.")).toEqual({
      ok: true,
      canonicalEmail: "alice@gmail.com",
    });
    expect(normalizeReferralEmail("+alice@gmail.com")).toEqual({
      ok: false,
      canonicalEmail: null,
      reason: "invalid_email",
    });
    expect(normalizeReferralEmail("fraud@mailinator.com")).toEqual({
      ok: false,
      canonicalEmail: null,
      reason: "disposable_domain_blocked",
    });
    expect(normalizeReferralEmail("fraud@sub.mailinator.com.")).toEqual({
      ok: false,
      canonicalEmail: null,
      reason: "disposable_domain_blocked",
    });
  });

  it("enforces double-opt-in, self-referral block, deduplication, metadata sanity, and backdate-proof IP velocity cap", () => {
    const reg = new InMemoryReferralRegistry({ maxPerIp24h: 3 });
    const now = 1_795_900_000_000;

    // Reject NaN timestamp or empty ipHash
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "bob@example.com",
        emailVerified: true,
        ipHash: "   ",
        occurredAtMs: now,
      }).reason,
    ).toBe("invalid_attempt_metadata");
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "bob@example.com",
        emailVerified: true,
        ipHash: "ip_1",
        occurredAtMs: Number.NaN,
      }).reason,
    ).toBe("invalid_attempt_metadata");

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

    // 3 attempts on ip_shared succeed; a backdated attempt cannot evict them to smuggle a 4th!
    for (let j = 1; j <= 3; j++) {
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: `vel${j}@example.com`,
        emailVerified: true,
        ipHash: "ip_shared",
        occurredAtMs: now + 10_000 + j,
      });
    }
    // Backdated attempt 2 hours earlier (still within 24h of the 3 attempts) must hit cap AND preserve prior timestamps
    expect(
      reg.recordAttempt({
        referrerEmail: "alice@gmail.com",
        refereeEmail: "vel_backdate@example.com",
        emailVerified: true,
        ipHash: "ip_shared",
        occurredAtMs: now - 7_200_000,
      }).reason,
    ).toBe("ip_velocity_cap_exceeded");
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

  it("places FTC 16 CFR 255 material-connection disclosure BEFORE the referral URL and falls back to demo on whitespace", () => {
    const copy = buildFtcCompliantShareCopy("garrett42");
    const disclosureIdx = copy.toLowerCase().indexOf("full disclosure:");
    const urlIdx = copy.indexOf("https://");
    expect(disclosureIdx).toBeGreaterThan(-1);
    expect(urlIdx).toBeGreaterThan(disclosureIdx);

    const blankCopy = buildFtcCompliantShareCopy("   ");
    expect(blankCopy).toContain("?ref=demo");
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

  it("renders 0x @ 5.0% on explicit no-rollover preset in PromoEvClient and renders ?ref= banner in RewardsClient", async () => {
    const { createElement } = await import("react");
    const promoHtml = renderToStaticMarkup(createElement(PromoEvClient));
    expect(promoHtml).toContain("+$100.00");
    expect(promoHtml).toContain("0x @");
    expect(promoHtml).not.toContain("1x @");

    const rewardsHtml = renderToStaticMarkup(
      createElement(RewardsClient, { initialReferredBy: "garrett42" }),
    );
    expect(rewardsHtml).toContain("garrett42");
    expect(rewardsHtml).toContain("Referral link detected");
  });

  it("prevents client self-attestation of emailVerified on POST /api/referrals while allowing CRON_SECRET double-opt-in callbacks", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-11-28T15:00:00Z"));
    vi.stubEnv("CRON_SECRET", "ref-cron-secret");

    const { POST } = await import("@/app/api/referrals/route");

    // 1. Anonymous caller -> 401
    authMocks.auth.mockResolvedValue(null);
    const anonRes = await POST(
      new NextRequest("http://localhost/api/referrals", {
        method: "POST",
        body: JSON.stringify({ refereeEmail: "friend@example.com", emailVerified: true }),
      }),
    );
    expect(anonRes.status).toBe(401);

    // 2. Signed-in member passing emailVerified: true is forced to pending double-opt-in (counted: false)
    authMocks.auth.mockResolvedValue({ user: { email: "member_host@example.com" } });
    const sessionRes = await POST(
      new NextRequest("http://localhost/api/referrals", {
        method: "POST",
        headers: { "x-forwarded-for": "203.0.113.10" },
        body: JSON.stringify({ refereeEmail: "friend_pending@example.com", emailVerified: true }),
      }),
    );
    expect(sessionRes.status).toBe(200);
    const sessionBody = await sessionRes.json();
    expect(sessionBody.counted).toBe(false);
    expect(sessionBody.reason).toBe("email_unverified_pending_double_opt_in");

    // 3. Verified CRON_SECRET callback records double-opt-in confirmation across >3 distinct referrers
    // from the same cron worker IP without collapsing onto a shared server IP bucket
    for (let u = 1; u <= 4; u++) {
      authMocks.auth.mockResolvedValue({ user: { email: `host_${u}@example.com` } });
      await POST(
        new NextRequest("http://localhost/api/referrals", {
          method: "POST",
          headers: { "x-vercel-forwarded-for": `198.51.100.${10 + u}` },
          body: JSON.stringify({ refereeEmail: `referee_${u}@example.com` }),
        }),
      );
      const cronRes = await POST(
        new NextRequest("http://localhost/api/referrals", {
          method: "POST",
          headers: {
            authorization: "Bearer ref-cron-secret",
            // Identical cron worker IP on every callback!
            "x-vercel-forwarded-for": "10.0.0.5",
          },
          body: JSON.stringify({
            referrerEmail: `host_${u}@example.com`,
            refereeEmail: `referee_${u}@example.com`,
            emailVerified: true,
          }),
        }),
      );
      expect(cronRes.status).toBe(200);
      const cronBody = await cronRes.json();
      expect(cronBody.counted).toBe(true);
      expect(cronBody.verifiedCount).toBe(1);
    }

    // 4. Forged leftmost X-Forwarded-For cannot bypass the invite IP velocity cap when trusted edge IP is fixed
    authMocks.auth.mockResolvedValue({ user: { email: "abuser@example.com" } });
    for (let k = 1; k <= 4; k++) {
      await POST(
        new NextRequest("http://localhost/api/referrals", {
          method: "POST",
          headers: {
            "x-forwarded-for": `1.2.3.${k}, 198.51.100.99`,
          },
          body: JSON.stringify({ refereeEmail: `abuse_ref_${k}@example.com` }),
        }),
      );
      const confirmRes = await POST(
        new NextRequest("http://localhost/api/referrals", {
          method: "POST",
          headers: {
            authorization: "Bearer ref-cron-secret",
            "x-vercel-forwarded-for": "10.0.0.5",
          },
          body: JSON.stringify({
            referrerEmail: "abuser@example.com",
            refereeEmail: `abuse_ref_${k}@example.com`,
            emailVerified: true,
          }),
        }),
      );
      const confirmBody = await confirmRes.json();
      if (k <= 3) {
        expect(confirmBody.counted).toBe(true);
      } else {
        expect(confirmBody.counted).toBe(false);
        expect(confirmBody.reason).toBe("ip_velocity_cap_exceeded");
      }
    }

    // 5. Unattributed CRON_SECRET callback (no prior pending invite for that referrer/referee pair and no refereeIp) returns 422
    const unattributedCron = await POST(
      new NextRequest("http://localhost/api/referrals", {
        method: "POST",
        headers: { authorization: "Bearer ref-cron-secret" },
        body: JSON.stringify({
          referrerEmail: "wrong_referrer@example.com",
          refereeEmail: "friend_pending@example.com",
          emailVerified: true,
        }),
      }),
    );
    expect(unattributedCron.status).toBe(422);
    const unattrBody = await unattributedCron.json();
    expect(unattrBody.reason).toBe("missing_referee_ip_attribution");
  });
});
