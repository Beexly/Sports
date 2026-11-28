"use client";

import { useMemo, useState } from "react";
import {
  buildFtcCompliantShareCopy,
  REFERRAL_MILESTONE_LADDER,
  UPGRADE_CREDIT_CENTS,
} from "@/lib/referrals/referral-ladder";
import { packNetUnits, type PackPlayOutcome } from "@/lib/billing/store-credit-ledger";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { NUMERIC_TEXT_CLASS } from "@/lib/format/stat";

const SCENARIOS: ReadonlyArray<{
  readonly label: string;
  readonly packPriceCents: number;
  readonly plays: readonly PackPlayOutcome[];
}> = [
  {
    label: "1W - 2L slate (-1.09u net)",
    packPriceCents: 1400,
    plays: [
      { pickId: "p1", result: "WIN", americanPrice: -110 },
      { pickId: "p2", result: "LOSS", americanPrice: -110 },
      { pickId: "p3", result: "LOSS", americanPrice: -110 },
    ],
  },
  {
    label: "1W - 1L at -110 (-0.09u net)",
    packPriceCents: 1400,
    plays: [
      { pickId: "p1", result: "WIN", americanPrice: -110 },
      { pickId: "p2", result: "LOSS", americanPrice: -110 },
    ],
  },
  {
    label: "2W - 1L slate (+0.82u net)",
    packPriceCents: 1400,
    plays: [
      { pickId: "p1", result: "WIN", americanPrice: -110 },
      { pickId: "p2", result: "WIN", americanPrice: -110 },
      { pickId: "p3", result: "LOSS", americanPrice: -110 },
    ],
  },
];

export function RewardsClient(): JSX.Element {
  const [handle, setHandle] = useState("member01");
  const [scenarioIdx, setScenarioIdx] = useState(0);
  const [copied, setCopied] = useState(false);

  const shareText = useMemo(() => buildFtcCompliantShareCopy(handle), [handle]);
  const scenario = SCENARIOS[scenarioIdx] ?? SCENARIOS[0]!;
  const netUnits = useMemo(() => packNetUnits(scenario.plays), [scenario]);
  const qualifiesForCredit = netUnits <= 0;

  async function handleCopy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(shareText);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="surface-card p-6 sm:p-8">
        <h2 className="font-display text-2xl tracking-tight text-ion-white">
          Double-opt-in milestone ladder
        </h2>
        <p className="mt-2 text-sm text-ion-1">
          A referral counts only after your friend verifies their email inbox.
          Disposable domains, plus-aliases, and self-referrals are filtered
          automatically.
        </p>

        <div className="mt-6 space-y-3">
          {REFERRAL_MILESTONE_LADDER.map((item) => (
            <div
              key={item.code}
              className="rounded-lg border border-mineral bg-obsidian/60 p-4"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs font-bold uppercase tracking-[0.16em] text-orbital-cyan">
                  {item.title}
                </span>
                <span className={`font-mono text-xs text-ion-2 ${NUMERIC_TEXT_CLASS}`}>
                  {item.requiredVerifiedReferrals} verified
                </span>
              </div>
              <p className="mt-1.5 text-sm leading-6 text-ion-1">
                {item.rewardSummary}
              </p>
            </div>
          ))}
        </div>
      </div>

      <div className="surface-card p-6 sm:p-8">
        <h2 className="font-display text-2xl tracking-tight text-ion-white">
          Compliant share text (16 CFR Part 255)
        </h2>
        <p className="mt-2 text-sm text-ion-1">
          Material-connection disclosure is placed before the referral link automatically.
        </p>
        <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <input
            type="text"
            value={handle}
            onChange={(e) => setHandle(e.target.value)}
            aria-label="Your referral code"
            className="rounded-lg border border-mineral bg-eclipse/60 px-3 py-2 font-mono text-sm text-ion focus:border-orbital-cyan"
            placeholder="your-code"
          />
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="btn btn-ghost font-mono text-xs uppercase tracking-wider"
          >
            {copied ? "Copied" : "Copy share message"}
          </button>
        </div>
        <pre className="mt-4 overflow-x-auto whitespace-pre-wrap rounded-lg border border-mineral bg-obsidian/70 p-3.5 font-mono text-xs text-ion-1">
          {shareText}
        </pre>
      </div>

      <div className="surface-card p-6 sm:p-8">
        <h2 className="font-display text-2xl tracking-tight text-ion-white">
          Credit-Back Replacement Slate Pass settlement math
        </h2>
        <p className="mt-2 text-sm text-ion-1">
          Select a sample slate outcome below to inspect how the 5-referral
          Credit-Back Replacement Slate Pass grades flat 1u plays at published
          American prices.
        </p>

        <div className="mt-4 flex flex-wrap gap-2">
          {SCENARIOS.map((sc, idx) => (
            <button
              key={sc.label}
              type="button"
              onClick={() => setScenarioIdx(idx)}
              className={`rounded-md border px-3 py-1.5 font-mono text-xs transition-colors ${
                idx === scenarioIdx
                  ? "border-orbital-cyan bg-eclipse text-ion-white"
                  : "border-mineral bg-obsidian/70 text-ion-1 hover:border-orbital-cyan"
              }`}
            >
              {sc.label}
            </button>
          ))}
        </div>

        <div className="mt-5 grid gap-4 sm:grid-cols-3">
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Settled net units
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {netUnits > 0 ? `+${netUnits.toFixed(2)}u` : `${netUnits.toFixed(2)}u`}
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Option A: Replacement credit
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {qualifiesForCredit
                ? `$${(scenario.packPriceCents / 100).toFixed(2)} (100%)`
                : "$0.00 (positive slate)"}
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Option B: Membership credit
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {qualifiesForCredit
                ? `$${(UPGRADE_CREDIT_CENTS / 100).toFixed(2)}`
                : "$0.00 (positive slate)"}
            </p>
          </div>
        </div>

        <FormulaPlaque
          className="mt-6"
          label="Credit-back settlement rule"
          formula={"net_u = sum_i(WIN ? (decimal_i - 1) : LOSS ? -1 : 0)\nif net_u <= 0.0000: mint 100% pack credit OR $35.00 upgrade credit"}
        />
      </div>
    </div>
  );
}
