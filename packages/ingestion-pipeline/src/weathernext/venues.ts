/**
 * WeatherNext data licensing — applies to every file in this directory.
 *
 * Historic WeatherNext experimental data is licensed under the Creative
 * Commons Attribution International License, Version 4.0 (CC BY 4.0).
 * Attribution: Google DeepMind WeatherNext experimental forecast data.
 *
 * Real-time WeatherNext experimental data (forecasts initialized within the
 * last 48 hours) is made available under the GDM Real-Time Weather
 * Forecasting Experimental Data Terms of Use.
 *
 * WeatherNext is EXPERIMENTAL research data. It is never an official weather
 * warning source and must never be presented as one.
 */

export type RoofType = "open" | "dome" | "retractable";

export interface NflVenueInfo {
  /** Canonical team code, matching @sports/prediction-engine team codes. */
  readonly team: string;
  readonly stadium: string;
  readonly city: string;
  readonly state: string;
  readonly lat: number;
  readonly lon: number;
  /**
   * Roof behaviour. "dome" = fixed roof, outdoor weather does not apply.
   * "retractable" = weather applies only if the roof is open; until a roof
   * report confirms it, the signal is flagged, never assumed.
   */
  readonly roof: RoofType;
}

/**
 * All 32 NFL home venues with coordinates and roof type.
 *
 * Coordinates agree with packages/data-ingestion/src/nws-weather-client.ts
 * (VENUE_COORDINATES); this table adds the roof granularity that file's
 * indoor boolean cannot express (ARI/ATL/DAL/HOU/IND are retractable, not
 * domes). Team codes match evidence-loaders/venues.ts (WSH, not WAS).
 */
export const NFL_VENUES: readonly NflVenueInfo[] = [
  { team: "ARI", stadium: "State Farm Stadium", city: "Glendale", state: "AZ", lat: 33.5276, lon: -112.2626, roof: "retractable" },
  { team: "ATL", stadium: "Mercedes-Benz Stadium", city: "Atlanta", state: "GA", lat: 33.7554, lon: -84.401, roof: "retractable" },
  { team: "BAL", stadium: "M&T Bank Stadium", city: "Baltimore", state: "MD", lat: 39.278, lon: -76.6227, roof: "open" },
  { team: "BUF", stadium: "Highmark Stadium", city: "Orchard Park", state: "NY", lat: 42.7738, lon: -78.787, roof: "open" },
  { team: "CAR", stadium: "Bank of America Stadium", city: "Charlotte", state: "NC", lat: 35.2258, lon: -80.8528, roof: "open" },
  { team: "CHI", stadium: "Soldier Field", city: "Chicago", state: "IL", lat: 41.8623, lon: -87.6167, roof: "open" },
  { team: "CIN", stadium: "Paycor Stadium", city: "Cincinnati", state: "OH", lat: 39.0955, lon: -84.5161, roof: "open" },
  { team: "CLE", stadium: "Huntington Bank Field", city: "Cleveland", state: "OH", lat: 41.5061, lon: -81.6995, roof: "open" },
  { team: "DAL", stadium: "AT&T Stadium", city: "Arlington", state: "TX", lat: 32.7473, lon: -97.0945, roof: "retractable" },
  { team: "DEN", stadium: "Empower Field at Mile High", city: "Denver", state: "CO", lat: 39.7439, lon: -105.0201, roof: "open" },
  { team: "DET", stadium: "Ford Field", city: "Detroit", state: "MI", lat: 42.34, lon: -83.0456, roof: "dome" },
  { team: "GB", stadium: "Lambeau Field", city: "Green Bay", state: "WI", lat: 44.5013, lon: -88.0622, roof: "open" },
  { team: "HOU", stadium: "NRG Stadium", city: "Houston", state: "TX", lat: 29.6847, lon: -95.4107, roof: "retractable" },
  { team: "IND", stadium: "Lucas Oil Stadium", city: "Indianapolis", state: "IN", lat: 39.7601, lon: -86.1639, roof: "retractable" },
  { team: "JAX", stadium: "EverBank Stadium", city: "Jacksonville", state: "FL", lat: 30.3239, lon: -81.6373, roof: "open" },
  { team: "KC", stadium: "GEHA Field at Arrowhead Stadium", city: "Kansas City", state: "MO", lat: 39.0489, lon: -94.4839, roof: "open" },
  { team: "LAC", stadium: "SoFi Stadium", city: "Inglewood", state: "CA", lat: 33.9535, lon: -118.339, roof: "dome" },
  { team: "LAR", stadium: "SoFi Stadium", city: "Inglewood", state: "CA", lat: 33.9535, lon: -118.339, roof: "dome" },
  { team: "LV", stadium: "Allegiant Stadium", city: "Las Vegas", state: "NV", lat: 36.0909, lon: -115.1833, roof: "dome" },
  { team: "MIA", stadium: "Hard Rock Stadium", city: "Miami Gardens", state: "FL", lat: 25.958, lon: -80.2389, roof: "open" },
  { team: "MIN", stadium: "U.S. Bank Stadium", city: "Minneapolis", state: "MN", lat: 44.9735, lon: -93.2575, roof: "dome" },
  { team: "NE", stadium: "Gillette Stadium", city: "Foxborough", state: "MA", lat: 42.0909, lon: -71.2643, roof: "open" },
  { team: "NO", stadium: "Caesars Superdome", city: "New Orleans", state: "LA", lat: 29.9511, lon: -90.0812, roof: "dome" },
  { team: "NYG", stadium: "MetLife Stadium", city: "East Rutherford", state: "NJ", lat: 40.8128, lon: -74.0742, roof: "open" },
  { team: "NYJ", stadium: "MetLife Stadium", city: "East Rutherford", state: "NJ", lat: 40.8128, lon: -74.0742, roof: "open" },
  { team: "PHI", stadium: "Lincoln Financial Field", city: "Philadelphia", state: "PA", lat: 39.9008, lon: -75.1675, roof: "open" },
  { team: "PIT", stadium: "Acrisure Stadium", city: "Pittsburgh", state: "PA", lat: 40.4468, lon: -80.0158, roof: "open" },
  { team: "SEA", stadium: "Lumen Field", city: "Seattle", state: "WA", lat: 47.5952, lon: -122.3316, roof: "open" },
  { team: "SF", stadium: "Levi's Stadium", city: "Santa Clara", state: "CA", lat: 37.4033, lon: -121.9694, roof: "open" },
  { team: "TB", stadium: "Raymond James Stadium", city: "Tampa", state: "FL", lat: 27.9759, lon: -82.5033, roof: "open" },
  { team: "TEN", stadium: "Nissan Stadium", city: "Nashville", state: "TN", lat: 36.1665, lon: -86.7713, roof: "open" },
  { team: "WSH", stadium: "Northwest Stadium", city: "Landover", state: "MD", lat: 38.9077, lon: -76.8645, roof: "open" },
];

const BY_TEAM: ReadonlyMap<string, NflVenueInfo> = new Map(
  NFL_VENUES.map((v) => [v.team, v]),
);

export function venueForTeam(team: string): NflVenueInfo | null {
  return BY_TEAM.get(team.toUpperCase()) ?? null;
}
