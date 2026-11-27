import Link from "next/link";
import { Shell, Cards, DataTable, Badge, ScoreRing, BarChart, StatusRibbon, InsightCard, SectionHeader } from "../../_components";
import { getPlayer, loadWeeklyStats, loadComps, loadArchetypes } from "@/lib/statking/product";
import { isLineageClearedForDisplay, unclearedSourcesIn } from "@/lib/statking/commercial-gate";
export const metadata = {
  title: "Player Profile: StatKing Metrics & Lineage",
  description: "A full StatKing metric profile with source lineage and data-confidence for an NFL player.",
  alternates: { canonical: "/stats/players" },
};
export default function Page({ params }: { params: { id: string } }) {
  const p = getPlayer(params.id);
  if (!p) {
    return (
      <Shell title="Player not found" eyebrow="No snapshot">
        <div className="border border-mineral bg-eclipse/40 px-4 py-6">
          <p className="text-sm text-ion-1">No player snapshot exists for this ID. It may have been retired from the current sync, or the ID may be mistyped.</p>
          <Link href="/stats/players" className="mt-3 inline-block text-sm text-orbital-cyan hover:text-ion-white transition-colors">← Back to the player database</Link>
        </div>
      </Shell>
    );
  }
  const weeks = loadWeeklyStats().filter(w => w.player_id === p.player_id);
  const comps = loadComps().find(c => c.player_id === p.player_id)?.comparisons ?? [];
  const arch = loadArchetypes().find(a => a.player_id === p.player_id);
  const gpiClamped = Math.min(100, Math.max(0, Number(p.galaxy_player_index ?? 0)));
  const hasMissingData = Array.isArray(p.missing_data) && p.missing_data.length > 0;
  // Commercial-display rights gate (docs/ops/GATE_MATRIX_2026-09-08.md §2):
  // derived scores and the raw source list only render when every real
  // (non-fixture) source in this player's lineage is registry-cleared for
  // commercial display. No-op today - current snapshots carry only fixture
  // sentinel source ids - and starts redacting the moment real ingestion
  // writes an uncleared source id into a player's lineage.
  const sourcesCleared = isLineageClearedForDisplay(p.source_lineage);
  const blockedSources = unclearedSourcesIn(p.source_lineage);

  return (
    <Shell title={p.name} eyebrow={`${p.team} · ${p.position} · ${p.status}`}>
      <Link href="/stats/players" className="text-sm text-orbital-cyan hover:text-ion-white transition-colors">← Players</Link>
      <StatusRibbon status="fixture" label="Player metrics updated every sync cycle" />
      {sourcesCleared ? (
        <>
          <Cards items={[
            { label: "Galaxy Player Index", value: p.galaxy_player_index },
            { label: "Fantasy Edge", value: p.fantasy_edge },
            { label: "Usage", value: p.usage_score },
            { label: "Confidence", value: p.data_confidence + "/100" }
          ]} />
          <div className="grid gap-4 md:grid-cols-2">
            <div className="border border-mineral bg-eclipse p-4">
              <p className="font-mono text-xs uppercase tracking-[0.2em] text-ion-2 mb-3">Galaxy Player Index</p>
              <div className="flex justify-center">
                <ScoreRing score={gpiClamped} label="GPI" size={120} />
              </div>
            </div>
            <div className="border border-mineral bg-eclipse p-4">
              <p className="font-mono text-xs uppercase tracking-[0.2em] text-ion-2 mb-3">Efficiency & Usage Scores</p>
              <BarChart items={[
                { label: "Usage", value: Number(p.usage_score ?? 0), max: 100, tone: "cyan" },
                { label: "Efficiency", value: Number(p.efficiency_score ?? 0), max: 100, tone: "amber" }
              ]} />
            </div>
          </div>
        </>
      ) : (
        <InsightCard
          eyebrow="Rights-gated"
          headline="Derived metrics not cleared for public display"
          body="This player's snapshot draws on a source without commercial-display rights. Scores stay hidden here until that source clears or is replaced."
          tone="warn"
        >
          <Badge tone="warn">{blockedSources.length} source(s) not cleared</Badge>
        </InsightCard>
      )}
      <section className="grid gap-4 md:grid-cols-2">
        <div className="border border-mineral bg-eclipse p-4">
          <h2 className="text-lg font-semibold text-ion-white mb-3">Archetype</h2>
          {arch ? (
            <>
              <p className="text-ion-1">{arch.archetype}</p>
              <p className="mt-2 text-sm text-ion-1">{arch.explanation}</p>
            </>
          ) : (
            <p className="text-sm text-ion-1">No archetype assigned in this snapshot.</p>
          )}
        </div>
        <InsightCard
          eyebrow="Source & Data"
          headline={hasMissingData ? "Incomplete data sources" : "All sources active"}
          body={
            hasMissingData
              ? `Missing ${p.missing_data.length} data point(s). Confidence is capped until these are resolved.`
              : sourcesCleared
                ? `Sources: ${Array.isArray(p.source_lineage) && p.source_lineage.length > 0 ? p.source_lineage.join(", ") : "-"}`
                : "Source list withheld: includes a source not cleared for public commercial display."
          }
          tone={hasMissingData ? "warn" : sourcesCleared ? "good" : "warn"}
        >
          {hasMissingData && (
            <div className="mt-2">
              <div className="flex flex-wrap gap-2">
                {p.missing_data.map(m => (
                  <Badge key={String(m)} tone="warn">{String(m ?? "")}</Badge>
                ))}
              </div>
              {sourcesCleared && (
                <p className="text-sm text-ion-1 mt-2">Sources: {Array.isArray(p.source_lineage) && p.source_lineage.length > 0 ? p.source_lineage.join(", ") : "-"}</p>
              )}
            </div>
          )}
          {!hasMissingData && sourcesCleared && (
            <Badge tone="good">All sources active</Badge>
          )}
        </InsightCard>
      </section>
      <SectionHeader eyebrow="Last 8 weeks" title="Weekly Trend" />
      <div>
        {weeks.length === 0 ? (
          <p className="text-sm text-ion-1 py-4 border border-mineral bg-eclipse/40 px-4">No weekly data in fixture snapshot. This will populate when live ingestion is active.</p>
        ) : (
          <DataTable
            rows={weeks.slice(-8).map(w => ({
              week: Number(w.week ?? 0),
              touches: Number(w.touches ?? 0),
              targets: Number(w.targets ?? 0),
              fantasy_points_ppr: Number(w.fantasy_points_ppr ?? 0),
              yards: Number(w.yards ?? 0),
            }))}
            maxRows={8}
            caption={`Weekly touches, targets, PPR fantasy points, and yards for ${p.name}`}
          />
        )}
      </div>
      <SectionHeader eyebrow="Statistical comps" title="Similar Players" action={{ label: "All comps", href: "/stats/comps" }} />
      <div>
        {comps.length === 0 ? (
          <p className="text-sm text-ion-1 py-4 border border-mineral bg-eclipse/40 px-4">No comparable players in fixture snapshot. Comps populate with each player snapshot sync.</p>
        ) : (
          <DataTable
            rows={comps.map((c: Record<string, unknown>) => ({
              player: String(c.name ?? ""),
              similarity: Number(c.similarity_score ?? 0),
              shared: Array.isArray(c.shared_features) ? (c.shared_features as unknown[]).join(", ") : "-"
            }))}
            maxRows={10}
            caption={`Closest statistical comparables for ${p.name} with similarity score and shared features`}
          />
        )}
      </div>
    </Shell>
  );
}
