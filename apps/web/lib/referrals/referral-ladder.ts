/**
 * Double-Opt-In Referral Ladder & Credit-Back Replacement Slate Pass Engine.
 *
 * Pure domain logic + injectable in-memory adapter wired directly to
 * `@/lib/billing/store-credit-ledger` (`settlePack`, `UPGRADE_CREDIT_CENTS`).
 *
 * Compliance guarantees:
 * 1. FTC 16 CFR Part 255 (Section 255.5 Material Connections): `buildFtcCompliantShareCopy`
 *    places an explicit material-connection disclosure BEFORE the referral link.
 * 2. Zero win-rate or outcome claims: the 5-referral milestone awards a contractual
 *    Credit-Back Replacement Slate Pass (`<= 0.00u` net -> 100% replacement slate
 *    credit or $35 Season Membership upgrade credit via `store-credit-ledger.ts`).
 * 3. Strict anti-fraud gate: double-opt-in email verification required, Gmail/Googlemail
 *    dot and `+alias` canonicalization, disposable-domain + subdomain blocklist,
 *    trailing DNS dot stripping, self-referral block, and monotonic per-IP 24-hour velocity cap.
 */

import {
  settlePack,
  UPGRADE_CREDIT_CENTS,
  type CreditChoice,
  type PackPlayOutcome,
  type SettlePackResult,
  type StoreCreditStore,
} from "@/lib/billing/store-credit-ledger";

export const DISPOSABLE_EMAIL_DOMAINS: ReadonlySet<string> = new Set([
  "mailinator.com",
  "tempmail.com",
  "temp-mail.org",
  "10minutemail.com",
  "guerrillamail.com",
  "yopmail.com",
  "trashmail.com",
  "sharklasers.com",
  "dispostable.com",
  "maildrop.cc",
]);

export interface ReferralMilestone {
  readonly requiredVerifiedReferrals: 0 | 1 | 3 | 5 | 10;
  readonly code:
    | "TIER_0_TOOLS_AND_BRIEF"
    | "TIER_1_SEVEN_DAY_SCREENS"
    | "TIER_3_SINGLE_SLATE_PASS"
    | "TIER_5_CREDIT_BACK_SLATE_PASS"
    | "TIER_10_PRO_30_DAY";
  readonly title: string;
  readonly rewardSummary: string;
}

export const REFERRAL_MILESTONE_LADDER: readonly ReferralMilestone[] = [
  {
    requiredVerifiedReferrals: 0,
    code: "TIER_0_TOOLS_AND_BRIEF",
    title: "Instant Signup (0 Referrals)",
    rewardSummary:
      "Open access to the Promo EV Calculator and the 3x/week Morning Market Brief (holds, injury triggers, and line-shopping dispersion).",
  },
  {
    requiredVerifiedReferrals: 1,
    code: "TIER_1_SEVEN_DAY_SCREENS",
    title: "1 Verified Friend",
    rewardSummary:
      "7-day access to the SGP Hidden-Vig Screen and Live Fair-vs-Hold Comparison Desk.",
  },
  {
    requiredVerifiedReferrals: 3,
    code: "TIER_3_SINGLE_SLATE_PASS",
    title: "3 Verified Friends",
    rewardSummary: "1x Standard Single-Slate Pass on the next scheduled NFL or college slate.",
  },
  {
    requiredVerifiedReferrals: 5,
    code: "TIER_5_CREDIT_BACK_SLATE_PASS",
    title: "5 Verified Friends",
    rewardSummary:
      "1x Credit-Back Replacement Slate Pass: if the official slate settles at or below 0.00u net at published prices, receive 100% replacement slate store credit or $35 toward Season Membership.",
  },
  {
    requiredVerifiedReferrals: 10,
    code: "TIER_10_PRO_30_DAY",
    title: "10 Verified Friends",
    rewardSummary: "30-Day GSE Pro Membership access.",
  },
] as const;

export interface CanonicalEmailResult {
  readonly ok: boolean;
  readonly canonicalEmail: string | null;
  readonly reason?: "invalid_email" | "disposable_domain_blocked";
}

const GMAIL_DOMAINS = new Set(["gmail.com", "googlemail.com"]);
const BASIC_EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function isDisposableEmailDomain(domain: string): boolean {
  if (DISPOSABLE_EMAIL_DOMAINS.has(domain)) return true;
  for (const blocked of DISPOSABLE_EMAIL_DOMAINS) {
    if (domain.endsWith(`.${blocked}`)) {
      return true;
    }
  }
  return false;
}

/**
 * Canonicalize an email address so `alice+1@gmail.com` and `a.l.i.c.e@googlemail.com.`
 * map to `alice@gmail.com`, reject leading `+` local parts, and block disposable domains
 * and their subdomains.
 */
export function normalizeReferralEmail(rawEmail: string): CanonicalEmailResult {
  const trimmed = (rawEmail ?? "").trim().toLowerCase().replace(/\.+$/, "");
  if (!BASIC_EMAIL_RE.test(trimmed)) {
    return { ok: false, canonicalEmail: null, reason: "invalid_email" };
  }
  const atIdx = trimmed.lastIndexOf("@");
  let local = trimmed.slice(0, atIdx);
  let domain = trimmed.slice(atIdx + 1).replace(/\.+$/, "");
  if (!local || !domain || !domain.includes(".")) {
    return { ok: false, canonicalEmail: null, reason: "invalid_email" };
  }
  if (isDisposableEmailDomain(domain)) {
    return {
      ok: false,
      canonicalEmail: null,
      reason: "disposable_domain_blocked",
    };
  }
  const plusIdx = local.indexOf("+");
  if (plusIdx >= 0) {
    local = local.slice(0, plusIdx);
  }
  if (GMAIL_DOMAINS.has(domain)) {
    local = local.replace(/\./g, "");
    domain = "gmail.com";
  }
  if (!local) {
    return { ok: false, canonicalEmail: null, reason: "invalid_email" };
  }
  return { ok: true, canonicalEmail: `${local}@${domain}` };
}

export interface ReferralConversionAttempt {
  readonly referrerEmail: string;
  readonly refereeEmail: string;
  readonly emailVerified: boolean;
  readonly ipHash: string;
  readonly occurredAtMs: number;
}

export interface ReferralEvaluationResult {
  readonly counted: boolean;
  readonly reason:
    | "counted"
    | "email_unverified_pending_double_opt_in"
    | "invalid_referrer_email"
    | "invalid_or_disposable_referee_email"
    | "invalid_attempt_metadata"
    | "self_referral_blocked"
    | "duplicate_referee_blocked"
    | "ip_velocity_cap_exceeded";
  readonly verifiedCount: number;
  readonly unlockedMilestones: readonly ReferralMilestone[];
}

const DAY_MS = 86_400_000;
const PENDING_TTL_MS = 7 * DAY_MS;
const MAX_PENDING_INVITES = 10_000;

export class InMemoryReferralRegistry {
  private readonly refereeSeen = new Set<string>();
  private readonly byReferrer = new Map<string, Set<string>>();
  private readonly ipTimestamps = new Map<string, number[]>();
  private readonly pendingInvites = new Map<
    string,
    { referrerEmail: string; refereeEmail: string; ipHash: string; invitedAtMs: number }
  >();
  private readonly maxPerIp24h: number;
  private readonly maxPendingInvites: number;
  private readonly maxPendingPerIp: number;

  constructor(
    opts: { maxPerIp24h?: number; maxPendingInvites?: number; maxPendingPerIp?: number } = {},
  ) {
    this.maxPerIp24h = Math.max(1, Math.floor(opts.maxPerIp24h ?? 3));
    this.maxPendingInvites = Math.max(16, Math.floor(opts.maxPendingInvites ?? MAX_PENDING_INVITES));
    this.maxPendingPerIp = Math.max(
      1,
      Math.floor(opts.maxPendingPerIp ?? Math.max(4, this.maxPerIp24h * 2)),
    );
  }

  private static pairKey(canonicalReferrer: string, canonicalReferee: string): string {
    return `${canonicalReferrer}::${canonicalReferee}`;
  }

  private pruneExpiredPendingInvites(nowMs: number): void {
    const cutoff = nowMs - PENDING_TTL_MS;
    for (const [key, entry] of this.pendingInvites.entries()) {
      if (entry.invitedAtMs < cutoff) {
        this.pendingInvites.delete(key);
      }
    }
  }

  private evictLruPendingIfNeeded(): void {
    while (this.pendingInvites.size >= this.maxPendingInvites) {
      const lruKey = this.pendingInvites.keys().next().value;
      if (lruKey === undefined) break;
      this.pendingInvites.delete(lruKey);
    }
  }

  private countActivePendingForIp(ipHash: string): number {
    let count = 0;
    for (const entry of this.pendingInvites.values()) {
      if (entry.ipHash === ipHash) count += 1;
    }
    return count;
  }

  pendingIpHashFor(
    referrerOrRefereeEmail: string,
    maybeRefereeEmail?: string,
    nowMs: number = Date.now(),
  ): string | null {
    if (maybeRefereeEmail !== undefined) {
      const refNorm = normalizeReferralEmail(referrerOrRefereeEmail);
      const eeNorm = normalizeReferralEmail(maybeRefereeEmail);
      if (!refNorm.ok || !refNorm.canonicalEmail || !eeNorm.ok || !eeNorm.canonicalEmail) {
        return null;
      }
      const key = InMemoryReferralRegistry.pairKey(refNorm.canonicalEmail, eeNorm.canonicalEmail);
      const entry = this.pendingInvites.get(key);
      if (!entry) return null;
      if (nowMs - entry.invitedAtMs > PENDING_TTL_MS) {
        this.pendingInvites.delete(key);
        return null;
      }
      // Refresh LRU recency on lookup hit
      this.pendingInvites.delete(key);
      this.pendingInvites.set(key, entry);
      return entry.ipHash;
    }

    const eeNorm = normalizeReferralEmail(referrerOrRefereeEmail);
    if (!eeNorm.ok || !eeNorm.canonicalEmail) return null;
    for (const [key, entry] of this.pendingInvites.entries()) {
      if (entry.refereeEmail === eeNorm.canonicalEmail) {
        if (nowMs - entry.invitedAtMs > PENDING_TTL_MS) {
          this.pendingInvites.delete(key);
          continue;
        }
        // Refresh LRU recency on lookup hit
        this.pendingInvites.delete(key);
        this.pendingInvites.set(key, entry);
        return entry.ipHash;
      }
    }
    return null;
  }

  recordAttempt(attempt: ReferralConversionAttempt): ReferralEvaluationResult {
    const referrerNorm = normalizeReferralEmail(attempt.referrerEmail);
    if (!referrerNorm.ok || !referrerNorm.canonicalEmail) {
      return this.snapshot(null, false, "invalid_referrer_email");
    }
    const cleanIpHash = (attempt.ipHash ?? "").trim();
    if (!cleanIpHash || !Number.isFinite(attempt.occurredAtMs) || attempt.occurredAtMs <= 0) {
      return this.snapshot(referrerNorm.canonicalEmail, false, "invalid_attempt_metadata");
    }
    const refereeNorm = normalizeReferralEmail(attempt.refereeEmail);
    if (!refereeNorm.ok || !refereeNorm.canonicalEmail) {
      return this.snapshot(
        referrerNorm.canonicalEmail,
        false,
        "invalid_or_disposable_referee_email",
      );
    }
    if (referrerNorm.canonicalEmail === refereeNorm.canonicalEmail) {
      return this.snapshot(referrerNorm.canonicalEmail, false, "self_referral_blocked");
    }
    if (this.refereeSeen.has(refereeNorm.canonicalEmail)) {
      return this.snapshot(referrerNorm.canonicalEmail, false, "duplicate_referee_blocked");
    }

    const pairKey = InMemoryReferralRegistry.pairKey(
      referrerNorm.canonicalEmail,
      refereeNorm.canonicalEmail,
    );
    if (!attempt.emailVerified) {
      this.pruneExpiredPendingInvites(attempt.occurredAtMs);
      const existing = this.pendingInvites.get(pairKey);
      if (existing) {
        this.pendingInvites.delete(pairKey);
        this.pendingInvites.set(pairKey, {
          ...existing,
          invitedAtMs: Math.max(existing.invitedAtMs, attempt.occurredAtMs),
        });
      } else {
        if (this.countActivePendingForIp(cleanIpHash) >= this.maxPendingPerIp) {
          return this.snapshot(referrerNorm.canonicalEmail, false, "ip_velocity_cap_exceeded");
        }
        this.evictLruPendingIfNeeded();
        this.pendingInvites.set(pairKey, {
          referrerEmail: referrerNorm.canonicalEmail,
          refereeEmail: refereeNorm.canonicalEmail,
          ipHash: cleanIpHash,
          invitedAtMs: attempt.occurredAtMs,
        });
      }
      return this.snapshot(
        referrerNorm.canonicalEmail,
        false,
        "email_unverified_pending_double_opt_in",
      );
    }

    const priorIp = this.ipTimestamps.get(cleanIpHash) ?? [];
    const frontierMs = priorIp.reduce((mx, ts) => (ts > mx ? ts : mx), attempt.occurredAtMs);
    const windowFloorMs = frontierMs - DAY_MS;
    const retainedIp = priorIp.filter((ts) => ts >= windowFloorMs);
    const within24hOfAttempt = retainedIp.filter(
      (ts) => Math.abs(attempt.occurredAtMs - ts) <= DAY_MS,
    );
    if (within24hOfAttempt.length >= this.maxPerIp24h) {
      this.ipTimestamps.set(cleanIpHash, retainedIp);
      return this.snapshot(referrerNorm.canonicalEmail, false, "ip_velocity_cap_exceeded");
    }

    retainedIp.push(attempt.occurredAtMs);
    this.ipTimestamps.set(cleanIpHash, retainedIp);
    this.refereeSeen.add(refereeNorm.canonicalEmail);
    for (const [k, entry] of this.pendingInvites.entries()) {
      if (entry.refereeEmail === refereeNorm.canonicalEmail) {
        this.pendingInvites.delete(k);
      }
    }
    const set = this.byReferrer.get(referrerNorm.canonicalEmail) ?? new Set<string>();
    set.add(refereeNorm.canonicalEmail);
    this.byReferrer.set(referrerNorm.canonicalEmail, set);

    return this.snapshot(referrerNorm.canonicalEmail, true, "counted");
  }

  verifiedCountFor(referrerEmail: string): number {
    const norm = normalizeReferralEmail(referrerEmail);
    if (!norm.ok || !norm.canonicalEmail) return 0;
    return this.byReferrer.get(norm.canonicalEmail)?.size ?? 0;
  }

  snapshotFor(referrerEmail: string): ReferralEvaluationResult {
    const norm = normalizeReferralEmail(referrerEmail);
    if (!norm.ok || !norm.canonicalEmail) {
      return this.snapshot(null, false, "invalid_referrer_email");
    }
    return this.snapshot(norm.canonicalEmail, false, "counted");
  }

  private snapshot(
    canonicalReferrer: string | null,
    counted: boolean,
    reason: ReferralEvaluationResult["reason"],
  ): ReferralEvaluationResult {
    const verifiedCount = canonicalReferrer
      ? (this.byReferrer.get(canonicalReferrer)?.size ?? 0)
      : 0;
    const unlockedMilestones = REFERRAL_MILESTONE_LADDER.filter(
      (m) => verifiedCount >= m.requiredVerifiedReferrals,
    );
    return { counted, reason, verifiedCount, unlockedMilestones };
  }
}

export const defaultReferralRegistry = new InMemoryReferralRegistry();

/**
 * FTC 16 CFR Section 255.5 compliant share copy: explicit material-connection disclosure
 * appears BEFORE the referral URL so recipients read the incentive upfront.
 */
export function buildFtcCompliantShareCopy(
  referralCode: string,
  origin = "https://www.galaxysportsedge.com",
): string {
  const normalizedCode = (referralCode ?? "").trim() || "demo";
  const cleanCode = encodeURIComponent(normalizedCode);
  const cleanOrigin = origin.replace(/\/+$/, "");
  return `I use Galaxy Sports Edge's free Promo EV and No-Vig math calculators (full disclosure: if 5 friends verify their email through my link, I earn a replacement-credit slate pass): ${cleanOrigin}/rewards?ref=${cleanCode}`;
}

/**
 * Settle a 5-referral Credit-Back Replacement Slate Pass through the canonical
 * `store-credit-ledger.ts` engine (`<= 0.00u` net -> 100% replacement credit or $35 upgrade credit).
 */
export async function settleReferralCreditBackPass(params: {
  readonly referralAwardId: string;
  readonly slateKey: string;
  readonly equivalentPackPriceCents: number;
  readonly choice: CreditChoice;
  readonly plays: readonly PackPlayOutcome[];
  readonly store: StoreCreditStore;
  readonly now?: Date;
}): Promise<SettlePackResult> {
  return settlePack(
    {
      purchaseId: `referral_award_${params.referralAwardId}`,
      slateKey: params.slateKey,
      packPriceCents: params.equivalentPackPriceCents,
      tier: "credit-back",
      choice: params.choice,
      plays: params.plays,
      now: params.now,
    },
    params.store,
  );
}

export { UPGRADE_CREDIT_CENTS };
