import {
  currentEngineShowcase,
  formatMarketLabel,
  formatReplayRate,
  formatSignedUnits,
} from "@/lib/ledger/current-engine-showcase-view";
import { ACTIVE_SLATE_META } from "@/lib/packages/current-slate-meta";
import { getSportBadgeClass } from "@/lib/ui/sport-colors";

export function CurrentEngineWalkForwardShowcase(): JSX.Element {
  const s = currentEngineShowcase;
  const rc = s.replay_comparison;
  const before = rc.before_legacy_unfiltered;
  const after = rc.after_current_process_all;
  const core = rc.after_current_process_core_games;
  const gameAndHalf = rc.after_current_process_game_and_half_lines;
  const stage5 = rc.after_current_process_stage5_card;
  const props = rc.after_current_process_props;
  const oos = s.oos_benchmarks;
  const topConv = oos.nfl_10season_top_conviction;
  const gateAudit = oos.legacy_release_gate_audit;

  const weekEntries = Object.entries(rc.by_week).sort(
    ([a], [b]) => Number(a.replace(/^W/i, "")) - Number(b.replace(/^W/i, "")),
  );
  const marketEntries = Object.entries(rc.by_market_family).filter(
    ([, stats]) => stats.total >= 4,
  );

  const sportProofCards = [
    {
      sport: oos.nfl_games.sport,
      title: "NFL Full-Game Sides",
      scope: "Weeks 4-11 tested",
      primaryStat: formatReplayRate(oos.nfl_games.accuracy_pct),
      line1: `${oos.nfl_games.wins}-${oos.nfl_games.losses} across ${oos.nfl_games.evaluated.toLocaleString("en-US")} games`,
      line2: `Avg probability gap ${oos.nfl_games.calibration_error_pct.toFixed(1)}%`,
    },
    {
      sport: oos.nfl_props.sport,
      title: "NFL Player Props",
      scope: "9 prop markets",
      primaryStat: formatReplayRate(oos.nfl_props.accuracy_pct),
      line1: `${oos.nfl_props.evaluated.toLocaleString("en-US")} props · ${oos.nfl_props.calibration_error_pct.toFixed(1)}% gap`,
      line2: `${oos.nfl_hurdle_props.evaluated_legs.toLocaleString("en-US")} multi-season legs · ${oos.nfl_hurdle_props.calibration_error_pct.toFixed(2)}% gap`,
    },
    {
      sport: oos.cfb_games.sport,
      title: "College Football FBS",
      scope: "10-week FBS",
      primaryStat: formatReplayRate(oos.cfb_games.accuracy_pct),
      line1: `${oos.cfb_games.evaluated.toLocaleString("en-US")} FBS games across 10 weeks`,
      line2: `Avg probability gap ${oos.cfb_games.calibration_error_pct.toFixed(1)}%`,
    },
    {
      sport: oos.nba_games_and_props.sport,
      title: "NBA Games & Props",
      scope: "Multi-season",
      primaryStat: formatReplayRate(oos.nba_games_and_props.game_accuracy_pct),
      line1: `${oos.nba_games_and_props.evaluated_games.toLocaleString("en-US")} games (${oos.nba_games_and_props.game_calibration_error_pct.toFixed(2)}% gap)`,
      line2: `${formatReplayRate(oos.nba_games_and_props.prop_accuracy_pct)} · ${oos.nba_games_and_props.evaluated_props.toLocaleString("en-US")} props (${oos.nba_games_and_props.prop_calibration_error_pct.toFixed(2)}%)`,
    },
    {
      sport: oos.nhl_games.sport,
      title: "NHL Full-Game Sides",
      scope: "Multi-season",
      primaryStat: formatReplayRate(oos.nhl_games.winner_accuracy_pct),
      line1: `${oos.nhl_games.evaluated.toLocaleString("en-US")} tested games (${formatReplayRate(oos.nhl_games.accuracy_pct)} priced)`,
      line2: `Avg probability gap ${oos.nhl_games.calibration_error_pct.toFixed(2)}%`,
    },
  ];

  return (
    <section
      className="mt-10 scroll-mt-32 surface-card border-caution/30 p-6 sm:p-8"
      data-testid="current-engine-walkforward-showcase"
      aria-labelledby="current-engine-showcase-heading"
    >
      {/* Header + Honest Scope Tag (caution/signal FIELD palette so Live verify mint stays separate) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="inline-flex items-center rounded-full border border-caution/45 bg-caution/10 px-3.5 py-1 font-mono text-[13px] font-semibold text-caution">
          Non-Live Pre-Kickoff Replay
        </span>
        <span className="font-mono text-[13px] tabular-nums text-ion-1">
          {oos.total_oos_evaluations.toLocaleString("en-US")}+ walk-forward evaluations ·{" "}
          {s.recovery_summary.deduplicated_recovered_total.toLocaleString("en-US")} recovered plays audited
        </span>
      </div>

      <h2
        id="current-engine-showcase-heading"
        className="mt-4 font-display text-2xl uppercase tracking-tight text-ion-white sm:text-3xl"
      >
        Upgraded Engine Replay &amp; Multi-Sport Proof
      </h2>
      <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-1">
        {s.disclosure_banner}
      </p>

      {/* Lead Selective Edge Row */}
      <div className="mt-6 grid gap-4 lg:grid-cols-3" data-testid="selective-proof-lead-row">
        <div className="rounded-xl border border-signal/45 bg-titanium/75 p-5">
          <div className="text-[13px] font-semibold text-signal-soft">
            Core game lines (spreads, totals &amp; moneylines)
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="font-display text-3xl tabular-nums text-signal-soft">{core.wlp}</span>
            <span className="font-mono text-base font-semibold tabular-nums text-signal-soft">
              {formatReplayRate(core.hit_rate_pct)}
            </span>
            <span className="font-mono text-sm tabular-nums text-ion-1">
              {formatSignedUnits(core.flat_1u_units)} flat
            </span>
          </div>
          <p className="mt-2 text-[13px] leading-relaxed text-ion-1">
            {core.total.toLocaleString("en-US")} pre-kickoff core releases after screening out 1Q
            clutter and sub-50% longshots.
          </p>
        </div>

        <div className="rounded-xl border border-signal/45 bg-titanium/75 p-5">
          <div className="text-[13px] font-semibold text-signal-soft">
            Selective weekly cap (max 8/wk, 1/game)
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="font-display text-3xl tabular-nums text-signal-soft">{stage5.wlp}</span>
            <span className="font-mono text-base font-semibold tabular-nums text-signal-soft">
              {formatReplayRate(stage5.hit_rate_pct)}
            </span>
            <span className="font-mono text-sm tabular-nums text-ion-1">
              {formatSignedUnits(stage5.flat_1u_units)} ({formatSignedUnits(stage5.scaled_units)} sized)
            </span>
          </div>
          <p className="mt-2 text-[13px] leading-relaxed text-ion-1">
            Top {stage5.total.toLocaleString("en-US")} pre-kickoff edges under our max-8/week,
            1/game volume cap, prioritizing core game spots first.
          </p>
        </div>

        <div className="rounded-xl border border-caution/45 bg-titanium/75 p-5">
          <div className="text-[13px] font-semibold text-caution">
            NFL 10-season top 5% conviction
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="font-display text-3xl tabular-nums text-caution">
              {formatReplayRate(topConv.top_5pct_accuracy_pct)}
            </span>
            <span className="font-mono text-sm font-semibold tabular-nums text-ion-white">
              top {topConv.top_5pct_evaluated} of {topConv.evaluated_games.toLocaleString("en-US")} games
            </span>
          </div>
          <p className="mt-2 text-[13px] leading-relaxed text-ion-1">
            10-season NFL historical backtest across {topConv.seasons_span.replace("_", " ")} with
            zero sportsbook market lines used as inputs.
          </p>
        </div>
      </div>

      {/* Zone A: 5-Sport Walk-Forward Proof Strip */}
      <div
        className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-5"
        data-testid="multisport-oos-proof-strip"
      >
        {sportProofCards.map((card) => (
          <div
            key={card.title}
            className="flex flex-col justify-between rounded-xl border border-mineral bg-titanium/60 p-5"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`inline-flex shrink-0 items-center rounded-full border px-2.5 py-0.5 font-mono text-[13px] font-semibold ${getSportBadgeClass(card.sport)}`}
                >
                  {card.sport}
                </span>
                <span className="whitespace-nowrap text-[13px] text-ion-2">{card.scope}</span>
              </div>
              <h3 className="mt-3 font-sans text-sm font-semibold tracking-normal text-ion-white">
                {card.title}
              </h3>
              <div className="mt-2 font-display text-3xl tabular-nums tracking-tight text-signal-soft">
                {card.primaryStat}
              </div>
            </div>
            <div className="mt-3 space-y-1 border-t border-mineral pt-3 text-[13px] tabular-nums text-ion-1">
              <div>{card.line1}</div>
              <div className="text-signal-soft">{card.line2}</div>
            </div>
          </div>
        ))}
      </div>

      {/* Zone B: Legacy Unfiltered Process vs Today's Upgraded Process */}
      <div className="mt-8 grid gap-4 lg:grid-cols-2" data-testid="replay-before-after-grid">
        <div className="rounded-xl border border-mineral bg-titanium/55 p-5 sm:p-6">
          <div className="text-[13px] font-semibold text-ion-2">
            Legacy unfiltered process (before)
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span className="font-display text-3xl tabular-nums text-ion-white">
              {before.wlp}
            </span>
            <span className="font-mono text-base font-semibold tabular-nums text-ion-1">
              {formatSignedUnits(before.flat_1u_units)} flat
            </span>
          </div>
          <p className="mt-2 text-[13px] leading-relaxed text-ion-1">
            All {before.total.toLocaleString("en-US")} recovered plays across NFL Weeks 6-13 before
            current price bounds, market exclusions, and confidence checks ({formatReplayRate(before.hit_rate_pct)} decided).
          </p>
        </div>

        <div className="rounded-xl border border-signal/45 bg-titanium/70 p-5 sm:p-6">
          <div className="text-[13px] font-semibold text-signal-soft">
            Today&apos;s upgraded process (pre-kickoff replay)
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-4 gap-y-1">
            <span className="font-display text-3xl tabular-nums text-signal-soft">
              {after.wlp}
            </span>
            <span className="font-mono text-base font-semibold tabular-nums text-signal-soft">
              {formatSignedUnits(after.flat_1u_units)} flat
            </span>
            <span className="font-mono text-sm tabular-nums text-ion-1">
              ({formatSignedUnits(after.scaled_units)} sized)
            </span>
          </div>
          <p className="mt-2 text-[13px] leading-relaxed text-ion-1">
            {after.total.toLocaleString("en-US")} approved plays at {formatReplayRate(after.hit_rate_pct)} while
            filtering out {rc.blocked_losses_count.toLocaleString("en-US")} historical losses using pre-game rules only.
          </p>
        </div>
      </div>

      {/* Game/Half Lines vs Approved Player Props */}
      <div className="mt-4 grid gap-4 sm:grid-cols-2" data-testid="replay-core-vs-props-grid">
        <div className="rounded-xl border border-mineral bg-titanium/55 p-5">
          <div className="text-[13px] font-semibold text-ion-1">
            Game, first-half &amp; team total lines
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="font-display text-2xl tabular-nums text-signal-soft">
              {gameAndHalf.wlp}
            </span>
            <span className="font-mono text-sm font-semibold tabular-nums text-signal-soft">
              {formatReplayRate(gameAndHalf.hit_rate_pct)}
            </span>
            <span className="font-mono text-sm tabular-nums text-ion-1">
              {formatSignedUnits(gameAndHalf.flat_1u_units)}
            </span>
          </div>
          <p className="mt-1.5 text-[13px] text-ion-2">
            {gameAndHalf.total.toLocaleString("en-US")} core spreads, totals, moneylines, 1H, and team
            totals (core full-game lines alone: {core.wlp} at {formatReplayRate(core.hit_rate_pct)}).
          </p>
        </div>

        <div className="rounded-xl border border-mineral bg-titanium/55 p-5">
          <div className="text-[13px] font-semibold text-ion-1">
            Approved player props
          </div>
          <div className="mt-2 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span className="font-display text-2xl tabular-nums text-ion-white">{props.wlp}</span>
            <span className="font-mono text-sm font-semibold tabular-nums text-signal-soft">
              {formatReplayRate(props.hit_rate_pct)}
            </span>
            <span className="font-mono text-sm tabular-nums text-ion-1">
              {formatSignedUnits(props.flat_1u_units)}
            </span>
          </div>
          <p className="mt-1.5 text-[13px] text-ion-2">
            {props.total.toLocaleString("en-US")} approved player props filtered by price bounds,
            exclusions, 50/100 floor, and recorded snap checks.
          </p>
        </div>
      </div>

      {/* Recalibrated Conviction Ladder -- Bars directly encode hit rate with aligned columns */}
      <div className="mt-8" data-testid="recalibrated-conviction-ladder">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="font-sans text-base font-semibold tracking-normal text-ion-white">
            Recalibrated Conviction Ladder
          </h3>
          <span className="text-[13px] text-ion-2">
            Bar width shows tier hit rate · prior completed weeks only
          </span>
        </div>

        <div className="mt-3 divide-y divide-mineral/70 rounded-xl border border-mineral bg-titanium/45">
          {rc.by_calibrated_tier.map((tier) => {
            const hitWidthPct = Math.max(6, Math.min(100, Math.round(tier.hit_rate_pct ?? 0)));
            return (
              <div
                key={tier.tier}
                className="grid grid-cols-3 items-center gap-x-3 gap-y-2 px-4 py-3 sm:grid-cols-[128px_84px_1fr_92px_60px_84px]"
              >
                <div className="col-span-2 font-mono text-[13px] font-semibold text-ion-white sm:col-span-1">
                  {tier.tier}
                </div>
                <div className="col-span-1 text-right font-mono text-[13px] tabular-nums text-ion-2 sm:text-left">
                  {tier.total} plays
                </div>
                <div className="col-span-3 w-full sm:col-span-1" aria-hidden="true">
                  <div className="h-3 overflow-hidden rounded-full border border-mineral bg-eclipse">
                    <div
                      className="h-full rounded-full bg-signal/75"
                      style={{ width: `${hitWidthPct}%` }}
                    />
                  </div>
                </div>
                <div className="col-span-1 font-mono text-[13px] tabular-nums text-ion-1 sm:text-right">
                  {tier.wlp}
                </div>
                <div className="col-span-1 text-center font-mono text-[13px] font-semibold tabular-nums text-signal-soft sm:text-right">
                  {formatReplayRate(tier.hit_rate_pct)}
                </div>
                <div
                  className={`col-span-1 text-right font-mono text-[13px] font-semibold tabular-nums ${
                    tier.flat_1u_units >= 0 ? "text-signal-soft" : "text-alert"
                  }`}
                >
                  {formatSignedUnits(tier.flat_1u_units)}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Direct Pay & Play Week 13 Action Band */}
      <div
        className="mt-8 rounded-xl border border-mineral bg-obsidian/70 p-5 sm:p-6"
        data-testid="showcase-pay-and-play-cta"
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="max-w-xl">
            <div className="font-mono text-[13px] font-semibold text-caution">
              {ACTIVE_SLATE_META.slateLabel} Live Now · Immediate Tool Access
            </div>
            <p className="mt-1 text-sm leading-relaxed text-ion-1">
              Get immediate access to Live Price Gaps (/ev), all live DraftKings DFS slates,
              and automatic {ACTIVE_SLATE_META.slateLabel} drops. Use code{" "}
              <strong className="text-ion-white">SHARP20</strong>{" "}
              for 20% off your first payment.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <a
              href="/api/packages/checkout?packageSlug=season-membership&plan=founding-monthly"
              className="inline-flex min-h-[48px] items-center justify-center rounded-lg bg-plasma px-5 py-3 text-sm font-semibold text-plasma-ink transition hover:bg-plasma-glow"
            >
              Start GSE Pro Founding ($39/mo) -&gt;
            </a>
            <a
              href="/api/packages/checkout?packageSlug=season-membership&plan=rest-of-season"
              className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-eclipse px-5 py-3 text-sm font-semibold text-ion-white transition hover:border-signal"
            >
              $149 Rest-of-Season + Playoffs -&gt;
            </a>
            <a
              href="https://whop.com/checkout/plan_vrJX4trKVp9Qs"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex min-h-[48px] items-center justify-center rounded-lg border border-mineral bg-obsidian px-5 py-3 text-sm font-semibold text-ion-1 transition hover:border-caution hover:text-caution"
            >
              $0 Free War Room -&gt;
            </a>
          </div>
        </div>
      </div>

      {/* Zone C: Collapsed Week & Market Audit Drawer */}
      <details
        className="group mt-8 rounded-xl border border-mineral bg-titanium/45 px-4 py-2"
        data-testid="replay-breakdown-drawer"
      >
        <summary className="flex min-h-[48px] cursor-pointer list-none items-center justify-between gap-3 rounded font-mono text-[13px] font-semibold uppercase tracking-[0.08em] text-ion-1 hover:text-signal-soft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal [&::-webkit-details-marker]:hidden">
          <span>Inspect Week-by-Week &amp; Market Replay Breakdown</span>
          <span className="shrink-0 whitespace-nowrap rounded border border-mineral bg-eclipse px-3 py-1 text-[13px] font-normal normal-case tracking-normal text-ion-1">
            <span className="group-open:hidden">Show details</span>
            <span className="hidden group-open:inline">Hide details</span>
          </span>
        </summary>

        <div className="mt-4 space-y-6 border-t border-mineral pt-4 text-[13px]">
          {/* Week-by-week table */}
          <div>
            <h4 className="font-sans text-sm font-semibold tracking-normal text-ion-white">
              NFL recovered weeks (legacy vs upgraded)
            </h4>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[540px] border-collapse text-left tabular-nums">
                <caption className="sr-only">
                  Week-by-week NFL comparison between legacy unfiltered plays and upgraded pre-kickoff replay selections
                </caption>
                <thead>
                  <tr className="border-b border-mineral text-ion-2">
                    <th scope="col" className="py-2 pr-4 font-medium">Week</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Legacy W-L-P</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Upgraded W-L-P</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Upgraded flat</th>
                    <th scope="col" className="py-2 font-medium">Core game lines</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-mineral/60 text-ion-1">
                  {weekEntries.map(([wk, row]) => (
                    <tr key={wk}>
                      <td className="py-2 pr-4 font-mono font-semibold text-ion-white">{wk}</td>
                      <td className="py-2 pr-4 font-mono">{row.legacy.wlp}</td>
                      <td className="py-2 pr-4 font-mono text-ion-white">
                        {row.current_process.wlp} ({formatReplayRate(row.current_process.hit_rate_pct)})
                      </td>
                      <td
                        className={`py-2 pr-4 font-mono ${
                          row.current_process.flat_1u_units >= 0 ? "text-signal-soft" : "text-alert"
                        }`}
                      >
                        {formatSignedUnits(row.current_process.flat_1u_units)}
                      </td>
                      <td className="py-2 font-mono text-signal-soft">
                        {row.current_core_games.wlp} ({formatSignedUnits(row.current_core_games.flat_1u_units)})
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Market-by-market table */}
          <div>
            <h4 className="font-sans text-sm font-semibold tracking-normal text-ion-white">
              Approved markets (4+ plays)
            </h4>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[480px] border-collapse text-left tabular-nums">
                <caption className="sr-only">
                  Approved replay breakdown grouped by NFL wagering market
                </caption>
                <thead>
                  <tr className="border-b border-mineral text-ion-2">
                    <th scope="col" className="py-2 pr-4 font-medium">Market</th>
                    <th scope="col" className="py-2 pr-4 font-medium">W-L-P</th>
                    <th scope="col" className="py-2 pr-4 font-medium">Hit rate</th>
                    <th scope="col" className="py-2 font-medium">Flat 1u</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-mineral/60 text-ion-1">
                  {marketEntries.map(([mkt, stats]) => (
                    <tr key={mkt}>
                      <td className="py-2 pr-4 font-medium text-ion-white">
                        {formatMarketLabel(mkt)}
                      </td>
                      <td className="py-2 pr-4 font-mono">{stats.wlp}</td>
                      <td className="py-2 pr-4 font-mono text-signal-soft">
                        {formatReplayRate(stats.hit_rate_pct)}
                      </td>
                      <td
                        className={`py-2 font-mono ${
                          stats.flat_1u_units >= 0 ? "text-signal-soft" : "text-alert"
                        }`}
                      >
                        {formatSignedUnits(stats.flat_1u_units)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Legacy gate filter study summary + multi-sport paper cards */}
          <div className="grid gap-4 border-t border-mineral pt-4 sm:grid-cols-2">
            <div>
              <h4 className="font-sans text-sm font-semibold tracking-normal text-ion-white">
                Historical filter study
              </h4>
              <p className="mt-1 leading-relaxed text-ion-1">
                Across {gateAudit.evaluated_legacy_sides.toLocaleString("en-US")} archived multi-sport sides
                ({gateAudit.legacy_wins}-{gateAudit.legacy_losses}), today&apos;s stricter screen passed{" "}
                {gateAudit.approved_by_current_gate} plays and avoided{" "}
                {gateAudit.filtered_losses.toLocaleString("en-US")} losing tickets (
                {gateAudit.avoided_loss_pct.toFixed(1)}% of losses avoided).
              </p>
            </div>
            <div>
              <h4 className="font-sans text-sm font-semibold tracking-normal text-ion-white">
                Recovered multi-sport paper slates
              </h4>
              <p className="mt-1 leading-relaxed text-ion-1">
                {s.multisport_paper_cards.quoted_wlp.wins}-
                {s.multisport_paper_cards.quoted_wlp.losses}-
                {s.multisport_paper_cards.quoted_wlp.pushes} across{" "}
                {s.multisport_paper_cards.quoted_odds_count} quoted-odds NBA card plays (
                {formatSignedUnits(s.multisport_paper_cards.flat_1u_units)} flat 1u);{" "}
                {s.multisport_paper_cards.wlp.wins}-{s.multisport_paper_cards.wlp.losses}-
                {s.multisport_paper_cards.wlp.pushes} overall across all{" "}
                {s.multisport_paper_cards.count} multi-sport cards.
              </p>
            </div>
          </div>
        </div>
      </details>
    </section>
  );
}
