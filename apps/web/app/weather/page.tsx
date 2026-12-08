import type { Metadata } from "next";
import { Footer } from "@/components/ui/footer";
import { Nav } from "@/components/ui/nav";
import {
  loadActiveOutdoorMatchups,
  loadNflGameWeather,
  type ActiveOutdoorMatchup,
  type VenueWeather,
} from "@/lib/weather/game-weather";
import {
  ALL_32_STADIUM_ROOF_REGISTRY,
  WEATHERNEXT_ATTRIBUTION_TEXT,
  loadMultiHourNwsWindowDistributions,
  loadVerifiedWeatherNext50mSnapshot,
  loadWeek13HistoricWeatherVerification,
  type RoofCategory,
  type RoofStatus,
  type WeatherNextEnsembleSignal,
} from "@/lib/weather/weathernext-signal";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  title: { absolute: "Stadium Weather & Ensemble Spreads | Galaxy Sports Edge" },
  description:
    "Live outdoor NFL stadium wind, precipitation, and temperature outcome distributions with Week 13 ASOS station verification and 32-stadium roof governance. Real environment data, not betting picks.",
  alternates: { canonical: "/weather" },
};

function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) return "Pending";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return iso;
  return `${parsed.toISOString().slice(0, 16).replace("T", " ")} UTC`;
}

function formatRoofLabel(status: RoofStatus): string {
  switch (status) {
    case "OUTDOOR":
      return "Outdoor";
    case "RETRACTABLE_OPEN":
      return "Retractable Open";
    case "RETRACTABLE_CLOSED":
      return "Retractable Closed";
    case "RETRACTABLE_PENDING":
      return "Retractable Pending";
    case "DOME_CLOSED":
      return "Closed Dome";
  }
}

function formatRoofCategoryLabel(category: RoofCategory): string {
  switch (category) {
    case "OUTDOOR":
      return "Outdoor";
    case "RETRACTABLE":
      return "Retractable";
    case "DOME_CLOSED":
      return "Closed Dome";
  }
}

function formatFinalScoreDisplay(raw: string): string {
  if (raw === "PREGAME_MNF_T90M") return "Tonight Kickoff Window";
  return raw;
}

function windClass(mph: number | null): string {
  if (mph === null) return "text-ion-2";
  if (mph >= 20) return "text-alert";
  if (mph >= 15) return "text-plasma";
  if (mph >= 12) return "text-caution";
  return "text-signal";
}

function pctLabel(prob: number): string {
  return `${Math.round(Math.max(0, Math.min(1, prob)) * 100)}%`;
}

export default async function WeatherPage(): Promise<JSX.Element> {
  const [wx, activeSlate] = await Promise.all([
    loadNflGameWeather(),
    loadActiveOutdoorMatchups(),
  ]);

  const [nwsDistributions, snapshot50m, week13Historic] = await Promise.all([
    loadMultiHourNwsWindowDistributions(activeSlate.matchups),
    Promise.resolve(loadVerifiedWeatherNext50mSnapshot()),
    Promise.resolve(loadWeek13HistoricWeatherVerification()),
  ]);

  const useVerified50m = Boolean(
    snapshot50m &&
      snapshot50m.verified === true &&
      snapshot50m.memberCount === 50 &&
      Array.isArray(snapshot50m.games) &&
      snapshot50m.games.length > 0,
  );

  const byTeam = new Map<string, VenueWeather>();
  for (const v of wx.venues) byTeam.set(v.team, v);

  const distributionRows: Array<{
    readonly matchup: string;
    readonly kickoffUtc: string;
    readonly stadium: string;
    readonly signal: WeatherNextEnsembleSignal | null;
    readonly fallbackVenue: VenueWeather | null;
  }> = useVerified50m && snapshot50m?.games
    ? snapshot50m.games.map((g) => ({
        matchup: g.matchup,
        kickoffUtc: g.kickoffUtc,
        stadium: g.signal.stadium,
        signal: g.signal,
        fallbackVenue: byTeam.get(g.homeTeam === "NYJ" || g.homeTeam === "NYG" ? "NYJ/NYG" : g.homeTeam) ?? null,
      }))
    : activeSlate.matchups.map((m: ActiveOutdoorMatchup) => ({
        matchup: m.matchup,
        kickoffUtc: m.kickoffUtc,
        stadium: m.venue,
        signal: nwsDistributions.get(m.homeTeam) ?? null,
        fallbackVenue: byTeam.get(m.venueTeamKey) ?? null,
      }));

  const activeSourceMode = useVerified50m
    ? "50-member WeatherNext Gen ensemble"
    : "Multi-hour NWS Kickoff Window Spread (50-member BigQuery sync queued)";

  const forecastInitUtc = useVerified50m
    ? snapshot50m?.forecastInitUtc ?? wx.generatedAt
    : distributionRows.find((r) => r.signal?.forecastInitUtc)?.signal?.forecastInitUtc ?? wx.generatedAt;

  const outdoorStadiums = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "OUTDOOR");
  const retractableStadiums = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "RETRACTABLE");
  const domeStadiums = ALL_32_STADIUM_ROOF_REGISTRY.filter((s) => s.roofCategory === "DOME_CLOSED");

  const historicRows = week13Historic?.rows ?? [];

  return (
    <div className="min-h-screen bg-obsidian text-ion-white">
      <Nav />
      <main id="main-content" className="mx-auto max-w-6xl space-y-12 px-5 py-12 sm:px-8">
        <header className="space-y-4 border-b border-mineral pb-8">
          <p className="font-mono text-xs uppercase tracking-widest text-signal">
            Environment &amp; Stadium Meteorology
          </p>
          <h1 className="font-display text-4xl font-bold uppercase tracking-tight text-ion-white sm:text-5xl">
            NFL Stadium Weather &amp; Outcome Spreads
          </h1>
          <p className="max-w-3xl text-base leading-relaxed text-ion-1">
            Full wind, precipitation, and temperature outcome quantiles across outdoor NFL stadiums,
            paired with roof-state gating and real ASOS surface verification. This page reports
            weather conditions only - never betting picks or side opinions.
          </p>

          <div className="grid gap-3 pt-2 sm:grid-cols-3">
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-ion-2">
                Forecast Init UTC
              </p>
              <p
                data-testid="weather-forecast-init"
                className="mt-1 font-mono text-sm text-ion-white"
              >
                {formatUtcTimestamp(forecastInitUtc)}
              </p>
            </div>
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-ion-2">
                Last Updated UTC
              </p>
              <p
                data-testid="weather-last-updated"
                className="mt-1 font-mono text-sm text-signal"
              >
                {formatUtcTimestamp(wx.generatedAt)}
              </p>
            </div>
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-[11px] uppercase tracking-wider text-ion-2">
                Active Data Mode
              </p>
              <p className="mt-1 font-mono text-sm text-ion-1">{activeSourceMode}</p>
            </div>
          </div>

          <div
            data-testid="weather-attribution-notice"
            className="rounded-lg border border-signal/30 bg-carbon px-4 py-3 font-mono text-xs leading-relaxed text-ion-1"
          >
            {WEATHERNEXT_ATTRIBUTION_TEXT}
          </div>
        </header>

        <section aria-labelledby="active-spreads-heading" className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2
                id="active-spreads-heading"
                className="font-display text-2xl font-bold uppercase tracking-tight text-ion-white"
              >
                Active Outdoor Kickoff Distributions
              </h2>
              <p className="mt-1 text-sm text-ion-2">
                Kickoff-window spreads across wind p10/p50/p90 percentiles, sustained gust share,
                precipitation probability, and temperature bounds.
              </p>
            </div>
            <span className="font-mono text-xs uppercase tracking-wider text-ion-2">
              {distributionRows.length} active outdoor matchup(s)
            </span>
          </div>

          {distributionRows.length === 0 ? (
            <div className="rounded-lg border border-mineral bg-eclipse p-6 text-sm text-ion-2">
              No active outdoor NFL matchups are scheduled inside the current pregame window. Check
              the 20-venue surface monitor and Week 13 historic verification log below.
            </div>
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {distributionRows.map((row) => {
                const sig = row.signal;
                return (
                  <article
                    key={row.matchup}
                    className="rounded-lg border border-mineral bg-eclipse p-5"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="font-display text-xl font-bold text-ion-white">
                          {row.matchup}
                        </p>
                        <p className="mt-0.5 text-xs text-ion-2">
                          {row.stadium} - Kickoff {formatUtcTimestamp(row.kickoffUtc)}
                        </p>
                      </div>
                      <span className="rounded border border-mineral bg-titanium px-2.5 py-1 font-mono text-[11px] uppercase tracking-wider text-ion-1">
                        {sig ? formatRoofLabel(sig.roofStatus) : "Outdoor"}
                      </span>
                    </div>

                    {sig ? (
                      <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-mineral pt-4 font-mono text-xs sm:grid-cols-3">
                        <div>
                          <dt className="text-ion-2">Temp Range</dt>
                          <dd className="mt-1 text-ion-white">
                            {sig.tempRangeF.p10.toFixed(0)}F - {sig.tempRangeF.p90.toFixed(0)}F
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ion-2">Wind p10 / p50 / p90</dt>
                          <dd className={`mt-1 ${windClass(sig.windQuantilesMph.p90)}`}>
                            {sig.windQuantilesMph.p10.toFixed(0)} /{" "}
                            {sig.windQuantilesMph.p50.toFixed(0)} /{" "}
                            {sig.windQuantilesMph.p90.toFixed(0)} mph
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ion-2">Ensemble Spread</dt>
                          <dd className="mt-1 text-ion-1">
                            {sig.ensembleSpreadMph.toFixed(1)} mph
                          </dd>
                        </div>
                        <div>
                          <dt className="text-ion-2">Wind 15+ mph prob</dt>
                          <dd className="mt-1 text-plasma">{pctLabel(sig.pWindGte15)}</dd>
                        </div>
                        <div>
                          <dt className="text-ion-2">Wind 20+ mph prob</dt>
                          <dd className="mt-1 text-alert">{pctLabel(sig.pWindGte20)}</dd>
                        </div>
                        <div>
                          <dt className="text-ion-2">Precip Window</dt>
                          <dd className="mt-1 text-signal">
                            {pctLabel(sig.precipProb)} ({sig.expectedPrecipIn.toFixed(2)} in)
                          </dd>
                        </div>
                      </dl>
                    ) : row.fallbackVenue ? (
                      <div className="mt-4 border-t border-mineral pt-3 font-mono text-xs text-ion-1">
                        Surface snapshot: {row.fallbackVenue.tempF ?? "n/a"}F, wind{" "}
                        {row.fallbackVenue.windMph ?? "n/a"} mph {row.fallbackVenue.windDirection} -{" "}
                        {row.fallbackVenue.shortForecast || "Hourly update pending"}
                      </div>
                    ) : null}
                  </article>
                );
              })}
            </div>
          )}
        </section>

        <section aria-labelledby="historic-verification-heading" className="space-y-4">
          <div>
            <h2
              id="historic-verification-heading"
              className="font-display text-2xl font-bold uppercase tracking-tight text-ion-white"
            >
              Week 13 Historic Outdoor Verification
            </h2>
            <p className="mt-1 text-sm text-ion-2">
              Kickoff-window ensemble spreads audited against nearest real National Weather Service
              ASOS surface station measurements (CRPS measures wind-distribution sharpness in mph).
            </p>
          </div>

          <div className="overflow-x-auto rounded-lg border border-mineral bg-eclipse">
            <table className="w-full min-w-[720px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-mineral bg-titanium font-mono uppercase tracking-wider text-ion-2">
                  <th className="px-4 py-3">Matchup</th>
                  <th className="px-4 py-3">Venue / ASOS</th>
                  <th className="px-4 py-3">Signal Wind Mean</th>
                  <th className="px-4 py-3">Observed Wind / Temp</th>
                  <th className="px-4 py-3">Fair CRPS</th>
                  <th className="px-4 py-3">Outcome Tag</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-mineral font-mono">
                {historicRows.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-5 text-ion-2">
                      Historic ASOS verification log pending generation.
                    </td>
                  </tr>
                ) : (
                  historicRows.map((row) => (
                    <tr key={row.gameId} className="hover:bg-titanium/40">
                      <td className="px-4 py-3 font-semibold text-ion-white">{row.matchup}</td>
                      <td className="px-4 py-3 text-ion-1">
                        {row.stadium} ({row.observationStation})
                      </td>
                      <td className={`px-4 py-3 ${windClass(row.signal.windMeanMph)}`}>
                        {row.signal.windMeanMph.toFixed(1)} mph (15+ {pctLabel(row.signal.pWindGte15)})
                      </td>
                      <td className="px-4 py-3 text-ion-white">
                        {row.observed.windMph !== null ? `${row.observed.windMph.toFixed(1)} mph` : "n/a"} /{" "}
                        {row.observed.tempF !== null ? `${row.observed.tempF.toFixed(1)}F` : "n/a"}
                      </td>
                      <td className="px-4 py-3 text-signal">
                        {row.fairCrpsWindMph !== null ? `${row.fairCrpsWindMph.toFixed(3)} mph` : "n/a"}
                      </td>
                      <td className="px-4 py-3 text-ion-1">
                        {formatFinalScoreDisplay(row.observed.finalScore)}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section aria-labelledby="roof-governance-heading" className="space-y-4">
          <div>
            <h2
              id="roof-governance-heading"
              className="font-display text-2xl font-bold uppercase tracking-tight text-ion-white"
            >
              32-Stadium Roof Governance Matrix
            </h2>
            <p className="mt-1 text-sm text-ion-2">
              Closed domes and unconfirmed retractable roofs zero out passing, kicking, and totals
              weather adjustments automatically before any game reasoning runs.
            </p>
          </div>

          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-xs uppercase tracking-wider text-signal">
                {outdoorStadiums.length} Outdoor Teams (20 Venues)
              </p>
              <p className="mt-2 font-mono text-xs leading-relaxed text-ion-1">
                {outdoorStadiums.map((s) => `${s.team} (${s.stadium})`).join(", ")}
              </p>
            </div>
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-xs uppercase tracking-wider text-caution">
                {retractableStadiums.length} Retractable Venues (Gated Until Open Confirmed)
              </p>
              <p className="mt-2 font-mono text-xs leading-relaxed text-ion-1">
                {retractableStadiums.map((s) => `${s.team} (${s.stadium})`).join(", ")}
              </p>
            </div>
            <div className="rounded-lg border border-mineral bg-eclipse p-4">
              <p className="font-mono text-xs uppercase tracking-wider text-ion-2">
                {domeStadiums.length} Closed-Dome Teams (Always Zeroed)
              </p>
              <p className="mt-2 font-mono text-xs leading-relaxed text-ion-1">
                {domeStadiums.map((s) => `${s.team} (${s.stadium})`).join(", ")}
              </p>
            </div>
          </div>

          <details className="rounded-lg border border-mineral bg-carbon p-4">
            <summary className="cursor-pointer font-mono text-xs uppercase tracking-wider text-ion-1">
              Inspect All 32 Stadium Registry Coordinates &amp; Roof Categories
            </summary>
            <div className="mt-4 grid gap-2 font-mono text-xs sm:grid-cols-2 lg:grid-cols-4">
              {ALL_32_STADIUM_ROOF_REGISTRY.map((entry) => (
                <div
                  key={entry.team}
                  className="rounded border border-mineral bg-eclipse px-3 py-2 text-ion-1"
                >
                  <span className="font-semibold text-ion-white">{entry.team}</span> -{" "}
                  {entry.stadium} ({formatRoofCategoryLabel(entry.roofCategory)})
                </div>
              ))}
            </div>
          </details>
        </section>

        <section aria-labelledby="live-surface-heading" className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div>
              <h2
                id="live-surface-heading"
                className="font-display text-2xl font-bold uppercase tracking-tight text-ion-white"
              >
                Live 20-Venue Outdoor Surface Monitor
              </h2>
              <p className="mt-1 text-sm text-ion-2">
                Real-time public-domain NWS readings across outdoor NFL stadiums ({wx.venuesLive}/
                {wx.venues.length} venues responding).
              </p>
            </div>
            <span className="font-mono text-xs uppercase tracking-wider text-ion-2">
              {wx.status === "live" ? "Live Feed Active" : "Degraded Source"}
            </span>
          </div>

          <div className="overflow-x-auto rounded-lg border border-mineral bg-eclipse">
            <table className="w-full min-w-[640px] border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-mineral bg-titanium font-mono uppercase tracking-wider text-ion-2">
                  <th className="px-4 py-3">Team</th>
                  <th className="px-4 py-3">Stadium</th>
                  <th className="px-4 py-3">Temp</th>
                  <th className="px-4 py-3">Wind</th>
                  <th className="px-4 py-3">Precip</th>
                  <th className="px-4 py-3">Conditions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-mineral font-mono">
                {wx.venues.map((venue) => (
                  <tr key={venue.team} className="hover:bg-titanium/40">
                    <td className="px-4 py-2.5 font-semibold text-ion-white">{venue.team}</td>
                    <td className="px-4 py-2.5 text-ion-1">{venue.stadium}</td>
                    <td className="px-4 py-2.5 text-ion-1">
                      {venue.tempF !== null ? `${venue.tempF}F` : "n/a"}
                    </td>
                    <td className={`px-4 py-2.5 ${windClass(venue.windMph)}`}>
                      {venue.windMph !== null
                        ? `${venue.windMph} mph ${venue.windDirection}`.trim()
                        : "n/a"}
                    </td>
                    <td className="px-4 py-2.5 text-signal">
                      {venue.precipPct !== null ? `${venue.precipPct}%` : "n/a"}
                    </td>
                    <td className="px-4 py-2.5 text-ion-2">
                      {venue.shortForecast || (venue.error ? `Unavailable (${venue.error})` : "n/a")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </main>
      <Footer />
    </div>
  );
}
