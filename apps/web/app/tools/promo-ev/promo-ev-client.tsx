"use client";

import { useMemo, useState } from "react";
import { estimateOfferEv } from "@/lib/promotions/economics";
import { FormulaPlaque } from "@/components/tools/formula-plaque";
import { NUMERIC_TEXT_CLASS } from "@/lib/format/stat";

const PRESETS = [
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
    text: "$100 free bet",
  },
] as const;

function fmtSignedUsd(val: number): string {
  const sign = val > 0 ? "+" : val < 0 ? "-" : "";
  return `${sign}$${Math.abs(val).toFixed(2)}`;
}

export function PromoEvClient(): JSX.Element {
  const [summary, setSummary] = useState<string>(PRESETS[0].text);

  const result = useMemo(() => estimateOfferEv(summary), [summary]);

  const totalDollarEv = useMemo(() => {
    if (!result) return null;
    return Math.round(((result.bonusUsd * result.evPer100) / 100) * 100) / 100;
  }, [result]);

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
          aria-label="Promotion offer summary text"
          placeholder="Example: Deposit $500, get a $500 bonus with 10x rollover"
          className="mt-2 w-full rounded-lg border border-mineral bg-eclipse/60 px-3 py-2.5 text-sm text-ion transition-colors placeholder:text-ion-3 hover:border-mineral-hi focus:border-orbital-cyan"
        />
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {PRESETS.map((preset) => (
          <button
            key={preset.label}
            type="button"
            onClick={() => setSummary(preset.text)}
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
              {fmtSignedUsd(result.evPer100)}
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-4">
            <p className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
              Total estimated EV
            </p>
            <p className={`mt-1 text-xl font-bold text-ion-white ${NUMERIC_TEXT_CLASS}`}>
              {fmtSignedUsd(totalDollarEv)}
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

      {result ? (
        <p className="mt-4 text-xs text-ion-2">
          Parsed ceiling: ${result.bonusUsd.toLocaleString()} - {result.note}.
        </p>
      ) : null}

      <FormulaPlaque
        className="mt-6"
        label="Offer EV per $100"
        formula={"EV_100 = 100 * (conversion - effective_rolls * hold)\nTotal_EV = (bonus_usd / 100) * EV_100"}
      />
    </div>
  );
}
