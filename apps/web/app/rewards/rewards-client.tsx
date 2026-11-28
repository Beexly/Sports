"use client";

import { useMemo, useState, type FormEvent } from "react";
import { buildFtcCompliantShareCopy } from "@/lib/referrals/referral-ladder";
import {
  FTC_REFERRAL_DISCLOSURE,
  REFERRAL_LADDER_TIERS,
} from "@/lib/rewards/referral-ladder";
import { capturePostHogFunnelEvent } from "@/lib/telemetry/posthog-client";

interface LadderSummaryView {
  readonly code: string;
  readonly verifiedCount: number;
  readonly pendingCount: number;
  readonly currentTier: {
    readonly tierKey: string;
    readonly title: string;
    readonly rewardLabel: string;
  };
  readonly nextTier: {
    readonly minVerifiedFriends: number;
    readonly title: string;
    readonly rewardLabel: string;
  } | null;
  readonly tiers: ReadonlyArray<{
    readonly minVerifiedFriends: number;
    readonly tierKey: string;
    readonly title: string;
    readonly rewardLabel: string;
    readonly unlocked: boolean;
  }>;
  readonly redactedReferees: ReadonlyArray<{
    readonly hint: string;
    readonly status: "PENDING" | "VERIFIED";
    readonly createdAt: string;
  }>;
}

export interface RewardsClientProps {
  readonly initialRefCode?: string;
  readonly initialReferredBy?: string;
  readonly initialVerifyToken?: string;
}

const INPUT_CLASS =
  "w-full rounded-lg border border-mineral bg-eclipse/60 px-3 py-2 text-sm text-ion transition-colors placeholder:text-ion-3 hover:border-mineral-hi focus:border-orbital-cyan";

export function RewardsClient({
  initialRefCode = "",
  initialReferredBy,
  initialVerifyToken = "",
}: RewardsClientProps = {}): JSX.Element {
  const effectiveInitialRef = (initialReferredBy ?? initialRefCode).trim();
  const [ownerEmail, setOwnerEmail] = useState("");
  const [registerCode, setRegisterCode] = useState(effectiveInitialRef);
  const [registerMsg, setRegisterMsg] = useState<string | null>(null);
  const [registerErr, setRegisterErr] = useState<string | null>(null);

  const [inviteCode, setInviteCode] = useState(effectiveInitialRef);
  const [friendEmail, setFriendEmail] = useState("");
  const [inviteMsg, setInviteMsg] = useState<string | null>(null);
  const [inviteErr, setInviteErr] = useState<string | null>(null);

  const [verifyToken, setVerifyToken] = useState(initialVerifyToken);
  const [verifyMsg, setVerifyMsg] = useState<string | null>(null);
  const [verifyErr, setVerifyErr] = useState<string | null>(null);

  const [lookupCode, setLookupCode] = useState(effectiveInitialRef);
  const [ladder, setLadder] = useState<LadderSummaryView | null>(null);
  const [lookupErr, setLookupErr] = useState<string | null>(null);

  const shareText = useMemo(
    () => buildFtcCompliantShareCopy(registerCode || effectiveInitialRef || "demo"),
    [registerCode, effectiveInitialRef],
  );

  async function fetchLadder(code: string): Promise<void> {
    setLookupErr(null);
    const trimmed = code.trim();
    if (!trimmed) {
      setLookupErr("Enter a referral code to check progress.");
      return;
    }
    const res = await fetch(
      `/api/rewards/referral?code=${encodeURIComponent(trimmed)}`,
      { cache: "no-store" },
    );
    const data = (await res.json()) as LadderSummaryView & { ok?: boolean; error?: string };
    if (!res.ok || !data.ok) {
      setLadder(null);
      setLookupErr(data.error ?? "Could not load referral progress.");
      return;
    }
    setLadder(data);
  }

  async function handleRegister(e: FormEvent): Promise<void> {
    e.preventDefault();
    setRegisterErr(null);
    setRegisterMsg(null);
    const res = await fetch("/api/rewards/referral", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "register", email: ownerEmail }),
    });
    const data = (await res.json()) as {
      ok?: boolean;
      code?: string;
      referralPath?: string;
      error?: string;
    };
    if (!res.ok || !data.ok || !data.code) {
      setRegisterErr(data.error ?? "Could not activate referral code.");
      return;
    }
    setRegisterCode(data.code);
    setInviteCode(data.code);
    setLookupCode(data.code);
    setRegisterMsg(`Referral link ready: ${data.referralPath ?? `/rewards?ref=${data.code}`}`);
    capturePostHogFunnelEvent("referral_reward_shared", {
      action: "register_link_ready",
      has_code: true,
    });
    await fetchLadder(data.code);
  }

  async function handleInvite(e: FormEvent): Promise<void> {
    e.preventDefault();
    setInviteErr(null);
    setInviteMsg(null);
    const res = await fetch("/api/rewards/referral", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "invite",
        referrerCode: inviteCode,
        refereeEmail: friendEmail,
      }),
    });
    const data = (await res.json()) as { ok?: boolean; message?: string; error?: string };
    if (!res.ok || !data.ok) {
      setInviteErr(data.error ?? "Could not record referral invite.");
      return;
    }
    setFriendEmail("");
    setInviteMsg(data.message ?? "Verification request recorded if eligible.");
    capturePostHogFunnelEvent("referral_reward_shared", {
      action: "double_opt_in_invite_queued",
      has_code: Boolean(inviteCode.trim()),
    });
  }

  async function handleVerify(e: FormEvent): Promise<void> {
    e.preventDefault();
    setVerifyErr(null);
    setVerifyMsg(null);
    const res = await fetch("/api/rewards/referral", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action: "verify", token: verifyToken }),
    });
    const data = (await res.json()) as {
      ok?: boolean;
      referrerCode?: string;
      verifiedCount?: number;
      error?: string;
    };
    if (!res.ok || !data.ok) {
      setVerifyErr(data.error ?? "Could not verify opt-in token.");
      return;
    }
    setVerifyMsg(
      `Verified opt-in recorded for code ${data.referrerCode ?? ""} (verified friends: ${data.verifiedCount ?? 0}).`,
    );
    if (data.referrerCode) {
      setLookupCode(data.referrerCode);
      await fetchLadder(data.referrerCode);
    }
  }

  const verifiedCount = ladder?.verifiedCount ?? 0;

  return (
    <div className="space-y-10">
      {effectiveInitialRef ? (
        <div className="rounded-lg border border-orbital-cyan/50 bg-eclipse/80 p-4 text-sm text-ion-white">
          <span className="font-mono text-xs uppercase tracking-[0.16em] text-orbital-cyan">
            Referral link detected
          </span>
          <p className="mt-1 text-ion-1">
            Invited via code <code className="font-mono text-ion-white">{effectiveInitialRef}</code>.
            Referral credit unlocks only after double-opt-in email confirmation.
          </p>
        </div>
      ) : null}

      {/* Referral Ladder Milestones */}
      <section aria-labelledby="ladder-heading" className="surface-card p-6 sm:p-8">
        <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
          Referral Milestone Ladder
        </p>
        <h2 id="ladder-heading" className="mt-2 font-display text-2xl text-ion-white sm:text-3xl">
          Verified friend milestones
        </h2>
        <p className="mt-2 text-sm leading-6 text-ion-1">
          Only friends who complete double-opt-in verification with a valid, non-disposable email
          count toward your tier. Self-referrals and alias duplicates are filtered out automatically.
        </p>

        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {REFERRAL_LADDER_TIERS.map((tier) => {
            const unlocked = verifiedCount >= tier.minVerifiedFriends;
            return (
              <div
                key={tier.tierKey}
                data-testid={`ladder-tier-${tier.minVerifiedFriends}`}
                className={`rounded-lg border p-4 ${
                  unlocked
                    ? "border-orbital-cyan/70 bg-orbital-cyan/10"
                    : "border-mineral bg-carbon/50"
                }`}
              >
                <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                  {tier.minVerifiedFriends} Verified
                </p>
                <p className="mt-1.5 text-base font-semibold text-ion-white">
                  {tier.rewardLabel}
                </p>
                <p className="mt-2 text-xs leading-5 text-ion-1">{tier.description}</p>
              </div>
            );
          })}
        </div>
      </section>

      {/* Invite link generator & double-opt-in forms */}
      <div className="grid gap-6 lg:grid-cols-2">
        <section className="surface-card p-6">
          <p className="font-mono text-xs uppercase tracking-[0.18em] text-orbital-cyan">
            Step 1: Activate Your Invite Link
          </p>
          <h3 className="mt-2 text-xl font-semibold text-ion-white">
            Generate your personal referral code
          </h3>
          <form onSubmit={handleRegister} className="mt-4 space-y-4">
            <label className="block">
              <span className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
                Your Email
              </span>
              <input
                type="email"
                required
                value={ownerEmail}
                onChange={(e) => setOwnerEmail(e.target.value)}
                placeholder="you@example.com"
                className={`${INPUT_CLASS} mt-2`}
                aria-label="Your email for referral code"
              />
            </label>
            <button type="submit" className="btn btn-primary w-full">
              Get My Referral Link
            </button>
          </form>
          {registerErr ? (
            <p className="mt-3 text-xs text-alert" role="alert">
              {registerErr}
            </p>
          ) : null}
          {registerMsg ? (
            <div className="mt-4 rounded-lg border border-orbital-cyan/50 bg-carbon/60 p-3 text-xs text-ion-white">
              <p className="font-mono text-orbital-cyan">{registerMsg}</p>
              <p className="mt-1 text-ion-1">Code: {registerCode}</p>
            </div>
          ) : null}
          <pre className="mt-4 overflow-x-auto whitespace-pre-wrap rounded-lg border border-mineral bg-obsidian/70 p-3 font-mono text-xs text-ion-1">
            {shareText}
          </pre>
        </section>

        <section className="surface-card p-6">
          <p className="font-mono text-xs uppercase tracking-[0.18em] text-plasma-glow">
            Step 2: Double-Opt-In Friend Referral
          </p>
          <h3 className="mt-2 text-xl font-semibold text-ion-white">
            Invite or verify a friend
          </h3>
          <form onSubmit={handleInvite} className="mt-4 space-y-3">
            <label className="block">
              <span className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
                Referral Code
              </span>
              <input
                type="text"
                required
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                placeholder="GSE-XXXXXXXXXX"
                className={`${INPUT_CLASS} mt-1.5`}
                aria-label="Referral code for invite"
              />
            </label>
            <label className="block">
              <span className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
                Friend Email (Double-Opt-In Required)
              </span>
              <input
                type="email"
                required
                value={friendEmail}
                onChange={(e) => setFriendEmail(e.target.value)}
                placeholder="friend@example.com"
                className={`${INPUT_CLASS} mt-1.5`}
                aria-label="Friend email for invite"
              />
            </label>
            <button type="submit" className="btn btn-ghost w-full">
              Queue Friend Verification
            </button>
          </form>
          {inviteErr ? (
            <p className="mt-3 text-xs text-alert" role="alert">
              {inviteErr}
            </p>
          ) : null}
          {inviteMsg ? (
            <p className="mt-3 text-xs text-verify">{inviteMsg}</p>
          ) : null}

          <form onSubmit={handleVerify} className="mt-6 space-y-3 border-t border-mineral pt-4">
            <label className="block">
              <span className="font-mono text-xs uppercase tracking-[0.14em] text-ion-2">
                Confirm Opt-In Token
              </span>
              <input
                type="text"
                required
                value={verifyToken}
                onChange={(e) => setVerifyToken(e.target.value)}
                placeholder="Paste verification token"
                className={`${INPUT_CLASS} mt-1.5`}
                aria-label="Double-opt-in verification token"
              />
            </label>
            <button type="submit" className="btn btn-primary w-full">
              Complete Verification
            </button>
          </form>
          {verifyErr ? (
            <p className="mt-3 text-xs text-alert" role="alert">
              {verifyErr}
            </p>
          ) : null}
          {verifyMsg ? (
            <p className="mt-3 text-xs text-verify">{verifyMsg}</p>
          ) : null}
        </section>
      </div>

      {/* Ladder Lookup */}
      <section className="surface-card p-6">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div className="flex-1">
            <p className="font-mono text-xs uppercase tracking-[0.18em] text-ion-2">
              Ladder Status Check
            </p>
            <label className="mt-2 block">
              <span className="sr-only">Lookup referral code</span>
              <input
                type="text"
                value={lookupCode}
                onChange={(e) => setLookupCode(e.target.value)}
                placeholder="Enter your referral code (e.g. GSE-A1B2C3D4E5)"
                className={INPUT_CLASS}
                aria-label="Lookup referral code"
              />
            </label>
          </div>
          <button
            type="button"
            onClick={() => void fetchLadder(lookupCode)}
            className="btn btn-ghost"
          >
            Check Ladder Progress
          </button>
        </div>

        {lookupErr ? (
          <p className="mt-3 text-xs text-alert" role="alert">
            {lookupErr}
          </p>
        ) : null}

        {ladder ? (
          <div className="mt-5 grid gap-4 border-t border-mineral pt-4 sm:grid-cols-3">
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                Verified Friends
              </p>
              <p className="mt-1 text-2xl font-bold text-ion-white">
                {ladder.verifiedCount}
              </p>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                Current Tier
              </p>
              <p className="mt-1 text-lg font-semibold text-orbital-cyan">
                {ladder.currentTier.rewardLabel}
              </p>
            </div>
            <div>
              <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                Pending Invites
              </p>
              <p className="mt-1 text-2xl font-bold text-ion-white">
                {ladder.pendingCount}
              </p>
            </div>
          </div>
        ) : null}
      </section>

      {/* FTC 16 CFR 255 Disclosure */}
      <aside
        data-testid="ftc-referral-disclosure"
        className="rounded-lg border border-mineral bg-carbon/60 p-4 text-xs leading-5 text-ion-1"
      >
        {FTC_REFERRAL_DISCLOSURE}
      </aside>
    </div>
  );
}
