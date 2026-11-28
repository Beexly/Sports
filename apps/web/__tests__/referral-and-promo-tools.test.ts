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

    // Multi-day (>24h) backdate attack after a single seed at now: monotonic per-IP clock caps at 3 total
    const deepBackdateReg = new InMemoryReferralRegistry({ maxPerIp24h: 3 });
    const dayMs = 86_400_000;
    expect(
      deepBackdateReg.recordAttempt({
        referrerEmail: "host_deep@example.com",
        refereeEmail: "seed0@example.com",
        emailVerified: true,
        ipHash: "ip_deep_backdate",
        occurredAtMs: now,
      }).counted,
    ).toBe(true);
    let deepRejected = 0;
    for (let b = 1; b <= 10; b++) {
      const deepRes = deepBackdateReg.recordAttempt({
        referrerEmail: "host_deep@example.com",
        refereeEmail: `backdated_${b}@example.com`,
        emailVerified: true,
        ipHash: "ip_deep_backdate",
        occurredAtMs: now - 2 * dayMs - b * 1000,
      });
      if (!deepRes.counted) {
        expect(deepRes.reason).toBe("ip_velocity_cap_exceeded");
        deepRejected += 1;
      }
    }
    expect(deepBackdateReg.verifiedCountFor("host_deep@example.com")).toBe(3);
    expect(deepRejected).toBe(8);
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

    const { GET, POST } = await import("@/app/api/referrals/route");

    // 0. GET /api/referrals enforces 02:30-06:30 CT Neon Sleep Window BEFORE calling auth()
    authMocks.auth.mockClear();
    vi.setSystemTime(new Date("2026-11-28T09:15:00Z")); // 03:15 CST
    const sleepGet = await GET(new NextRequest("http://localhost/api/referrals"));
    expect(sleepGet.status).toBe(503);
    expect(authMocks.auth).not.toHaveBeenCalled();

    vi.setSystemTime(new Date("2026-11-28T15:00:00Z"));

    // 1. Anonymous caller -> 401 on both GET and POST
    authMocks.auth.mockResolvedValue(null);
    const anonGet = await GET(new NextRequest("http://localhost/api/referrals"));
    expect(anonGet.status).toBe(401);

    const anonRes = await POST(
      new NextRequest("http://localhost/api/referrals", {
        method: "POST",
        body: JSON.stringify({ refereeEmail: "friend@example.com", emailVerified: true }),
      }),
    );
    expect(anonRes.status).toBe(401);

    // 2. Signed-in member passing emailVerified: true is forced to pending double-opt-in (counted: false), and GET returns snapshot
    authMocks.auth.mockResolvedValue({ user: { email: "member_host@example.com" } });
    const authedGet = await GET(new NextRequest("http://localhost/api/referrals"));
    expect(authedGet.status).toBe(200);
    const authedGetBody = await authedGet.json();
    expect(authedGetBody.verifiedCount).toBe(0);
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

    // 6. Malformed non-hex refereeIpHash is rejected with 422 invalid_referee_ip_hash, while uppercase 24-char hex is canonicalized to lowercase
    const badHashCron = await POST(
      new NextRequest("http://localhost/api/referrals", {
        method: "POST",
        headers: { authorization: "Bearer ref-cron-secret" },
        body: JSON.stringify({
          referrerEmail: "host_1@example.com",
          refereeEmail: "bad_hash_ref@example.com",
          refereeIpHash: "not-a-valid-24-hex-hash!!",
          emailVerified: true,
        }),
      }),
    );
    expect(badHashCron.status).toBe(422);
    expect((await badHashCron.json()).reason).toBe("invalid_referee_ip_hash");

    const upperHex = "ABCDEF0123456789ABCDEF01";
    for (let c = 1; c <= 4; c++) {
      const hexRes = await POST(
        new NextRequest("http://localhost/api/referrals", {
          method: "POST",
          headers: { authorization: "Bearer ref-cron-secret" },
          body: JSON.stringify({
            referrerEmail: "hex_host@example.com",
            refereeEmail: `hex_ref_${c}@example.com`,
            refereeIpHash: c % 2 === 0 ? upperHex : upperHex.toLowerCase(),
            emailVerified: true,
          }),
        }),
      );
      const hexBody = await hexRes.json();
      if (c <= 3) {
        expect(hexBody.counted).toBe(true);
      } else {
        expect(hexBody.counted).toBe(false);
        expect(hexBody.reason).toBe("ip_velocity_cap_exceeded");
      }
    }
  });

  it("enforces 7-day pendingInvites TTL expiration, true LRU recency eviction, and per-IP pending flood isolation", () => {
    const t0 = 1_760_000_000_000;
    const dayMs = 86_400_000;

    // (a) 7d TTL expiry
    const ttlReg = new InMemoryReferralRegistry({ maxPendingInvites: 16 });
    ttlReg.recordAttempt({
      referrerEmail: "host@example.com",
      refereeEmail: "expire_me@example.com",
      emailVerified: false,
      ipHash: "ip_ttl_1",
      occurredAtMs: t0,
    });
    expect(ttlReg.pendingIpHashFor("host@example.com", "expire_me@example.com", t0 + 6 * dayMs)).toBe(
      "ip_ttl_1",
    );
    expect(
      ttlReg.pendingIpHashFor("host@example.com", "expire_me@example.com", t0 + 8 * dayMs),
    ).toBeNull();

    // (b) True LRU eviction (touching slot 0 promotes it to MRU so slot 1 is evicted instead)
    const lruReg = new InMemoryReferralRegistry({ maxPendingInvites: 16, maxPendingPerIp: 4 });
    for (let i = 0; i < 16; i++) {
      lruReg.recordAttempt({
        referrerEmail: `host_${i}@example.com`,
        refereeEmail: `guest_${i}@example.com`,
        emailVerified: false,
        ipHash: `ip_distinct_${i}`,
        occurredAtMs: t0 + i * 1000,
      });
    }
    // Touch slot 0 so it becomes MRU
    expect(lruReg.pendingIpHashFor("host_0@example.com", "guest_0@example.com", t0 + 20_000)).toBe(
      "ip_distinct_0",
    );
    // Insert 17th entry -> evicts LRU slot 1 while keeping MRU slot 0 alive
    lruReg.recordAttempt({
      referrerEmail: "host_16@example.com",
      refereeEmail: "guest_16@example.com",
      emailVerified: false,
      ipHash: "ip_distinct_16",
      occurredAtMs: t0 + 21_000,
    });
    expect(lruReg.pendingIpHashFor("host_0@example.com", "guest_0@example.com", t0 + 22_000)).toBe(
      "ip_distinct_0",
    );
    expect(
      lruReg.pendingIpHashFor("host_1@example.com", "guest_1@example.com", t0 + 22_000),
    ).toBeNull();

    // (c) Single attacker IP cannot flood pendingInvites or evict a victim's pending invite
    const floodReg = new InMemoryReferralRegistry({ maxPendingInvites: 16, maxPerIp24h: 3 });
    floodReg.recordAttempt({
      referrerEmail: "victim_host@example.com",
      refereeEmail: "victim_friend@example.com",
      emailVerified: false,
      ipHash: "ip_honest_victim",
      occurredAtMs: t0,
    });
    let floodBlockedCount = 0;
    for (let j = 0; j < 25; j++) {
      const res = floodReg.recordAttempt({
        referrerEmail: "attacker@example.com",
        refereeEmail: `spam_${j}@example.com`,
        emailVerified: false,
        ipHash: "ip_single_attacker",
        occurredAtMs: t0 + 1000 + j,
      });
      if (res.reason === "ip_velocity_cap_exceeded") {
        floodBlockedCount += 1;
      }
    }
    expect(floodBlockedCount).toBe(19);
    expect(
      floodReg.pendingIpHashFor("victim_host@example.com", "victim_friend@example.com", t0 + 5000),
    ).toBe("ip_honest_victim");
  });
});
