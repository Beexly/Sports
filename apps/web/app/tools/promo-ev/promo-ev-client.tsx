"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { parseOddsInputToDecimal, type OddsFormat } from "@/lib/tools/betting-math";
import {
  bridgeOfferSummaryToPromoEv,
  calculateBonusBetSnr,
  calculateDepositMatchRollover,
  calculateProfitBoost,
  calculateSecondChanceBet,
  depositMatchToOfferEconomics,
  PROMO_EV_METHOD_NOTE,
  type PromoCalculatorPreset,
  type PromoMode,
  type RolloverBasis,
} from "@/lib/tools/promo-ev";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { HonestyNote } from "@/components/tools/honesty-note";
import { OddsFormatToggle } from "@/components/tools/odds-format-toggle";
import { NUMERIC_TEXT_CLASS } from "@/lib/format/stat";
import { capturePostHogFunnelEvent } from "@/lib/telemetry/posthog-client";

const INPUT_CLASS = `w-full rounded-lg border border-mineral bg-eclipse/60 px-3 py-2 text-sm text-ion transition-colors placeholder:text-ion-3 hover:border-mineral-hi focus:border-orbital-cyan ${NUMERIC_TEXT_CLASS}`;

const PROMO_TABS: ReadonlyArray<{ id: PromoMode; label: string }> = [
  { id: "bonus-bet-snr", label: "Bonus Bet (SNR)" },
  { id: "profit-boost", label: "Profit Boost" },
  { id: "second-chance", label: "Second-Chance" },
  { id: "deposit-match", label: "Deposit Match" },
];

const SUMMARY_PRESETS = [
  {
    label: "$1,000 no-rollover welcome",
    text: "$1,000 welcome bonus, no rollover",
  },
  {
    label: "$1,500 at 14x rollover",
    text: "$1,500 bonus, 14x rollover",
  },
  {
    label: "$2,000 casino at 35x rollover",
    text: "$2,000 casino bonus, 35x rollover",
  },
  {
    label: "$100 bonus bet",
    text: "$100 bonus bet",
  },
] as const;

function fmtSignedUsd(n: number): string {
  const sign = n > 0 ? "+" : n < 0 ? "-" : "+";
  return `${sign}$${Math.abs(n).toFixed(2)}`;
}

function fmtSignedSummaryUsd(val: number): string {
  const sign = val > 0 ? "+" : val < 0 ? "-" : "";
  return `${sign}$${Math.abs(val).toFixed(2)}`;
}

function parseOptionalPositive(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const n = Number(trimmed);
  return Number.isFinite(n) && n > 0 ? n : NaN;
}

export function PromoEvClient(props: {
  onApplyPreset?: (preset: PromoCalculatorPreset) => void;
} = {}): JSX.Element {
  const [summary, setSummary] = useState<string>(SUMMARY_PRESETS[0].text);
  const lastTrackedSummaryRef = useRef<string>(SUMMARY_PRESETS[0].text);

  const bridged = useMemo(() => bridgeOfferSummaryToPromoEv(summary), [summary]);
  const result = bridged?.economics ?? null;
  const totalDollarEv = bridged?.reconciledTotalEvUsd ?? null;

  function emitSummaryPromoCalculated(rawSummary: string, source: string): void {
    const evaluated = bridgeOfferSummaryToPromoEv(rawSummary);
    if (!evaluated) return;
    lastTrackedSummaryRef.current = rawSummary;
    capturePostHogFunnelEvent("promo_ev_calculated", {
      surface: source,
      hold_used: evaluated.economics.holdUsed,
      rollover_x: evaluated.economics.rollover,
      ev_per_100: evaluated.economics.evPer100,
      verdict: evaluated.economics.verdict,
    });
  }

  return (
    <div className="surface-card p-6 sm:p-8">
      <div>
        <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
          Paste promotion summary text
        </span>
        <textarea
          rows={3}
          value={summary}
          onChange={(e) => setSummary(e.target.value)}
          onBlur={() => {
            if (summary !== lastTrackedSummaryRef.current) {
              emitSummaryPromoCalculated(summary, "summary_blur");
            }
          }}
          aria-label="Promotion offer summary text"
          placeholder="Example: Deposit $500, get a $500 bonus with 10x rollover"
          className="mt-2 w-full rounded-lg border border-mineral bg-eclipse/60 px-3 py-2.5 text-sm text-ion transition-colors placeholder:text-ion-3 hover:border-mineral-hi focus:border-orbital-cyan"
        />
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {SUMMARY_PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => {
              setSummary(preset.text);
              emitSummaryPromoCalculated(preset.text, "summary_preset");
            }}
            className="rounded-md border border-mineral bg-obsidian/70 px-2.5 py-1 font-mono text-xs text-ion-1 transition-colors hover:border-orbital-cyan hover:text-ion-white"
          >
            {preset.label}
          </button>
        ))}
      </div>

      {result && totalDollarEv !== null ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-4">
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              EV per $100 bonus
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {fmtSignedSummaryUsd(result.evPer100)}
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Total estimated EV
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {fmtSignedSummaryUsd(totalDollarEv)}
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Rollover &amp; hold
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {result.note.startsWith("explicit no-rollover") ? 0 : result.rollover}x @{" "}
              {(result.holdUsed * 100).toFixed(1)}%
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Arithmetic verdict
            </p>
            <p className="mt-1 font-mono text-sm font-bold uppercase tracking-wider text-orbital-cyan">
              {result.verdict}
            </p>
          </div>
        </div>
      ) : (
        <div className="mt-6 rounded-lg border border-mineral bg-obsidian/60 p-4 text-sm text-ion-1">
          Include a specific bonus dollar amount (and a numeric multiplier whenever rollover is mentioned) to price the offer. Qualifying stakes alone such as &quot;Bet $5, get a bonus&quot; return no estimate instead of guessing.
        </div>
      )}

      {result && bridged ? (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-ion-2">
            Parsed ceiling: ${result.bonusUsd.toLocaleString()} - {result.note}.
          </p>
          {props.onApplyPreset ? (
            <button
              type="button"
              data-testid="load-summary-into-calculator"
              onClick={() => {
                emitSummaryPromoCalculated(summary, "load_into_calculator");
                props.onApplyPreset?.(bridged.preset);
              }}
              className="rounded-md border border-orbital-cyan/60 bg-obsidian/80 px-3 py-1.5 font-mono text-xs font-semibold text-orbital-cyan transition-colors hover:bg-orbital-cyan hover:text-ion-blue-ink"
            >
              Load into structured calculator
            </button>
          ) : null}
        </div>
      ) : null}

      <FormulaPlaque
        className="mt-6"
        label="Offer EV per $100"
        formula={"EV_100 = 100 * (conversion - effective_rolls * hold)\nTotal_EV = (bonus_usd / 100) * EV_100"}
      />
    </div>
  );
}

export function PromoEvCalculatorClient(props: {
  externalPreset?: { preset: PromoCalculatorPreset; nonce: number } | null;
} = {}): JSX.Element {
  const [mode, setMode] = useState<PromoMode>("bonus-bet-snr");
  const [oddsFormat, setOddsFormat] = useState<OddsFormat>("american");

  const [snrStake, setSnrStake] = useState("100");
  const [snrOdds, setSnrOdds] = useState("+300");
  const [snrOppOdds, setSnrOppOdds] = useState("-360");
  const [snrManualProb, setSnrManualProb] = useState("");

  const [boostStake, setBoostStake] = useState("50");
  const [boostOdds, setBoostOdds] = useState("+100");
  const [boostFairProb, setBoostFairProb] = useState("50");
  const [boostPct, setBoostPct] = useState("50");
  const [boostMaxStake, setBoostMaxStake] = useState("50");
  const [boostMaxWinCap, setBoostMaxWinCap] = useState("");

  const [scStake, setScStake] = useState("100");
  const [scOdds, setScOdds] = useState("+200");
  const [scFairProb, setScFairProb] = useState("33.33");
  const [scSnrConv, setScSnrConv] = useState("70");
  const [scMaxRefund, setScMaxRefund] = useState("100");

  const [dmDeposit, setDmDeposit] = useState("100");
  const [dmMatchPct, setDmMatchPct] = useState("100");
  const [dmMaxBonus, setDmMaxBonus] = useState("250");
  const [dmRollover, setDmRollover] = useState("5");
  const [dmHoldDrag, setDmHoldDrag] = useState("4.5");
  const [dmConversionPct, setDmConversionPct] = useState("100");
  const [dmIsFreePlay, setDmIsFreePlay] = useState(false);
  const [dmBasis, setDmBasis] = useState<RolloverBasis>("deposit-plus-bonus");

  useEffect(() => {
    if (!props.externalPreset) return;
    const p = props.externalPreset.preset;
    setMode(p.targetMode);
    setSnrStake(String(p.snrStake));
    if (p.targetMode === "bonus-bet-snr") {
      setOddsFormat("american");
      setSnrOdds(p.snrOddsAmerican);
      setSnrOppOdds("");
      setSnrManualProb(p.snrManualFairProbPct);
    }
    setDmDeposit(String(p.depositAmount));
    setDmMatchPct(String(p.matchPct));
    setDmMaxBonus(String(p.maxBonusCap));
    setDmRollover(String(p.rolloverMultiple));
    setDmHoldDrag(String(p.avgHoldDragPct));
    setDmConversionPct(String(p.bonusConversionPct));
    setDmIsFreePlay(p.isFreePlayCredit);
    setDmBasis(p.rolloverBasis);
  }, [props.externalPreset]);

  const snrResult = useMemo(() => {
    const stake = Number(snrStake.trim());
    const dec = parseOddsInputToDecimal(snrOdds, oddsFormat);
    const opp = snrOppOdds.trim() ? parseOddsInputToDecimal(snrOppOdds, oddsFormat) : null;
    if (snrOppOdds.trim() && opp === null) return null;
    const manualProbNum = snrManualProb.trim() ? Number(snrManualProb.trim()) / 100 : null;
    if (snrManualProb.trim() && (manualProbNum === null || !Number.isFinite(manualProbNum))) {
      return null;
    }
    if (dec === null) return null;
    return calculateBonusBetSnr({
      stake,
      decimalOdds: dec,
      fairProb: manualProbNum,
      opposingDecimalOdds: opp,
    });
  }, [snrStake, snrOdds, snrOppOdds, snrManualProb, oddsFormat]);

  const boostResult = useMemo(() => {
    const stake = Number(boostStake.trim());
    const dec = parseOddsInputToDecimal(boostOdds, oddsFormat);
    const fairProb = Number(boostFairProb.trim()) / 100;
    const boost = Number(boostPct.trim());
    const maxStake = parseOptionalPositive(boostMaxStake);
    const maxWin = boostMaxWinCap.trim() ? Number(boostMaxWinCap.trim()) : null;
    if (dec === null) return null;
    if (Number.isNaN(maxStake)) return null;
    if (boostMaxWinCap.trim() && (maxWin === null || !Number.isFinite(maxWin) || maxWin < 0)) {
      return null;
    }
    return calculateProfitBoost({
      stake,
      decimalOdds: dec,
      fairProb,
      boostPct: boost,
      maxStake,
      maxWinningsCap: maxWin,
    });
  }, [boostStake, boostOdds, boostFairProb, boostPct, boostMaxStake, boostMaxWinCap, oddsFormat]);

  const scResult = useMemo(() => {
    const stake = Number(scStake.trim());
    const dec = parseOddsInputToDecimal(scOdds, oddsFormat);
    const fairProb = Number(scFairProb.trim()) / 100;
    const snrConv = Number(scSnrConv.trim());
    const maxRef = scMaxRefund.trim() ? Number(scMaxRefund.trim()) : null;
    if (dec === null) return null;
    if (scMaxRefund.trim() && (maxRef === null || !Number.isFinite(maxRef) || maxRef < 0)) {
      return null;
    }
    return calculateSecondChanceBet({
      stake,
      decimalOdds: dec,
      fairProb,
      snrConversionPct: snrConv,
      maxRefund: maxRef,
    });
  }, [scStake, scOdds, scFairProb, scSnrConv, scMaxRefund, oddsFormat]);

  const dmResult = useMemo(() => {
    const deposit = Number(dmDeposit.trim());
    const match = Number(dmMatchPct.trim());
    const maxBonus = dmMaxBonus.trim() ? Number(dmMaxBonus.trim()) : null;
    const rollover = Number(dmRollover.trim());
    const holdDrag = Number(dmHoldDrag.trim());
    const conversionPct = dmConversionPct.trim() ? Number(dmConversionPct.trim()) : 100;
    if (dmMaxBonus.trim() && (maxBonus === null || !Number.isFinite(maxBonus) || maxBonus < 0)) {
      return null;
    }
    return calculateDepositMatchRollover({
      depositAmount: deposit,
      matchPct: match,
      maxBonusCap: maxBonus,
      rolloverMultiple: rollover,
      avgHoldDragPct: holdDrag,
      rolloverBasis: dmBasis,
      bonusConversionPct: conversionPct,
      isFreePlayCredit: dmIsFreePlay,
    });
  }, [dmDeposit, dmMatchPct, dmMaxBonus, dmRollover, dmHoldDrag, dmConversionPct, dmIsFreePlay, dmBasis]);

  const calculatorInteractedRef = useRef(false);

  const activeCalculatorEv = useMemo(() => {
    if (mode === "bonus-bet-snr") return snrResult ? snrResult.expectedCashValue : null;
    if (mode === "profit-boost") return boostResult ? boostResult.expectedValue : null;
    if (mode === "second-chance") return scResult ? scResult.expectedValue : null;
    return dmResult ? dmResult.expectedNetValue : null;
  }, [mode, snrResult, boostResult, scResult, dmResult]);

  useEffect(() => {
    if (!calculatorInteractedRef.current || activeCalculatorEv === null) return;
    const timer = setTimeout(() => {
      capturePostHogFunnelEvent("promo_ev_calculated", {
        surface: "structured_calculator",
        mode,
        expected_ev_usd: Number(activeCalculatorEv.toFixed(2)),
        positive_ev: activeCalculatorEv > 0,
      });
    }, 300);
    return () => clearTimeout(timer);
  }, [mode, activeCalculatorEv]);

  return (
    <div
      className="surface-card p-6 sm:p-8"
      onChangeCapture={() => {
        calculatorInteractedRef.current = true;
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div role="tablist" aria-label="Promo type" className="flex flex-wrap gap-2">
          {PROMO_TABS.map((tab) => {
            const active = mode === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => {
                  calculatorInteractedRef.current = true;
                  setMode(tab.id);
                }}
                className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                  active
                    ? "border-orbital-cyan bg-orbital-cyan text-ion-blue-ink"
                    : "border-mineral bg-eclipse/60 text-ion-1 hover:border-mineral-hi hover:text-ion-white"
                }`}
              >
                {tab.label}
              </button>
            );
          })}
        </div>
        {mode !== "deposit-match" ? (
          <OddsFormatToggle
            format={oddsFormat}
            onChange={(nextFmt) => {
              calculatorInteractedRef.current = true;
              setOddsFormat(nextFmt);
            }}
          />
        ) : null}
      </div>

      {mode === "bonus-bet-snr" ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Bonus Bet Stake ($)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={snrStake}
              onChange={(e) => setSnrStake(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Bonus bet stake in dollars"
              min={0}
              step="1"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Promo Side Odds ({oddsFormat})
            </span>
            <input
              type="text"
              inputMode="decimal"
              value={snrOdds}
              onChange={(e) => setSnrOdds(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Promo side odds"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Opposing Side Odds ({oddsFormat})
            </span>
            <input
              type="text"
              inputMode="decimal"
              value={snrOppOdds}
              onChange={(e) => setSnrOppOdds(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Opposing side odds"
              placeholder={oddsFormat === "american" ? "-360" : "1.28"}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Manual Fair Win % (optional)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={snrManualProb}
              onChange={(e) => setSnrManualProb(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Manual fair win probability in percent"
              placeholder="Auto from two-way de-vig"
              min={0}
              max={100}
              step="0.1"
            />
          </label>
        </div>
      ) : null}

      {mode === "profit-boost" ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Stake ($)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={boostStake}
              onChange={(e) => setBoostStake(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Profit boost stake in dollars"
              min={0}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Boost Percentage (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={boostPct}
              onChange={(e) => setBoostPct(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Profit boost percentage"
              min={0}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Base Odds ({oddsFormat})
            </span>
            <input
              type="text"
              inputMode="decimal"
              value={boostOdds}
              onChange={(e) => setBoostOdds(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Profit boost base odds"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Fair Win Probability (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={boostFairProb}
              onChange={(e) => setBoostFairProb(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Profit boost fair win probability in percent"
              min={0}
              max={100}
              step="0.1"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Max Stake Cap ($, optional)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={boostMaxStake}
              onChange={(e) => setBoostMaxStake(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Optional max stake cap in dollars"
              placeholder="No cap"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Max Boost Winnings Cap ($, optional)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={boostMaxWinCap}
              onChange={(e) => setBoostMaxWinCap(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Optional max boost winnings cap in dollars"
              placeholder="No cap"
            />
          </label>
        </div>
      ) : null}

      {mode === "second-chance" ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Stake ($)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={scStake}
              onChange={(e) => setScStake(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Second-chance stake in dollars"
              min={0}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Odds ({oddsFormat})
            </span>
            <input
              type="text"
              inputMode="decimal"
              value={scOdds}
              onChange={(e) => setScOdds(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Second-chance odds"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Fair Win Probability (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={scFairProb}
              onChange={(e) => setScFairProb(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Second-chance fair win probability in percent"
              min={0}
              max={100}
              step="0.1"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Bonus Bet SNR Conversion (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={scSnrConv}
              onChange={(e) => setScSnrConv(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Bonus bet SNR conversion rate in percent"
              min={0}
              max={100}
              step="1"
            />
          </label>

          <label className="block sm:col-span-2">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Max Refund Cap ($, optional)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={scMaxRefund}
              onChange={(e) => setScMaxRefund(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Max refund cap in dollars"
              placeholder="No cap"
            />
          </label>
        </div>
      ) : null}

      {mode === "deposit-match" ? (
        <div className="mt-6 grid gap-5 sm:grid-cols-2">
          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Deposit Amount ($)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmDeposit}
              onChange={(e) => setDmDeposit(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Deposit amount in dollars"
              min={0}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Match Percentage (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmMatchPct}
              onChange={(e) => setDmMatchPct(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Deposit match percentage"
              min={0}
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Max Bonus Cap ($, optional)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmMaxBonus}
              onChange={(e) => setDmMaxBonus(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Max bonus cap in dollars"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Rollover Multiple (x)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmRollover}
              onChange={(e) => setDmRollover(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Rollover multiple"
              min={0}
              step="0.5"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Average Market Hold Drag (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmHoldDrag}
              onChange={(e) => setDmHoldDrag(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Average market hold drag in percent"
              min={0}
              max={99}
              step="0.1"
            />
          </label>

          <label className="block">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Rollover Basis
            </span>
            <select
              value={dmBasis}
              onChange={(e) => setDmBasis(e.target.value as RolloverBasis)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Rollover basis"
            >
              <option value="deposit-plus-bonus">Deposit + Bonus</option>
              <option value="bonus-only">Bonus Only</option>
            </select>
          </label>

          <label className="block sm:col-span-2">
            <span className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
              Bonus Credit Conversion (%)
            </span>
            <input
              type="number"
              inputMode="decimal"
              value={dmConversionPct}
              onChange={(e) => setDmConversionPct(e.target.value)}
              className={`${INPUT_CLASS} mt-2`}
              aria-label="Bonus credit conversion percentage"
              min={1}
              max={100}
              step="1"
            />
          </label>
        </div>
      ) : null}

      <div className="mt-8 border-t border-mineral pt-6" aria-live="polite">
        {mode === "bonus-bet-snr" ? (
          snrResult ? (
            <>
              <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Bonus Bet Cash Value (SNR)
              </p>
              <p
                data-testid="promo-ev-result"
                className={`mt-2 text-4xl font-bold sm:text-5xl ${NUMERIC_TEXT_CLASS} text-verify`}
              >
                {fmtSignedUsd(snrResult.expectedCashValue)}
              </p>
              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Conversion Efficiency
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    {snrResult.conversionEfficiencyPct.toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Fair Win Prob
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    {(snrResult.fairProb * 100).toFixed(2)}%
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Fair Hold
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    {snrResult.fairHoldPct.toFixed(2)}%
                  </p>
                </div>
              </div>
              <FormulaPlaque className="mt-5" formula={snrResult.formula} />
            </>
          ) : (
            <p className="text-sm text-ion-1">
              Enter a positive bonus bet stake, valid odds, and either opposing market odds or a manual fair win probability.
            </p>
          )
        ) : null}

        {mode === "profit-boost" ? (
          boostResult ? (
            <>
              <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Boosted Expected Value
              </p>
              <p
                data-testid="promo-ev-result"
                className={`mt-2 text-4xl font-bold sm:text-5xl ${NUMERIC_TEXT_CLASS} ${
                  boostResult.expectedValue >= 0 ? "text-verify" : "text-alert"
                }`}
              >
                {fmtSignedUsd(boostResult.expectedValue)}
              </p>
              <p className="mt-2 text-sm text-ion-1">
                Effective stake ${boostResult.effectiveStake.toFixed(2)} at effective decimal odds{" "}
                <span className={NUMERIC_TEXT_CLASS}>
                  {boostResult.effectiveDecimalOdds.toFixed(3)}
                </span>{" "}
                (boost adds{" "}
                <span className={NUMERIC_TEXT_CLASS}>
                  {fmtSignedUsd(boostResult.boostValueAdded)}
                </span>{" "}
                EV).
              </p>
              <FormulaPlaque className="mt-5" formula={boostResult.formula} />
            </>
          ) : (
            <p className="text-sm text-ion-1">
              Enter valid stake, odds, fair win probability (0-100%), and boost percentage.
            </p>
          )
        ) : null}

        {mode === "second-chance" ? (
          scResult ? (
            <>
              <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Second-Chance Expected Value
              </p>
              <p
                data-testid="promo-ev-result"
                className={`mt-2 text-4xl font-bold sm:text-5xl ${NUMERIC_TEXT_CLASS} ${
                  scResult.expectedValue >= 0 ? "text-verify" : "text-alert"
                }`}
              >
                {fmtSignedUsd(scResult.expectedValue)}
              </p>
              <p className="mt-2 text-sm text-ion-1">
                Refund bonus bet (${scResult.refundFaceValue.toFixed(2)} face) is valued at{" "}
                <span className={NUMERIC_TEXT_CLASS}>${scResult.refundCashValue.toFixed(2)}</span> cash
                on loss, adding{" "}
                <span className={NUMERIC_TEXT_CLASS}>{fmtSignedUsd(scResult.promoLift)}</span> EV.
              </p>
              <FormulaPlaque className="mt-5" formula={scResult.formula} />
            </>
          ) : (
            <p className="text-sm text-ion-1">
              Enter valid stake, odds, fair win probability, and SNR conversion percentage.
            </p>
          )
        ) : null}

        {mode === "deposit-match" ? (
          dmResult ? (
            <>
              <p className="font-mono text-xs font-semibold uppercase tracking-[0.18em] text-ion-2">
                Net Deposit Match EV After Rollover
              </p>
              <p
                data-testid="promo-ev-result"
                className={`mt-2 text-4xl font-bold sm:text-5xl ${NUMERIC_TEXT_CLASS} ${
                  dmResult.expectedNetValue >= 0 ? "text-verify" : "text-alert"
                }`}
              >
                {fmtSignedUsd(dmResult.expectedNetValue)}
              </p>
              <div className="mt-4 grid gap-3 sm:grid-cols-3">
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Bonus Granted
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    ${dmResult.bonusAmount.toFixed(2)}
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Required Handle
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    ${dmResult.requiredHandle.toFixed(2)}
                  </p>
                </div>
                <div className="rounded-lg border border-mineral bg-carbon/40 px-4 py-3">
                  <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-ion-2">
                    Expected Hold Drag
                  </span>
                  <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                    -${dmResult.expectedHoldDrag.toFixed(2)}
                  </p>
                </div>
              </div>
              {(() => {
                const reverseEcon = depositMatchToOfferEconomics(dmResult);
                return (
                  <p
                    data-testid="reverse-offer-economics-verdict"
                    className="mt-3 font-mono text-xs text-ion-1"
                  >
                    Normalized Offer EV per $100 bonus:{" "}
                    <span className={`font-semibold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
                      {fmtSignedSummaryUsd(reverseEcon.evPer100)}
                    </span>{" "}
                    ({reverseEcon.verdict} - {reverseEcon.note}).
                  </p>
                );
              })()}
              <FormulaPlaque className="mt-5" formula={dmResult.formula} />
            </>
          ) : (
            <p className="text-sm text-ion-1">
              Enter valid deposit amount, match percentage, rollover multiple, and market hold drag.
            </p>
          )
        ) : null}

        <HonestyNote className="mt-4">{PROMO_EV_METHOD_NOTE}</HonestyNote>
      </div>
    </div>
  );
}

export function PromoEvUnifiedWorkbench(): JSX.Element {
  const [externalPreset, setExternalPreset] = useState<{
    preset: PromoCalculatorPreset;
    nonce: number;
  } | null>(null);

  return (
    <div className="space-y-6">
      <PromoEvCalculatorClient externalPreset={externalPreset} />
      <PromoEvClient
        onApplyPreset={(preset) =>
          setExternalPreset((prev) => ({
            preset,
            nonce: (prev?.nonce ?? 0) + 1,
          }))
        }
      />
    </div>
  );
}
