"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import type { Week13XrayGame } from "@/lib/matchups/week13-xray-snapshot";

type SortMode = "chaos" | "luck" | "rungap" | "total";

export interface Week13XrayLabProps {
  readonly games: readonly Week13XrayGame[];
}

function formatSigned(val: number): string {
  return val > 0 ? `+${val.toFixed(1)}` : val.toFixed(1);
}

function chaosTone(score: number): string {
  if (score >= 65) return "border-plasma/50 bg-plasma/15 text-plasma";
  if (score >= 45) return "border-caution/50 bg-caution/10 text-caution";
  return "border-verify/40 bg-verify/10 text-verify";
}

function sortXrayGames(
  games: readonly Week13XrayGame[],
  mode: SortMode,
): Week13XrayGame[] {
  const list = [...games];
  if (mode === "luck") {
    return list.sort((a, b) => b.turnoverLuck.maxGap - a.turnoverLuck.maxGap);
  }
  if (mode === "rungap") {
    return list.sort((a, b) => b.runGapEdge.rankGap - a.runGapEdge.rankGap);
  }
  if (mode === "total") {
    return list.sort((a, b) => b.projTotal - a.projTotal);
  }
  return list.sort((a, b) => b.chaosScore - a.chaosScore);
}

export function Week13XrayLab({ games }: Week13XrayLabProps): JSX.Element | null {
  const [sortMode, setSortMode] = useState<SortMode>("chaos");
  const sortedGames = useMemo(
    () => sortXrayGames(games, sortMode),
    [games, sortMode],
  );
  const [selectedId, setSelectedId] = useState<string>(
    sortedGames[0]?.gameId ?? games[0]?.gameId ?? "",
  );
  const [copiedId, setCopiedId] = useState<string | null>(null);

  if (games.length === 0) {
    return null;
  }

  const selected =
    games.find((g) => g.gameId === selectedId) ?? sortedGames[0] ?? games[0];
  if (!selected) {
    return null;
  }

  const handleCopyShare = (): void => {
    if (!selected) return;
    if (
      typeof navigator !== "undefined" &&
      navigator.clipboard &&
      typeof navigator.clipboard.writeText === "function"
    ) {
      void navigator.clipboard.writeText(selected.shareCardText);
    }
    setCopiedId(selected.gameId);
  };

  return (
    <section
      className="surface-card border-plasma/30 p-6 sm:p-8"
      data-testid="week13-xray-lab"
      aria-labelledby="week13-xray-heading"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-4 border-b border-mineral pb-5">
        <div>
          <p className="font-mono text-[10px] uppercase tracking-[0.22em] text-plasma">
            Week 13 Interactive Matchup X-Ray &amp; Edge Lab | Public Preview
          </p>
          <h2
            id="week13-xray-heading"
            className="mt-2 font-display text-3xl uppercase tracking-tight text-ion-white sm:text-4xl"
          >
            5 Hidden Edges Sportsbook Apps Do Not Show
          </h2>
          <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-1">
            Compare all 14 Week 13 NFL matchups across Late-Game Surprise Risk
            (0-100), Weakest Run-Defense Gaps, Almost-Intercepted Throws vs
            Actual INTs, and Final-2-Min Coach Clock IQ. Official paid plays
            and props stay sealed inside Member Packages.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          {(
            [
              ["chaos", "Highest Surprise Risk"],
              ["luck", "Biggest Turnover Luck Gap"],
              ["rungap", "Sharpest Run-Gap Mismatch"],
              ["total", "Highest Projected Total"],
            ] as const
          ).map(([mode, label]) => (
            <button
              key={mode}
              type="button"
              onClick={() => setSortMode(mode)}
              className={`rounded border px-3 py-1.5 font-mono text-[11px] uppercase tracking-[0.12em] transition-colors ${
                sortMode === mode
                  ? "border-plasma bg-plasma/20 text-ion-white"
                  : "border-mineral bg-eclipse text-ion-2 hover:text-ion-white"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* 14-Game Quick Grid */}
      <div className="mt-5 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-7">
        {sortedGames.map((g) => {
          const isSelected = g.gameId === selected.gameId;
          return (
            <button
              key={g.gameId}
              type="button"
              onClick={() => {
                setSelectedId(g.gameId);
                setCopiedId(null);
              }}
              data-testid={`xray-select-${g.gameId}`}
              className={`rounded border p-3 text-left transition-colors ${
                isSelected
                  ? "border-plasma bg-plasma/15"
                  : "border-mineral bg-eclipse/70 hover:border-ion-2"
              }`}
            >
              <div className="flex items-center justify-between gap-1 font-mono text-[10px]">
                <span className="font-bold text-ion-white">
                  {g.away} @ {g.home}
                </span>
                <span className={`rounded border px-1.5 py-0.5 ${chaosTone(g.chaosScore)}`}>
                  {g.chaosScore}
                </span>
              </div>
              <div className="mt-1.5 font-mono text-[11px] tabular-nums text-ion-1">
                {g.projAwayPts.toFixed(1)}-{g.projHomePts.toFixed(1)} | O/U{" "}
                {g.projTotal.toFixed(1)}
              </div>
              <div className="mt-1 truncate font-mono text-[10px] text-ion-2">
                {g.runGapEdge.attackTeam} #{g.runGapEdge.offRank} vs #
                {g.runGapEdge.defRank}
              </div>
            </button>
          );
        })}
      </div>

      {/* Selected Matchup Detailed X-Ray Card */}
      {selected ? (
        <div
          className="mt-6 rounded-xl border border-mineral bg-carbon/90 p-5 sm:p-7"
          data-testid="week13-xray-detail"
        >
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-mineral pb-5">
            <div>
              <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] uppercase tracking-[0.14em]">
                <span className="text-plasma">{selected.archetype}</span>
                <span className="text-ion-2">|</span>
                <span className="text-ion-2">{selected.tempoLabel}</span>
                <span className="text-ion-2">|</span>
                <span
                  className={`rounded border px-2 py-0.5 ${chaosTone(selected.chaosScore)}`}
                >
                  Surprise Risk: {selected.chaosScore}/100 ({selected.chaosLabel})
                </span>
              </div>
              <h3 className="mt-2 font-display text-3xl uppercase tracking-tight text-ion-white">
                {selected.awayName} @ {selected.homeName}
              </h3>
              <p className="mt-1 font-mono text-xs text-ion-2">
                {selected.dateLine}
              </p>
            </div>

            <div className="rounded border border-mineral bg-eclipse px-4 py-3 text-right">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                Model Environment Projection (Not a Paid Pick)
              </div>
              <div className="mt-1 font-display text-2xl tabular-nums text-ion-white">
                {selected.away} {selected.projAwayPts.toFixed(1)} -{" "}
                {selected.home} {selected.projHomePts.toFixed(1)}
              </div>
              <div className="mt-1 font-mono text-xs text-orbital-cyan">
                Proj Home Margin Spread: {formatSigned(selected.projHomeSpread)}{" "}
                | Proj Total: {selected.projTotal.toFixed(1)}
              </div>
            </div>
          </div>

          {/* Ratings vs NFL Average (50 = Average) */}
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <div className="rounded border border-mineral bg-eclipse/50 p-4">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                Team Ratings vs NFL Avg (50 = Avg, 75+ = Playoff, 85+ = Top-5)
              </div>
              <div className="mt-3 space-y-2 font-mono text-xs">
                <div className="flex justify-between">
                  <span className="text-ion-1">{selected.away} Offense / Defense</span>
                  <span className="font-semibold text-ion-white">
                    {selected.awayOffGrade}/100 &middot; {selected.awayDefGrade}/100
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-ion-1">{selected.home} Offense / Defense</span>
                  <span className="font-semibold text-ion-white">
                    {selected.homeOffGrade}/100 &middot; {selected.homeDefGrade}/100
                  </span>
                </div>
                <div className="flex justify-between pt-1 text-ion-2">
                  <span>Healthy Roster Active Value</span>
                  <span className="text-verify">
                    {selected.away} {selected.environment.awayHealthyPct}% &middot;{" "}
                    {selected.home} {selected.environment.homeHealthyPct}%
                  </span>
                </div>
              </div>
            </div>

            <div className="rounded border border-mineral bg-eclipse/50 p-4">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                Beyond the Spread &amp; Cashout Strategy
              </div>
              <div className="mt-2 font-display text-lg uppercase text-verify">
                {selected.recommendedMarketAngle}
              </div>
              <p className="mt-2 text-xs leading-relaxed text-ion-1">
                {selected.cashoutGuidance}
              </p>
              <p className="mt-2 font-mono text-[11px] text-ion-2">
                Venue: {selected.environment.crowdStadium} |{" "}
                {selected.environment.roofLabel} |{" "}
                {selected.environment.windMph} mph wind &middot;{" "}
                {selected.environment.crowdLabel}
              </p>
            </div>
          </div>

          {/* Hidden Edge Breakdown Grid */}
          <div className="mt-4 grid gap-4 md:grid-cols-3">
            <div className="rounded border border-mineral bg-eclipse/40 p-4">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-plasma">
                1. Sharpest Run-Defense Gap
              </div>
              <p className="mt-2 text-sm font-semibold text-ion-white">
                {selected.runGapEdge.headline}
              </p>
              <p className="mt-1 font-mono text-[11px] text-ion-2">
                Mismatch gap: +{selected.runGapEdge.rankGap} rank spots
              </p>
            </div>

            <div className="rounded border border-mineral bg-eclipse/40 p-4">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-caution">
                2. Turnover Luck Gap
              </div>
              <p className="mt-2 text-sm font-semibold text-ion-white">
                {selected.turnoverLuck.headline}
              </p>
              <p className="mt-1 font-mono text-[11px] text-ion-2">
                Biggest hidden INT variance: {selected.turnoverLuck.maxGap}{" "}
                throws
              </p>
            </div>

            <div className="rounded border border-mineral bg-eclipse/40 p-4">
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-orbital-cyan">
                3. Final-2-Min Coach Clock IQ
              </div>
              <p className="mt-2 text-sm font-semibold text-ion-white">
                {selected.clockEdge.headline}
              </p>
              <p className="mt-1 font-mono text-[11px] text-ion-2">
                50 = NFL average two-minute efficiency
              </p>
            </div>
          </div>

          {/* 60-Second Bullets & Flip Triggers */}
          <div className="mt-5 grid gap-4 md:grid-cols-2">
            <div>
              <h4 className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
                60-Second Matchup Story
              </h4>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-ion-1">
                {selected.storyBullets.map((b) => (
                  <li key={b}>- {b}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="font-mono text-[11px] uppercase tracking-[0.16em] text-ion-2">
                What Flips This Game
              </h4>
              <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-ion-1">
                {selected.flipTriggers.map((t) => (
                  <li key={t}>- {t}</li>
                ))}
              </ul>
            </div>
          </div>

          {/* Viral Share + Immediate Pack Conversion Bar */}
          <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-mineral pt-5">
            <div className="flex flex-wrap items-center gap-3">
              <Link href="/packages" className="btn btn-primary">
                Unlock Official Week 13 Plays &amp; Props
              </Link>
              <Link href="/record" className="btn btn-ghost">
                Check Pre-Kickoff Verified Record
              </Link>
            </div>
            <button
              type="button"
              onClick={handleCopyShare}
              data-testid="copy-xray-share-btn"
              className="rounded border border-orbital-cyan/50 bg-eclipse px-4 py-2 font-mono text-xs uppercase tracking-[0.12em] text-orbital-cyan transition-colors hover:bg-orbital-cyan hover:text-carbon"
            >
              {copiedId === selected.gameId
                ? "Copied X Scouting Card!"
                : "Copy 1-Click X Scouting Card"}
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}
