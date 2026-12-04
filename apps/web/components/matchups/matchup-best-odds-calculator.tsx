"use client";

import React, { useMemo, useState } from "react";
import { americanToDecimal } from "@/lib/tools/betting-math";
import type { MatchupBestOdds } from "@/lib/matchups/matchup-hubs-types";
import type { ClientPartnerBookInfo } from "@/lib/affiliate/affiliates";
import { AffiliateOddsButton } from "@/components/affiliate/affiliate-odds-button";

export interface MatchupBestOddsCalculatorProps {
  readonly bestOdds: MatchupBestOdds;
  readonly awayTeam: string;
  readonly homeTeam: string;
  readonly gameSlug: string;
  readonly activePartnerBooks?: readonly ClientPartnerBookInfo[];
}

interface MarketSelection {
  readonly id: string;
  readonly marketType: "Spread" | "Total" | "Moneyline" | "Team Total";
  readonly selectionLabel: string;
  readonly americanPrice: number;
  readonly bookName: string;
  readonly bookSlug: string;
}

function parseAmericanPrice(raw: string): number {
  const n = Number(raw);
  return Number.isFinite(n) && Math.abs(n) >= 100 ? Math.round(n) : -110;
}

function formatUsd(amount: number): string {
  return amount.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

const STAKE_PRESETS = [25, 50, 100, 250, 500] as const;

export function MatchupBestOddsCalculator({
  bestOdds,
  awayTeam,
  homeTeam,
  gameSlug,
  activePartnerBooks = [],
}: MatchupBestOddsCalculatorProps): JSX.Element {
  const bookSlug = bestOdds.bookmaker.toLowerCase().replace(/[^a-z0-9]/g, "") || "draftkings";
  const partnerMatch = activePartnerBooks.find((b) => b.slug === bookSlug);
  const isPartnerActive = partnerMatch?.isPartnerActive ?? false;
  const partnerCode = partnerMatch?.partnerCode ?? null;
  const bonusText = partnerMatch?.bonusSummary ?? null;

  const selections: readonly MarketSelection[] = useMemo(
    () => [
      {
        id: "spread-away",
        marketType: "Spread",
        selectionLabel: `${awayTeam} ${bestOdds.spread.awayLine}`,
        americanPrice: parseAmericanPrice(bestOdds.spread.awayOdds),
        bookName: bestOdds.spread.bookmaker,
        bookSlug,
      },
      {
        id: "spread-home",
        marketType: "Spread",
        selectionLabel: `${homeTeam} ${bestOdds.spread.homeLine}`,
        americanPrice: parseAmericanPrice(bestOdds.spread.homeOdds),
        bookName: bestOdds.spread.bookmaker,
        bookSlug,
      },
      {
        id: "total-over",
        marketType: "Total",
        selectionLabel: `Over ${bestOdds.total.line}`,
        americanPrice: parseAmericanPrice(bestOdds.total.overOdds),
        bookName: bestOdds.total.bookmaker,
        bookSlug,
      },
      {
        id: "total-under",
        marketType: "Total",
        selectionLabel: `Under ${bestOdds.total.line}`,
        americanPrice: parseAmericanPrice(bestOdds.total.underOdds),
        bookName: bestOdds.total.bookmaker,
        bookSlug,
      },
      {
        id: "ml-away",
        marketType: "Moneyline",
        selectionLabel: `${awayTeam} Moneyline`,
        americanPrice: parseAmericanPrice(bestOdds.moneyline.awayOdds),
        bookName: bestOdds.moneyline.bookmaker,
        bookSlug,
      },
      {
        id: "ml-home",
        marketType: "Moneyline",
        selectionLabel: `${homeTeam} Moneyline`,
        americanPrice: parseAmericanPrice(bestOdds.moneyline.homeOdds),
        bookName: bestOdds.moneyline.bookmaker,
        bookSlug,
      },
      {
        id: "tt-away-over",
        marketType: "Team Total",
        selectionLabel: `${awayTeam} Team Total Over ${bestOdds.teamTotals.awayLine}`,
        americanPrice: parseAmericanPrice(bestOdds.teamTotals.awayOverOdds),
        bookName: bestOdds.teamTotals.bookmaker,
        bookSlug,
      },
      {
        id: "tt-home-over",
        marketType: "Team Total",
        selectionLabel: `${homeTeam} Team Total Over ${bestOdds.teamTotals.homeLine}`,
        americanPrice: parseAmericanPrice(bestOdds.teamTotals.homeOverOdds),
        bookName: bestOdds.teamTotals.bookmaker,
        bookSlug,
      },
    ],
    [awayTeam, homeTeam, bestOdds, bookSlug],
  );

  const [selectedId, setSelectedId] = useState<string>("spread-away");
  const [stakeInput, setStakeInput] = useState<string>("100");

  const activeSelection = selections.find((s) => s.id === selectedId) ?? selections[0]!;
  const stake = Math.max(0, Number(stakeInput) || 0);
  const decimal = americanToDecimal(activeSelection.americanPrice) ?? 1.9091;
  const totalPayout = stake * decimal;
  const netProfit = totalPayout - stake;

  return (
    <section
      id="odds"
      aria-labelledby="best-odds-heading"
      className="rounded-xl border border-mineral bg-eclipse p-6 space-y-6 scroll-mt-24"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2 border-b border-mineral pb-4">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.2em] text-plasma">
            US Market Lines &amp; Payout Calculator
          </p>
          <h2
            id="best-odds-heading"
            className="mt-1 font-display text-2xl uppercase tracking-tight text-ion-white"
          >
            Best Odds &amp; Winnings Calculator
          </h2>
        </div>
        <span className="font-mono text-xs text-ion-2">
          Source: {bestOdds.bookmaker} · Open Total {bestOdds.total.openLine}
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {/* Spread & Moneyline */}
        <div className="space-y-3 rounded-lg border border-mineral bg-carbon/60 p-4">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Spread &amp; Moneyline
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {selections.slice(0, 2).map((sel) => (
              <AffiliateOddsButton
                key={sel.id}
                bookSlug={sel.bookSlug}
                bookName={sel.selectionLabel}
                label={sel.americanPrice > 0 ? `+${sel.americanPrice}` : `${sel.americanPrice}`}
                marketType={sel.marketType}
                isSelected={sel.id === activeSelection.id}
                onSelect={() => setSelectedId(sel.id)}
                isPartnerActive={isPartnerActive}
                partnerCode={partnerCode}
                bonusText={bonusText}
                gameSlug={gameSlug}
              />
            ))}
            {selections.slice(4, 6).map((sel) => (
              <AffiliateOddsButton
                key={sel.id}
                bookSlug={sel.bookSlug}
                bookName={sel.selectionLabel}
                label={sel.americanPrice > 0 ? `+${sel.americanPrice}` : `${sel.americanPrice}`}
                marketType={sel.marketType}
                isSelected={sel.id === activeSelection.id}
                onSelect={() => setSelectedId(sel.id)}
                isPartnerActive={isPartnerActive}
                partnerCode={partnerCode}
                bonusText={bonusText}
                gameSlug={gameSlug}
              />
            ))}
          </div>
        </div>

        {/* Game Total & Implied Team Totals */}
        <div className="space-y-3 rounded-lg border border-mineral bg-carbon/60 p-4">
          <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Game Total &amp; Implied Team Totals
          </p>
          <div className="grid gap-2 sm:grid-cols-2">
            {selections.slice(2, 4).map((sel) => (
              <AffiliateOddsButton
                key={sel.id}
                bookSlug={sel.bookSlug}
                bookName={sel.selectionLabel}
                label={sel.americanPrice > 0 ? `+${sel.americanPrice}` : `${sel.americanPrice}`}
                marketType={sel.marketType}
                isSelected={sel.id === activeSelection.id}
                onSelect={() => setSelectedId(sel.id)}
                isPartnerActive={isPartnerActive}
                partnerCode={partnerCode}
                bonusText={bonusText}
                gameSlug={gameSlug}
              />
            ))}
            {selections.slice(6, 8).map((sel) => (
              <AffiliateOddsButton
                key={sel.id}
                bookSlug={sel.bookSlug}
                bookName={sel.selectionLabel}
                label={sel.americanPrice > 0 ? `+${sel.americanPrice}` : `${sel.americanPrice}`}
                marketType={sel.marketType}
                isSelected={sel.id === activeSelection.id}
                onSelect={() => setSelectedId(sel.id)}
                isPartnerActive={isPartnerActive}
                partnerCode={partnerCode}
                bonusText={bonusText}
                gameSlug={gameSlug}
              />
            ))}
          </div>
        </div>
      </div>

      {/* Live Winnings Calculator */}
      <div
        className="rounded-lg border border-plasma/40 bg-carbon/80 p-5"
        data-testid="winnings-calculator"
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-[10px] uppercase tracking-[0.18em] text-plasma">
              Selected Market ({activeSelection.marketType})
            </p>
            <p className="mt-1 font-display text-xl uppercase text-ion-white">
              {activeSelection.selectionLabel}{" "}
              <span className="font-mono text-base text-verify">
                ({activeSelection.americanPrice > 0 ? `+${activeSelection.americanPrice}` : activeSelection.americanPrice})
              </span>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <label htmlFor="winnings-stake-input" className="font-mono text-xs text-ion-2">
              Stake ($)
            </label>
            <input
              id="winnings-stake-input"
              type="number"
              min={0}
              step={10}
              value={stakeInput}
              onChange={(e) => setStakeInput(e.target.value)}
              className="w-28 rounded border border-mineral bg-eclipse px-3 py-1.5 font-mono text-sm tabular-nums text-ion-white focus:border-plasma focus:outline-none"
            />
            {STAKE_PRESETS.map((preset) => (
              <button
                key={preset}
                type="button"
                onClick={() => setStakeInput(String(preset))}
                className="rounded border border-mineral bg-eclipse px-2.5 py-1.5 font-mono text-xs text-ion-1 hover:border-plasma hover:text-ion-white"
              >
                ${preset}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-3 border-t border-mineral pt-4 font-mono">
          <div>
            <div className="text-[10px] uppercase text-ion-2">Decimal Multiplier</div>
            <div className="mt-1 text-lg font-semibold tabular-nums text-ion-white">
              {decimal.toFixed(3)}x
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase text-ion-2">Net Profit</div>
            <div
              className="mt-1 text-lg font-semibold tabular-nums text-verify"
              data-testid="calculator-net-profit"
            >
              {formatUsd(netProfit)}
            </div>
          </div>
          <div>
            <div className="text-[10px] uppercase text-ion-2">Total Payout</div>
            <div
              className="mt-1 text-lg font-semibold tabular-nums text-ion-white"
              data-testid="calculator-total-payout"
            >
              {formatUsd(totalPayout)}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
