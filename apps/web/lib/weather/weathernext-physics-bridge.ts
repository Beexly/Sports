import type { StadiumWeatherEnsemble } from "./weathernext-adapter";

export interface WeatherPhysicsAdjustment {
  readonly team: string;
  readonly provider: StadiumWeatherEnsemble["provider"];
  readonly isDome: boolean;
  readonly passEpaDelta: number;
  readonly expectedTotalPointsDelta: number;
  readonly fgMakeProbDeltaOver45Yd: number;
  readonly rushProeShift: number;
  readonly weatherUncertaintyBandMph: number;
}

/**
 * Translate WeatherNext 3 / Earth2Studio / NWS ensemble quantiles (p10/p50/p90)
 * into bounded physical adjustments for passing EPA, totals, 45+ yd FG kicks, and PROE.
 *
 * Strictly uses environmental physics (zero bookmaker/market inputs).
 */
export function computeWeatherPhysicsAdjustment(
  ensemble: StadiumWeatherEnsemble | { readonly isDome: true; readonly team: string },
): WeatherPhysicsAdjustment {
  if (ensemble.isDome) {
    return {
      team: ensemble.team.toUpperCase(),
      provider: "nws",
      isDome: true,
      passEpaDelta: 0,
      expectedTotalPointsDelta: 0,
      fgMakeProbDeltaOver45Yd: 0,
      rushProeShift: 0,
      weatherUncertaintyBandMph: 0,
    };
  }

  const windP50 = Math.max(0, ensemble.windMph.p50);
  const gustP90 = Math.max(windP50, ensemble.gustMph.p90);
  const precipP50 = Math.max(0, Math.min(100, ensemble.precipPct.p50));
  const tempP10 = ensemble.tempF.p10;

  // Threshold nonlinearity matches measured NFL wind disruption above 12 mph sustained / 20 mph gust
  const sustainedExcess = Math.max(0, windP50 - 12.0);
  const gustExcess = Math.max(0, gustP90 - 20.0);
  const precipFactor = precipP50 >= 40 ? (precipP50 - 30) / 70.0 : 0.0;
  const freezingExcess = tempP10 < 32.0 ? (32.0 - tempP10) / 32.0 : 0.0;

  const passEpaDelta = -Math.min(
    0.18,
    0.0065 * sustainedExcess + 0.0022 * gustExcess + 0.032 * precipFactor + 0.024 * freezingExcess,
  );
  const expectedTotalPointsDelta = -Math.min(
    6.5,
    0.26 * sustainedExcess + 0.09 * gustExcess + 1.35 * precipFactor + 0.85 * freezingExcess,
  );
  const fgPenalty =
    0.008 * Math.max(0, windP50 - 10.0) + 0.004 * Math.max(0, ensemble.windMph.p90 - 15.0) + 0.03 * precipFactor;
  const fgMakeProbDeltaOver45Yd = -Math.min(0.22, fgPenalty);
  const rushProeShift = -Math.min(0.12, 0.0045 * sustainedExcess + 0.0015 * gustExcess + 0.025 * precipFactor);
  const uncertaintyBand = Math.max(0, ensemble.windMph.p90 - ensemble.windMph.p10);

  return {
    team: ensemble.team.toUpperCase(),
    provider: ensemble.provider,
    isDome: false,
    passEpaDelta: Number(passEpaDelta.toFixed(6)),
    expectedTotalPointsDelta: Number(expectedTotalPointsDelta.toFixed(4)),
    fgMakeProbDeltaOver45Yd: Number(fgMakeProbDeltaOver45Yd.toFixed(6)),
    rushProeShift: Number(rushProeShift.toFixed(6)),
    weatherUncertaintyBandMph: Number(uncertaintyBand.toFixed(3)),
  };
}
