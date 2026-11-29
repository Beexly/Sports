import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { promises as fs } from "node:fs";
import os from "node:os";
import path from "node:path";
import type { ReactNode } from "react";

vi.mock("@/components/ui/nav", () => ({ Nav: (): null => null }));
vi.mock("@/components/ui/footer", () => ({ Footer: (): null => null }));
vi.mock("@/components/motion/reveal", () => ({
  Reveal: ({ children }: { children: ReactNode }) => children,
  Stagger: ({ children }: { children: ReactNode[] }) => children,
}));

import {
  calculateBonusBetSnr,
  calculateDepositMatchRollover,
  calculateProfitBoost,
  calculateSecondChanceBet,
  PROMO_EV_FORMULAS,
} from "@/lib/tools/promo-ev";
import {
  deriveReferralCode,
  FTC_REFERRAL_DISCLOSURE,
  isSelfReferral,
  mintVerificationToken,
  nextReferralTier,
  normalizeEmailForFraudCheck,
  redactEmail,
  REFERRAL_LADDER_TIERS,
  resolveReferralTier,
  RewardsSecretUnconfiguredError,
  setReferralVerificationDispatcher,
  verifyVerificationToken,
  type ReferralVerificationDispatchPayload,
} from "@/lib/rewards/referral-ladder";
import {
  createFileRewardsStore,
  createInMemoryRewardsStore,
} from "@/lib/rewards/rewards-store";
import { settlePack, UPGRADE_CREDIT_CENTS } from "@/lib/billing/store-credit-ledger";
import { resetRateLimits } from "@/lib/api/rate-limit";
import { POST as referralPost, GET as referralGet } from "@/app/api/rewards/referral/route";
import {
  POST as creditBackPost,
  GET as creditBackGet,
} from "@/app/api/rewards/credit-back/route";
import PromoEvCalculatorPage from "@/app/tools/promo-ev/page";
import ToolsHubPage from "@/app/tools/page";
import RewardsPage from "@/app/rewards/page";

const TRUST_GATE_BANNED_PHRASES = [
  "guaranteed",
  "sure thing",
  "risk-free",
  "risk free",
  "riskless",
  "easy money",
  "free money",
  "can't lose",
  "cant lose",
  "verified track record",
  "guaranteed profit",
  "guaranteed roi",
  "guaranteed winner",
  "lock of the day",
  "automatic winner",
  "beat the book",
  "insider information",
  "profitable system",
  "no risk",
  "100% chance",
  "sinkhorn",
  "cholesky",
  "jev",
];

const ENV_KEYS = [
  "CRON_SECRET",
  "GSE_REWARDS_ADMIN_SECRET",
  "GSE_REWARDS_SECRET",
  "GSE_REWARDS_STORE_PATH",
  "GSE_IAP_ENFORCE",
  "GSE_IAP_AUDIENCE",
  "VERCEL_ENV",
] as const;

const savedEnv: Partial<Record<(typeof ENV_KEYS)[number], string | undefined>> = {};
const tmpFiles: string[] = [];

function makeTempStorePath(tag: string): string {
  const filePath = path.join(
    os.tmpdir(),
    `gse-rewards-test-${tag}-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.json`,
  );
  tmpFiles.push(filePath);
  return filePath;
}

beforeEach(() => {
  resetRateLimits();
  for (const key of ENV_KEYS) {
    savedEnv[key] = process.env[key];
  }
});

afterEach(async () => {
  for (const key of ENV_KEYS) {
    const val = savedEnv[key];
    if (val === undefined) {
      delete process.env[key];
    } else {
      process.env[key] = val;
    }
  }
  for (const file of tmpFiles.splice(0)) {
    await fs.rm(file, { force: true });
  }
});

// ---------------------------------------------------------------------------
// 1. Promo EV Calculator Math & UI
// ---------------------------------------------------------------------------

describe("Promo EV pure formulas", () => {
  it("computes Bonus Bet (SNR) conversion efficiency, fair hold, and expected cash value", () => {
    // +300 (decimal 4.0) vs -360 (decimal 1.277778)
    const dec = 4.0;
    const opp = 1 + 100 / 360;
    const res = calculateBonusBetSnr({
      stake: 100,
      decimalOdds: dec,
      opposingDecimalOdds: opp,
    });
    expect(res).not.toBeNull();
    // 1/4 = 0.25, 1/1.277778 = 0.7826087, overround = 1.0326087
    // q_fair = 0.25 / 1.0326087 = 0.242105...
    // EV = (4 - 1) * 0.242105 * 100 = 72.6316
    expect(res!.expectedCashValue).toBeCloseTo(72.6316, 2);
    expect(res!.conversionEfficiencyPct).toBeCloseTo(72.6316, 2);
    expect(res!.fairHoldPct).toBeCloseTo(3.2609, 2);
    expect(res!.formula).toContain("EV_cash =");
  });

  it("computes Bonus Bet (SNR) with explicit manual fair probability and rejects sub-vig", () => {
    const manual = calculateBonusBetSnr({
      stake: 50,
      decimalOdds: 5.0,
      fairProb: 0.2,
    });
    expect(manual).not.toBeNull();
    // (5 - 1) * 0.2 * 50 = 40
    expect(manual!.expectedCashValue).toBeCloseTo(40, 4);
    expect(manual!.conversionEfficiencyPct).toBeCloseTo(80, 4);

    // Sub-vig crossed market (+110 / +110 -> overround < 1) must return null
    const subVig = calculateBonusBetSnr({
      stake: 100,
      decimalOdds: 2.1,
      opposingDecimalOdds: 2.1,
    });
    expect(subVig).toBeNull();
    expect(calculateBonusBetSnr({ stake: -10, decimalOdds: 2.0, fairProb: 0.5 })).toBeNull();
  });

  it("computes Profit Boost with optional max stake and max winnings caps", () => {
    const uncapped = calculateProfitBoost({
      stake: 100,
      decimalOdds: 2.0,
      fairProb: 0.5,
      boostPct: 50,
    });
    expect(uncapped).not.toBeNull();
    expect(uncapped!.baseWinProfit).toBeCloseTo(100, 4);
    expect(uncapped!.boostExtraProfit).toBeCloseTo(50, 4);
    expect(uncapped!.effectiveDecimalOdds).toBeCloseTo(2.5, 4);
    expect(uncapped!.expectedValue).toBeCloseTo(25, 4);
    expect(uncapped!.boostValueAdded).toBeCloseTo(25, 4);

    const capped = calculateProfitBoost({
      stake: 100,
      decimalOdds: 3.0,
      fairProb: 0.4,
      boostPct: 100,
      maxStake: 50,
      maxWinningsCap: 40,
    });
    expect(capped).not.toBeNull();
    expect(capped!.stakeCapped).toBe(true);
    expect(capped!.winningsCapped).toBe(true);
    expect(capped!.effectiveStake).toBe(50);
    // baseProfit = 50 * 2 = 100, uncapped extra = 100, capped extra = 40 -> total = 140
    expect(capped!.totalWinProfit).toBeCloseTo(140, 4);
    // EV = 0.4 * 140 - 0.6 * 50 = 56 - 30 = 26
    expect(capped!.expectedValue).toBeCloseTo(26, 4);
  });

  it("computes Second-Chance / No-Sweat Bet EV valued at SNR conversion rate", () => {
    const res = calculateSecondChanceBet({
      stake: 100,
      decimalOdds: 3.0,
      fairProb: 1 / 3,
      snrConversionPct: 70,
    });
    expect(res).not.toBeNull();
    expect(res!.refundFaceValue).toBe(100);
    expect(res!.refundCashValue).toBeCloseTo(70, 4);
    // EV = (1/3)*200 + (2/3)*(70 - 100) = 66.6667 - 20 = 46.6667
    expect(res!.expectedValue).toBeCloseTo(46.6667, 2);
    expect(res!.promoLift).toBeCloseTo(46.6667, 2);

    const capped = calculateSecondChanceBet({
      stake: 200,
      decimalOdds: 2.0,
      fairProb: 0.5,
      snrConversionPct: 65,
      maxRefund: 100,
    });
    expect(capped!.refundCapped).toBe(true);
    expect(capped!.refundFaceValue).toBe(100);
    expect(capped!.refundCashValue).toBeCloseTo(65, 4);
    // EV = 0.5*200 + 0.5*(65 - 200) = 100 - 67.5 = 32.5
    expect(capped!.expectedValue).toBeCloseTo(32.5, 4);
  });

  it("computes Deposit Match with Rollover Requirement for both rollover bases", () => {
    const depPlusBonus = calculateDepositMatchRollover({
      depositAmount: 100,
      matchPct: 100,
      rolloverMultiple: 5,
      avgHoldDragPct: 4.5,
      rolloverBasis: "deposit-plus-bonus",
    });
    expect(depPlusBonus).not.toBeNull();
    expect(depPlusBonus!.bonusAmount).toBe(100);
    expect(depPlusBonus!.requiredHandle).toBe(1000);
    expect(depPlusBonus!.expectedHoldDrag).toBeCloseTo(45, 4);
    expect(depPlusBonus!.expectedNetValue).toBeCloseTo(55, 4);
    expect(depPlusBonus!.breakevenHoldPct).toBeCloseTo(10, 4);

    const bonusOnly = calculateDepositMatchRollover({
      depositAmount: 200,
      matchPct: 50,
      maxBonusCap: 80,
      rolloverMultiple: 10,
      avgHoldDragPct: 5,
      rolloverBasis: "bonus-only",
    });
    expect(bonusOnly).not.toBeNull();
    expect(bonusOnly!.bonusCapped).toBe(true);
    expect(bonusOnly!.bonusAmount).toBe(80);
    expect(bonusOnly!.requiredHandle).toBe(800);
    expect(bonusOnly!.expectedHoldDrag).toBeCloseTo(40, 4);
    expect(bonusOnly!.expectedNetValue).toBeCloseTo(40, 4);
    expect(PROMO_EV_FORMULAS.depositMatch).toContain("EV_net");
  });

  it("renders /tools/promo-ev and /tools hub link cleanly without banned phrases or em/en dashes", async () => {
    const hubRender = render(await ToolsHubPage());
    const hubHrefs = Array.from(hubRender.container.querySelectorAll("a")).map((a) =>
      a.getAttribute("href"),
    );
    expect(hubHrefs).toContain("/tools/promo-ev");
    hubRender.unmount();

    const promoRender = render(await PromoEvCalculatorPage());
    const text = (promoRender.container.textContent ?? "").toLowerCase();
    for (const banned of TRUST_GATE_BANNED_PHRASES) {
      expect(text, `promo-ev page must not contain "${banned}"`).not.toContain(banned);
    }
    expect(promoRender.container.textContent).not.toMatch(/[\u2013\u2014]/);
    expect(screen.getAllByTestId("formula-plaque").length).toBeGreaterThanOrEqual(4);
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("+$72.63");

    fireEvent.click(screen.getByRole("tab", { name: "Deposit Match" }));
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("+$55.00");
    expect(screen.getByTestId("reverse-offer-economics-verdict")).toHaveTextContent(
      "+$55.00",
    );

    // Click "Load into structured calculator" on all 4 presets -> exact dollar EV & verdict parity across both panels!
    fireEvent.click(screen.getByTestId("load-summary-into-calculator"));
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("+$1000.00");
    expect(screen.getByTestId("reverse-offer-economics-verdict")).toHaveTextContent("take");

    fireEvent.click(screen.getByRole("button", { name: "$1,500 at 14x rollover" }));
    fireEvent.click(screen.getByTestId("load-summary-into-calculator"));
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("+$0.00");
    expect(screen.getByTestId("reverse-offer-economics-verdict")).toHaveTextContent("avoid");

    fireEvent.click(screen.getByRole("button", { name: "$2,000 casino at 35x rollover" }));
    fireEvent.click(screen.getByTestId("load-summary-into-calculator"));
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("-$1750.00");
    expect(screen.getByTestId("reverse-offer-economics-verdict")).toHaveTextContent("avoid");

    fireEvent.click(screen.getByRole("button", { name: "$100 bonus bet" }));
    fireEvent.click(screen.getByTestId("load-summary-into-calculator"));
    expect(await screen.findByTestId("promo-ev-result")).toHaveTextContent("+$65.00");
    expect(screen.getByTestId("reverse-offer-economics-verdict")).toHaveTextContent(
      "take-if-cash",
    );
  });
});

// ---------------------------------------------------------------------------
// 2. Referral Ladder, Email Normalization & Token Security
// ---------------------------------------------------------------------------

describe("Referral ladder & anti-fraud domain", () => {
  it("normalizes Gmail dots and +tags and blocks disposable domains", () => {
    const norm = normalizeEmailForFraudCheck("  A.lice.Smith+promo26@googlemail.com ");
    expect(norm).toEqual({
      ok: true,
      rawEmail: "a.lice.smith+promo26@googlemail.com",
      canonicalEmail: "alicesmith@gmail.com",
      domain: "gmail.com",
    });

    expect(
      isSelfReferral("alice.smith@gmail.com", "a.l.i.c.e.smith+friend@gmail.com"),
    ).toBe(true);
    expect(isSelfReferral("alice@example.com", "bob@example.com")).toBe(false);

    expect(normalizeEmailForFraudCheck("burner@mailinator.com")).toEqual({
      ok: false,
      reason: "disposable_domain",
    });
    expect(normalizeEmailForFraudCheck("bad-email")).toEqual({
      ok: false,
      reason: "invalid_format",
    });
  });

  it("resolves all 5 referral ladder milestones accurately", () => {
    expect(REFERRAL_LADDER_TIERS.map((t) => t.minVerifiedFriends)).toEqual([0, 1, 3, 5, 10]);
    expect(resolveReferralTier(0).tierKey).toBe("base-member");
    expect(resolveReferralTier(1).rewardLabel).toContain("$10 Slate Credit");
    expect(resolveReferralTier(3).rewardLabel).toContain("Next Single-Slate Pack Credit");
    expect(resolveReferralTier(5).rewardLabel).toContain("Credit-Back Replacement Slate Pass");
    expect(resolveReferralTier(10).rewardLabel).toContain("1-Month Door 1 All-Access Upgrade Credit");
    expect(nextReferralTier(4)?.minVerifiedFriends).toBe(5);
    expect(nextReferralTier(10)).toBeNull();
    expect(FTC_REFERRAL_DISCLOSURE).toContain("FTC 16 CFR Part 255");
  });

  it("mints and constant-time verifies double-opt-in tokens and fails closed in production", () => {
    const env = { GSE_REWARDS_SECRET: "test-secret-key-123" };
    const now = 1_700_000_000_000;
    const token = mintVerificationToken({
      referrerCode: "GSE-TEST1234",
      refereeEmail: "Friend.One+tag@gmail.com",
      nowMs: now,
      ttlMs: 60_000,
      env,
    });

    const ok = verifyVerificationToken(token, { nowMs: now + 10_000, env });
    expect(ok).toEqual({
      valid: true,
      referrerCode: "GSE-TEST1234",
      canonicalEmail: "friendone@gmail.com",
      exp: now + 60_000,
    });

    // Tampered payload or signature must fail (flip first char, not trailing padding bits)
    const [payloadB64, sigB64] = token.split(".");
    const tamperedSig = `${sigB64!.startsWith("A") ? "B" : "A"}${sigB64!.slice(1)}`;
    expect(verifyVerificationToken(`${payloadB64}.${tamperedSig}`, { nowMs: now, env }).valid).toBe(
      false,
    );

    // Expired token must fail
    expect(verifyVerificationToken(token, { nowMs: now + 60_001, env })).toEqual({
      valid: false,
      reason: "expired",
    });

    // Production without GSE_REWARDS_SECRET or CRON_SECRET must fail closed
    expect(() =>
      mintVerificationToken({
        referrerCode: "GSE-PROD1234",
        refereeEmail: "friend@example.com",
        env: { VERCEL_ENV: "production" },
      }),
    ).toThrow(RewardsSecretUnconfiguredError);

    expect(redactEmail("garrett@example.com")).toBe("g***@example.com");
    expect(deriveReferralCode("garrett@example.com", env)).toMatch(/^GSE-[A-F0-9]{10}$/);
  });
});

// ---------------------------------------------------------------------------
// 3. Credit-Back Store Idempotency & Rewards Store
// ---------------------------------------------------------------------------

describe("Credit-Back store idempotency with settlePack", () => {
  it("mints once per (purchaseId, slateKey) across InMemory and File stores", async () => {
    const memStore = createInMemoryRewardsStore();
    const first = await settlePack(
      {
        purchaseId: "pur_rewards_1",
        slateKey: "sunday-full-slate",
        packPriceCents: 3900,
        tier: "credit-back",
        plays: [
          { pickId: "pk1", result: "WIN", americanPrice: -110 },
          { pickId: "pk2", result: "LOSS", americanPrice: -110 },
        ],
      },
      memStore,
    );
    expect(first.minted).toBe(true);
    expect(first.record?.grantedCents).toBe(3900);

    const dup = await settlePack(
      {
        purchaseId: "pur_rewards_1",
        slateKey: "sunday-full-slate",
        packPriceCents: 3900,
        tier: "credit-back",
        choice: "upgrade-credit",
        plays: [{ pickId: "pk2", result: "LOSS", americanPrice: -110 }],
      },
      memStore,
    );
    expect(dup.minted).toBe(false);
    expect(dup.duplicate).toBe(true);
    expect(dup.reason).toBe("already-minted");
    expect(dup.record?.grantedCents).toBe(3900);

    const filePath = makeTempStorePath("file-mint");
    const fileStore = createFileRewardsStore(filePath);
    const upgradeRes = await settlePack(
      {
        purchaseId: "pur_rewards_2",
        slateKey: "sunday-full-slate",
        packPriceCents: 2900,
        tier: "credit-back",
        choice: "upgrade-credit",
        plays: [{ pickId: "pk1", result: "PUSH", americanPrice: -110 }],
      },
      fileStore,
    );
    expect(upgradeRes.minted).toBe(true);
    expect(upgradeRes.netUnits).toBe(0);
    expect(upgradeRes.record?.grantedCents).toBe(UPGRADE_CREDIT_CENTS);
  });
});

// ---------------------------------------------------------------------------
// 4. API Route Security & End-to-End Flow
// ---------------------------------------------------------------------------

describe("HTTP routes: /api/rewards/referral & /api/rewards/credit-back", () => {
  it("supports register -> anti-enumeration invite -> double-opt-in verify -> redacted GET ladder", async () => {
    process.env["GSE_REWARDS_STORE_PATH"] = makeTempStorePath("api-referral");
    process.env["GSE_REWARDS_SECRET"] = "route-test-rewards-secret";

    // Register referrer
    const regRes = await referralPost(
      new Request("http://localhost/api/rewards/referral", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action: "register", email: "Referrer.One+gse@gmail.com" }),
      }),
    );
    expect(regRes.status).toBe(200);
    const regJson = (await regRes.json()) as { ok: boolean; code: string; disclosure: string };
    expect(regJson.ok).toBe(true);
    expect(regJson.code).toMatch(/^GSE-/);
    expect(regJson.disclosure).toBe(FTC_REFERRAL_DISCLOSURE);

    // Unknown referral code AND self-referral must return byte-identical uniform 200 (no oracle)
    const dispatchedTokens: ReferralVerificationDispatchPayload[] = [];
    setReferralVerificationDispatcher((payload) => {
      dispatchedTokens.push(payload);
    });
    try {
      const unknownRes = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "invite",
            referrerCode: "GSE-DOESNOTEX",
            refereeEmail: "someone@example.com",
          }),
        }),
      );
      expect(unknownRes.status).toBe(200);
      const unknownText = await unknownRes.text();

      const selfRes = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "invite",
            referrerCode: regJson.code,
            refereeEmail: "referrerone+alias@gmail.com",
          }),
        }),
      );
      expect(selfRes.status).toBe(200);
      const selfText = await selfRes.text();
      expect(selfText).toBe(unknownText);
      expect(dispatchedTokens).toHaveLength(0);

      // Disposable email blocked (400) before referrer lookup
      const dispRes = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "invite",
            referrerCode: regJson.code,
            refereeEmail: "throwaway@mailinator.com",
          }),
        }),
      );
      expect(dispRes.status).toBe(400);

      // Invite new friend vs duplicate invite must return byte-identical uniform response
      const inv1 = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "invite",
            referrerCode: regJson.code,
            refereeEmail: "friend.alpha@example.com",
          }),
        }),
      );
      const inv2 = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action: "invite",
            referrerCode: regJson.code,
            refereeEmail: "friend.alpha@example.com",
          }),
        }),
      );
      expect(inv1.status).toBe(200);
      expect(inv2.status).toBe(200);
      const invText1 = await inv1.text();
      const invText2 = await inv2.text();
      expect(invText1).toBe(unknownText);
      expect(invText1).toBe(invText2);
      expect(invText1).not.toContain("friend.alpha@example.com");
      expect(dispatchedTokens).toHaveLength(1);
      expect(dispatchedTokens[0]!.referrerCode).toBe(regJson.code);

      // Verify using the exact token dispatched by action="invite"
      const verifyToken = dispatchedTokens[0]!.token;
      const verRes = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action: "verify", token: verifyToken }),
        }),
      );
      expect(verRes.status).toBe(200);
      const verJson = (await verRes.json()) as {
        ok: boolean;
        verifiedCount: number;
        tierKey: string;
      };
      expect(verJson.verifiedCount).toBe(1);
      expect(verJson.tierKey).toBe("slate-credit-10");
    } finally {
      setReferralVerificationDispatcher(null);
    }

    // GET ladder returns redacted email hints, never raw emails
    const getRes = await referralGet(
      new Request(`http://localhost/api/rewards/referral?code=${regJson.code}`),
    );
    expect(getRes.status).toBe(200);
    const getText = await getRes.text();
    expect(getText).not.toContain("friend.alpha@example.com");
    expect(getText).not.toContain("referrerone@gmail.com");
    expect(getText).toContain("f***@example.com");

    // When GSE_REWARDS_API_KEY is configured, /api/rewards/referral enforces Bearer / x-api-key fail-closed
    const prevRewardsKey = process.env["GSE_REWARDS_API_KEY"];
    process.env["GSE_REWARDS_API_KEY"] = "test-rewards-key-99";
    try {
      const noAuthGet = await referralGet(
        new Request(`http://localhost/api/rewards/referral?code=${regJson.code}`),
      );
      expect(noAuthGet.status).toBe(401);

      const badAuthPost = await referralPost(
        new Request("http://localhost/api/rewards/referral", {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-api-key": "wrong-key" },
          body: JSON.stringify({ action: "register", email: "authcheck@example.com" }),
        }),
      );
      expect(badAuthPost.status).toBe(401);

      const goodAuthGet = await referralGet(
        new Request(`http://localhost/api/rewards/referral?code=${regJson.code}`, {
          headers: { Authorization: "Bearer test-rewards-key-99" },
        }),
      );
      expect(goodAuthGet.status).toBe(200);
    } finally {
      if (prevRewardsKey === undefined) delete process.env["GSE_REWARDS_API_KEY"];
      else process.env["GSE_REWARDS_API_KEY"] = prevRewardsKey;
    }
  });

  it("enforces fail-closed auth (503 unconfigured, 401 bad/missing bearer, IAP first) and idempotent credit-back mints", async () => {
    process.env["GSE_REWARDS_STORE_PATH"] = makeTempStorePath("api-credit-back");
    delete process.env["CRON_SECRET"];
    delete process.env["GSE_REWARDS_ADMIN_SECRET"];
    delete process.env["GSE_IAP_ENFORCE"];

    const validPayload = {
      purchaseId: "pur_http_1",
      slateKey: "sunday-full-slate",
      packPriceCents: 3900,
      tier: "credit-back",
      plays: [
        { pickId: "p1", result: "LOSS", americanPrice: -110 },
      ],
    };

    // 503 when server secret is not configured
    const unconfiguredRes = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer anything",
        },
        body: JSON.stringify(validPayload),
      }),
    );
    expect(unconfiguredRes.status).toBe(503);

    const unconfiguredGet = await creditBackGet(
      new Request(
        "http://localhost/api/rewards/credit-back?purchaseId=pur_http_1&slateKey=sunday-full-slate",
      ),
    );
    expect(unconfiguredGet.status).toBe(503);

    // Configure secret -> 401 on missing/bad bearer
    process.env["GSE_REWARDS_ADMIN_SECRET"] = "super-secret-rewards-admin";

    const missingAuth = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(validPayload),
      }),
    );
    expect(missingAuth.status).toBe(401);

    const wrongAuth = await creditBackGet(
      new Request(
        "http://localhost/api/rewards/credit-back?purchaseId=pur_http_1&slateKey=sunday-full-slate",
        { headers: { Authorization: "Bearer wrong-token" } },
      ),
    );
    expect(wrongAuth.status).toBe(401);

    // IAP guard runs FIRST when enabled
    process.env["GSE_IAP_ENFORCE"] = "true";
    process.env["GSE_IAP_AUDIENCE"] = "/projects/123/global/backendServices/456";
    const iapFail = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer super-secret-rewards-admin",
        },
        body: JSON.stringify(validPayload),
      }),
    );
    expect(iapFail.status).toBe(401);
    delete process.env["GSE_IAP_ENFORCE"];

    // Bad payload -> 400
    const badPayload = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer super-secret-rewards-admin",
        },
        body: JSON.stringify({ purchaseId: "", slateKey: "" }),
      }),
    );
    expect(badPayload.status).toBe(400);

    // Valid Bearer mint -> 200 minted=true
    const mint1 = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer super-secret-rewards-admin",
        },
        body: JSON.stringify(validPayload),
      }),
    );
    expect(mint1.status).toBe(200);
    const mint1Json = (await mint1.json()) as {
      ok: boolean;
      minted: boolean;
      duplicate: boolean;
      record: { grantedCents: number } | null;
    };
    expect(mint1Json.ok).toBe(true);
    expect(mint1Json.minted).toBe(true);
    expect(mint1Json.duplicate).toBe(false);
    expect(mint1Json.record?.grantedCents).toBe(3900);

    // Second call -> idempotent duplicate
    const mint2 = await creditBackPost(
      new Request("http://localhost/api/rewards/credit-back", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: "Bearer super-secret-rewards-admin",
        },
        body: JSON.stringify(validPayload),
      }),
    );
    expect(mint2.status).toBe(200);
    const mint2Json = (await mint2.json()) as {
      ok: boolean;
      minted: boolean;
      duplicate: boolean;
      reason: string;
    };
    expect(mint2Json.minted).toBe(false);
    expect(mint2Json.duplicate).toBe(true);
    expect(mint2Json.reason).toBe("already-minted");

    // Authorized GET returns the persisted record
    const getMint = await creditBackGet(
      new Request(
        "http://localhost/api/rewards/credit-back?purchaseId=pur_http_1&slateKey=sunday-full-slate",
        { headers: { Authorization: "Bearer super-secret-rewards-admin" } },
      ),
    );
    expect(getMint.status).toBe(200);
    const getMintJson = (await getMint.json()) as {
      ok: boolean;
      record: { purchaseId: string; grantedCents: number } | null;
    };
    expect(getMintJson.record?.purchaseId).toBe("pur_http_1");
    expect(getMintJson.record?.grantedCents).toBe(3900);
  });
});

// ---------------------------------------------------------------------------
// 5. Public /rewards Page Copy & Compliance Check
// ---------------------------------------------------------------------------

describe("Public /rewards page", () => {
  it("renders ladder tiers, credit-back policy, FTC disclosure, and no banned copy or em/en dashes", () => {
    const { container } = render(RewardsPage({}));
    const text = container.textContent ?? "";
    const lower = text.toLowerCase();

    expect(text).toContain("FTC 16 CFR Part 255");
    expect(text).toContain("$10 Slate Credit");
    expect(text).toContain("Credit-Back Replacement Slate Pass");
    expect(text).toContain("$35 Season Pass Credit");
    expect(text).not.toMatch(/[\u2013\u2014]/);

    for (const banned of TRUST_GATE_BANNED_PHRASES) {
      expect(lower, `/rewards page must not contain "${banned}"`).not.toContain(banned);
    }
  });
});
