import { loadIntelFeedRows, normalizeIntelSport } from "@/lib/intel/bundle-data";

function formatOdds(odds: number): string {
  return odds > 0 ? `+${odds}` : `${odds}`;
}

export function SharpHoldComparisonPanel({
  sport = "ALL",
  maxRows = 12,
}: {
  sport?: string;
  maxRows?: number;
}): JSX.Element | null {
  const normalized = normalizeIntelSport(sport) ?? "all";
  const { rows, staleness } = loadIntelFeedRows(normalized, Math.min(24, Math.max(1, maxRows)));
  if (rows.length === 0) {
    return null;
  }

  return (
    <section
      aria-labelledby="market-hold-comparison-heading"
      className="mt-12 border border-[#252833] bg-[#0E1015] p-6"
    >
      <div className="flex flex-wrap items-baseline justify-between gap-3 border-b border-[#252833] pb-4">
        <div>
          <p className="font-mono text-[11px] uppercase tracking-[0.2em] text-[#FF4D2E]">
            Reference Fair Price vs Posted Margin
          </p>
          <h2
            id="market-hold-comparison-heading"
            className="mt-1 font-display text-2xl uppercase tracking-tight text-white"
          >
            Market Fair Value &amp; Hold Monitor
          </h2>
        </div>
        <p className="font-mono text-[11px] text-[#8F8A82]">
          Snapshot UTC: {staleness}
        </p>
      </div>

      <p className="mt-3 max-w-3xl text-xs leading-5 text-[#C4BFB6]">
        Server-rendered read from the sharp reference feed (<code>{`/api/intel/${normalized}`}</code>). Rows where
        the soft-book pricing gap clears the two-way sharp hold are flagged directly below.
      </p>

      <div className="mt-4 overflow-x-auto border border-[#252833]">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-[#252833] bg-[#12141C] font-mono text-[10px] uppercase tracking-wider text-[#8F8A82]">
            <tr>
              <th className="px-3 py-2.5">Sport</th>
              <th className="px-3 py-2.5">Matchup</th>
              <th className="px-3 py-2.5">Market</th>
              <th className="px-3 py-2.5">Posted (Book)</th>
              <th className="px-3 py-2.5">Fair Prob</th>
              <th className="px-3 py-2.5">Hold</th>
              <th className="px-3 py-2.5">Gap</th>
              <th className="px-3 py-2.5">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#252833] font-mono">
            {rows.map((row) => (
              <tr key={row.id} className="hover:bg-[#12141C]">
                <td className="px-3 py-2.5 text-[#EDE8E0]">{row.sport}</td>
                <td className="px-3 py-2.5 font-sans text-[#EDE8E0]">
                  <span className="font-medium text-white">{row.player ?? row.event}</span>
                  {row.player ? (
                    <span className="ml-1.5 text-[11px] text-[#8F8A82]">({row.event})</span>
                  ) : null}
                </td>
                <td className="px-3 py-2.5 text-[#C4BFB6]">
                  {row.market} {row.side}
                  {row.line !== null ? ` ${row.line}` : ""}
                </td>
                <td className="px-3 py-2.5 text-white">
                  {formatOdds(row.posted)}{" "}
                  <span className="text-[10px] uppercase text-[#8F8A82]">({row.book})</span>
                </td>
                <td className="px-3 py-2.5 text-[#EDE8E0]">{row.fair.toFixed(3)}</td>
                <td className="px-3 py-2.5 text-[#C4BFB6]">{row.hold.toFixed(3)}</td>
                <td
                  className={`px-3 py-2.5 ${
                    row.edge > 0 ? "text-emerald-400" : "text-[#8F8A82]"
                  }`}
                >
                  {row.edge >= 0 ? `+${row.edge.toFixed(3)}` : row.edge.toFixed(3)}
                </td>
                <td className="px-3 py-2.5">
                  {row.edgeOverHold ? (
                    <span className="inline-block border border-emerald-500/40 bg-emerald-500/10 px-2 py-0.5 text-[10px] uppercase tracking-wider text-emerald-300">
                      Clears Hold
                    </span>
                  ) : (
                    <span className="inline-block border border-[#252833] px-2 py-0.5 text-[10px] uppercase tracking-wider text-[#8F8A82]">
                      Within Hold
                    </span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
