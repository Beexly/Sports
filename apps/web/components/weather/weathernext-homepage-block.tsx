import Link from "next/link";
import {
  WEATHERNEXT_ATTRIBUTION_TEXT,
  isWeatherNextHomepagePromoLive,
  loadVerifiedWeatherNext50mSnapshot,
  type RoofStatus,
} from "@/lib/weather/weathernext-signal";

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

export interface WeatherNextHomepageBlockProps {
  readonly env?: NodeJS.ProcessEnv;
  readonly searchRoots?: readonly string[];
}

export function WeatherNextHomepageBlock({
  env,
  searchRoots,
}: WeatherNextHomepageBlockProps = {}): JSX.Element | null {
  if (!isWeatherNextHomepagePromoLive(env, searchRoots)) {
    return null;
  }

  const snapshot = loadVerifiedWeatherNext50mSnapshot(searchRoots);
  if (!snapshot || !Array.isArray(snapshot.games) || snapshot.games.length === 0) {
    return null;
  }

  const outdoorGames = snapshot.games
    .filter((g) => g.signal.roofCategory === "OUTDOOR" || g.signal.roofStatus === "RETRACTABLE_OPEN")
    .slice(0, 4);
  const displayGames = outdoorGames.length > 0 ? outdoorGames : snapshot.games.slice(0, 4);
  const initUtc = snapshot.forecastInitUtc ?? displayGames[0]?.signal.forecastInitUtc ?? "Pending";

  return (
    <section
      data-testid="weathernext-homepage-promo"
      aria-label="Stadium ensemble weather preview"
      className="relative z-10 border-t border-mineral bg-obsidian px-6 py-12 text-ion-white"
    >
      <div className="mx-auto max-w-6xl space-y-6">
        <div className="flex flex-wrap items-end justify-between gap-4 border-b border-mineral pb-5">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-signal">
              50-Member Ensemble Weather
            </p>
            <h2 className="mt-2 font-display text-2xl font-bold uppercase tracking-tight text-ion-white sm:text-3xl">
              Outdoor Stadium Wind and Rain Spreads
            </h2>
            <p className="mt-2 font-mono text-xs text-ion-2">
              Forecast Init UTC: {initUtc} - Members: {snapshot.memberCount ?? 50}
            </p>
          </div>
          <Link
            href="/weather"
            className="inline-flex items-center rounded-md border border-signal/40 bg-eclipse px-4 py-2 font-mono text-xs uppercase tracking-wider text-signal transition hover:border-signal focus:outline-none focus:ring-2 focus:ring-plasma"
          >
            Full Weather Board
          </Link>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {displayGames.map((game) => {
            const sig = game.signal;
            const highWindPct = Math.round(sig.pWindGte15 * 100);
            const precipPct = Math.round(sig.precipProb * 100);
            return (
              <article
                key={game.matchup}
                className="rounded-lg border border-mineral bg-eclipse p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="font-display text-lg font-bold text-ion-white">{game.matchup}</p>
                    <p className="mt-0.5 text-xs text-ion-2">{sig.stadium}</p>
                  </div>
                  <span className="rounded border border-mineral bg-titanium px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider text-ion-1">
                    {formatRoofLabel(sig.roofStatus)}
                  </span>
                </div>

                <dl className="mt-4 space-y-2 border-t border-mineral pt-3 font-mono text-xs">
                  <div className="flex justify-between gap-2">
                    <dt className="text-ion-2">Temp Range</dt>
                    <dd className="text-ion-white">
                      {sig.tempRangeF.p10.toFixed(0)}F - {sig.tempRangeF.p90.toFixed(0)}F
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-ion-2">Wind p10 / p50 / p90</dt>
                    <dd className="text-signal">
                      {sig.windQuantilesMph.p10.toFixed(0)} / {sig.windQuantilesMph.p50.toFixed(0)} /{" "}
                      {sig.windQuantilesMph.p90.toFixed(0)} mph
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-ion-2">Wind 15+ mph share</dt>
                    <dd className="text-ion-1">{highWindPct}% of members</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-ion-2">Precip window</dt>
                    <dd className="text-ion-1">
                      {precipPct}% ({sig.expectedPrecipIn.toFixed(2)} in)
                    </dd>
                  </div>
                </dl>
              </article>
            );
          })}
        </div>

        <p className="font-mono text-[11px] leading-relaxed text-ion-2">
          {WEATHERNEXT_ATTRIBUTION_TEXT}
        </p>
      </div>
    </section>
  );
}
