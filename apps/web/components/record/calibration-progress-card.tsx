import {
  buildCumulativeUnitCurve,
  buildOfficialConfidenceTierBreakdown,
  buildRecentMarketBreakdown,
  formatReturnOnRiskedUnits,
  formatUnits,
  formatWlp,
  type VerifiedLedger,
} from "@/lib/ledger/verified-ledger-view";
import { PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS } from "@/lib/ledger/public-record";

export interface CalibrationProgressCardProps {
  readonly ledger: VerifiedLedger;
}

interface MilestoneStage {
  readonly count: number;
  readonly label: string;
}

const MILESTONE_STAGES: readonly MilestoneStage[] = [
  { count: 50, label: "50 Early Signal" },
  { count: 100, label: "100 Halfway Sample" },
  { count: 150, label: "150 Tightening Variance" },
  { count: 200, label: "200 Official Win-% Unlocked" },
];

export function CalibrationProgressCard({ ledger }: CalibrationProgressCardProps): JSX.Element {
  const gate = ledger.official.gate;
  const settled = gate.clvBackedSettled;
  const target = gate.target;
  const remaining = Math.max(0, target - settled);
  const progressPct = Math.min(100, Math.round((settled / Math.max(1, target)) * 100));

  const marketBreakdown = buildRecentMarketBreakdown(ledger);
  const tierBreakdown = buildOfficialConfidenceTierBreakdown(ledger);
  const curvePoints = buildCumulativeUnitCurve(ledger);
  const returnOnRisk = formatReturnOnRiskedUnits(ledger);

  // SVG chart coordinate calculations (pure inline SVG, zero npm chart libraries)
  const svgWidth = 640;
  const svgHeight = 190;
  const padLeft = 52;
  const padRight = 28;
  const padTop = 24;
  const padBottom = 34;
  const plotWidth = svgWidth - padLeft - padRight;
  const plotHeight = svgHeight - padTop - padBottom;

  const maxUnitVal = Math.max(
    25,
    Math.ceil(Math.max(...curvePoints.map((p) => p.cumulativeUnits), 0) / 5) * 5 + 5,
  );
  const minUnitVal = Math.min(0, Math.floor(Math.min(...curvePoints.map((p) => p.cumulativeUnits), 0)));
  const unitSpan = Math.max(1, maxUnitVal - minUnitVal);

  const coords = curvePoints.map((pt, idx) => {
    const x =
      padLeft +
      (curvePoints.length > 1 ? (idx / (curvePoints.length - 1)) * plotWidth : plotWidth / 2);
    const y = padTop + ((maxUnitVal - pt.cumulativeUnits) / unitSpan) * plotHeight;
    return { ...pt, x, y };
  });

  const polylinePoints = coords.map((c) => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const firstCoord = coords[0];
  const lastCoord = coords[coords.length - 1];
  const areaPath =
    firstCoord && lastCoord
      ? `M ${firstCoord.x.toFixed(1)} ${(padTop + plotHeight).toFixed(1)} L ${coords
          .map((c) => `${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
          .join(" L ")} L ${lastCoord.x.toFixed(1)} ${(padTop + plotHeight).toFixed(1)} Z`
      : "";

  const gridLevels = [0, Math.round(maxUnitVal * 0.5), maxUnitVal];

  return (
    <section
      className="mt-10 surface-card p-6 sm:p-8"
      data-testid="calibration-progress-card"
      aria-labelledby="calibration-200-heading"
    >
      {/* Header + 200-Bet Law Progress Counter */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-verify">
            Sample Size Discipline &middot; The {target}-Play Law
          </p>
          <h2
            id="calibration-200-heading"
            className="mt-2 font-display text-3xl uppercase tracking-tight text-ion-white"
          >
            {settled.toLocaleString("en-US")}/{target.toLocaleString("en-US")} Official Plays Settled
          </h2>
          <p className="mt-2 max-w-2xl text-sm leading-relaxed text-ion-1">
            Official published member card releases only (strictly capped at 3-8 plays per week).
            Separate from our {ledger.pipeline.wlp.settled.toLocaleString("en-US")}-play multi-sport
            model &amp; prop grading pool (
            {ledger.commitments.fullyVerified.toLocaleString("en-US")} pre-kickoff receipts).
          </p>
        </div>
        <div className="rounded-xl border border-mineral bg-obsidian/80 px-4 py-2.5 text-right">
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Unlock Countdown
          </div>
          <div className="mt-0.5 font-display text-xl tabular-nums text-ion-white">
            {remaining > 0
              ? `${remaining.toLocaleString("en-US")} plays to unlock`
              : "Threshold met"}
          </div>
        </div>
      </div>

      {/* Multi-Stage 4-Milestone Track */}
      <div className="mt-6">
        <div
          className="relative h-3 w-full overflow-hidden rounded-full border border-mineral bg-obsidian"
          role="progressbar"
          aria-valuenow={settled}
          aria-valuemin={0}
          aria-valuemax={target}
          aria-label="Progress toward 200 settled official plays"
        >
          <div
            className="h-full rounded-full bg-verify transition-all"
            style={{ width: `${progressPct}%` }}
          />
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-4">
          {MILESTONE_STAGES.map((stage) => {
            const reached = settled >= stage.count;
            const current = !reached && settled >= stage.count - 50;
            return (
              <div
                key={stage.count}
                data-testid={`milestone-${stage.count}`}
                className={`rounded-xl border p-3.5 ${
                  reached
                    ? "border-verify/50 bg-verify/10"
                    : current
                      ? "border-plasma/40 bg-obsidian/80"
                      : "border-mineral bg-obsidian/50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`font-mono text-[10px] uppercase tracking-[0.14em] ${
                      reached ? "text-verify" : current ? "text-plasma" : "text-ion-2"
                    }`}
                  >
                    {reached ? "Reached" : current ? "In Progress" : "Upcoming"}
                  </span>
                  <span className="font-mono text-xs tabular-nums text-ion-2">
                    {Math.min(settled, stage.count)}/{stage.count}
                  </span>
                </div>
                <div className="mt-1.5 text-xs font-semibold text-ion-white">{stage.label}</div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Dynamic Settled Breakdown Grid */}
      <div className="mt-8 grid gap-4 sm:grid-cols-3" data-testid="settled-breakdown-grid">
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Settled W-L-P
          </div>
          <div className="mt-2 font-display text-3xl tabular-nums text-verify">
            {formatWlp(ledger.official.wlp)}
          </div>
          <p className="mt-1.5 text-xs text-ion-2">
            {ledger.official.wlp.settled.toLocaleString("en-US")} graded member plays.
          </p>
        </div>

        <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Net Units
          </div>
          <div className="mt-2 font-display text-3xl tabular-nums text-verify">
            {formatUnits(ledger.official.units.total)}
          </div>
          <p className="mt-1.5 text-xs text-ion-2">
            {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS} at flat 1u -110 across{" "}
            {ledger.official.units.coveredPicks.toLocaleString("en-US")} priced plays.
          </p>
        </div>

        <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
          <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
            Return on Risked Units
          </div>
          <div className="mt-2 font-display text-3xl tabular-nums text-ion-white">
            {returnOnRisk}
          </div>
          <p className="mt-1.5 text-xs text-ion-2">
            Net units divided by {ledger.official.units.coveredPicks.toLocaleString("en-US")}{" "}
            unit-priced plays.
          </p>
        </div>
      </div>

      {/* Market & Tier Breakdown + SVG Cumulative Unit Curve */}
      <div className="mt-6 grid gap-6 lg:grid-cols-[1fr_1.35fr]">
        <div className="space-y-4">
          <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Recent Sample by Market ({ledger.recentSettlements.rows.length.toLocaleString("en-US")}{" "}
              Graded)
            </div>
            <div className="mt-3 space-y-2.5">
              {marketBreakdown.map((row) => (
                <div
                  key={row.label}
                  className="flex items-center justify-between border-b border-mineral/60 pb-2 text-xs last:border-none last:pb-0"
                >
                  <span className="font-medium text-ion-1">{row.label}</span>
                  <span className="font-mono tabular-nums text-ion-white">
                    {row.settled > 0 ? row.wlpDisplay : "0-0-0"} ({row.settled} graded)
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
            <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
              Official Conviction Tier Counts
            </div>
            <div className="mt-3 space-y-2.5">
              {tierBreakdown.map((tier) => (
                <div
                  key={tier.label}
                  className="flex items-center justify-between border-b border-mineral/60 pb-2 text-xs last:border-none last:pb-0"
                >
                  <span className="font-medium text-ion-1">{tier.label}</span>
                  <span className="font-mono tabular-nums text-verify">
                    {tier.count.toLocaleString("en-US")} plays
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Inline SVG Cumulative Unit Curve */}
        <div className="rounded-xl border border-mineral bg-obsidian/70 p-5">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <div className="font-mono text-[10px] uppercase tracking-[0.16em] text-ion-2">
                Cumulative Unit Curve
              </div>
              <div className="mt-1 text-sm font-semibold text-ion-white">
                0.00u to {formatUnits(ledger.official.units.total)} Across{" "}
                {ledger.official.wlp.settled.toLocaleString("en-US")} Settled Plays
              </div>
            </div>
            <span className="font-mono text-[11px] text-verify">
              1u Flat -110 Benchmark: {PUBLIC_RECORD_FLAT_1U_MINUS110_UNITS}
            </span>
          </div>

          <div className="mt-4">
            <svg
              viewBox={`0 0 ${svgWidth} ${svgHeight}`}
              className="h-48 w-full"
              role="img"
              aria-label={`Cumulative unit curve rising to ${formatUnits(ledger.official.units.total)} across ${ledger.official.wlp.settled} settled plays`}
            >
              <defs>
                <linearGradient id="recordCurveFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0" stopColor="#5FD9A3" stopOpacity="0.28" />
                  <stop offset="1" stopColor="#5FD9A3" stopOpacity="0.02" />
                </linearGradient>
              </defs>

              {gridLevels.map((lvl) => {
                const gy = padTop + ((maxUnitVal - lvl) / unitSpan) * plotHeight;
                return (
                  <g key={lvl}>
                    <line
                      x1={padLeft}
                      y1={gy}
                      x2={svgWidth - padRight}
                      y2={gy}
                      stroke="#23262E"
                      strokeDasharray="4 4"
                      strokeWidth="1"
                    />
                    <text
                      x={padLeft - 8}
                      y={gy + 4}
                      textAnchor="end"
                      fill="#8F8A82"
                      fontSize="11"
                    >
                      {lvl > 0 ? `+${lvl}u` : `${lvl}u`}
                    </text>
                  </g>
                );
              })}

              {areaPath ? <path d={areaPath} fill="url(#recordCurveFill)" /> : null}

              <polyline
                fill="none"
                stroke="#5FD9A3"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
                points={polylinePoints}
              />

              {coords.map((pt, idx) => (
                <g key={pt.index}>
                  <circle
                    cx={pt.x}
                    cy={pt.y}
                    r={idx === coords.length - 1 ? 5 : 3.5}
                    fill={idx === coords.length - 1 ? "#5FD9A3" : "#12141A"}
                    stroke="#5FD9A3"
                    strokeWidth="2"
                  />
                  <text
                    x={pt.x}
                    y={svgHeight - 10}
                    textAnchor="middle"
                    fill="#C4BFB6"
                    fontSize="11"
                  >
                    {pt.label}
                  </text>
                </g>
              ))}
            </svg>
          </div>
        </div>
      </div>

      {/* Why 200 Plays Matters Visual Card */}
      <div
        className="mt-6 rounded-xl border border-verify/25 bg-eclipse/80 p-5 sm:p-6"
        data-testid="why-200-plays-matters"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h3 className="font-display text-xl uppercase tracking-tight text-ion-white">
            Why 200 Plays Matters
          </h3>
          <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-verify">
            {gate.unlocked ? "Official Win Rate Unlocked" : "Win Rate Locked Until Play #200"}
          </span>
        </div>
        <p className="mt-2 max-w-3xl text-sm leading-relaxed text-ion-1">
          Small betting samples swing wildly on luck alone. A short hot streak over 30 or 50 games
          can disguise long-term risk, so we withhold any public win rate until at least{" "}
          {target.toLocaleString("en-US")} official plays are both settled and graded against the
          closing market line.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-3">
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-3.5">
            <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-ion-2">
              1. Plays 1 to 99
            </div>
            <div className="mt-1 text-xs font-semibold text-ion-white">Counts &amp; Units Only</div>
            <p className="mt-1 text-xs text-ion-2">
              High short-term variance. You see every win, loss, push, and net unit total without
              headline win-rate hype.
            </p>
          </div>
          <div className="rounded-lg border border-mineral bg-obsidian/60 p-3.5">
            <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-ion-2">
              2. Plays 100 to 199
            </div>
            <div className="mt-1 text-xs font-semibold text-ion-white">Variance Tightens</div>
            <p className="mt-1 text-xs text-ion-2">
              Closing-line comparison confirms whether prices beat the market consensus consistently
              across multiple weeks.
            </p>
          </div>
          <div className="rounded-lg border border-verify/40 bg-verify/10 p-3.5">
            <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-verify">
              3. Play #{target}
            </div>
            <div className="mt-1 text-xs font-semibold text-ion-white">
              Automatic Win Rate Unlock
            </div>
            <p className="mt-1 text-xs text-ion-1">
              Once {target.toLocaleString("en-US")} settled plays clear closing-line checks, full
              win rates and tier accuracy unlock automatically.
            </p>
          </div>
        </div>
      </div>

      {gate.unlocked && gate.winRate !== null ? (
        <p className="mt-4 font-mono text-sm text-verify">
          Threshold met: observed win rate (wins / decided) is {(gate.winRate * 100).toFixed(1)}%.
        </p>
      ) : null}
    </section>
  );
}
