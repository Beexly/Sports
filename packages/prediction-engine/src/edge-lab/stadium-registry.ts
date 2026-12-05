/**
 * Stadium registry bridging geocoded 32-team coordinates with as-of roof posture.
 *
 * Conservative default: retractable-roof venues default to `isIndoor: true`
 * unless explicitly confirmed open as of the decision timestamp.
 */

import { STADIUM_COORDINATES } from "../nfl/stadium-coordinates-c33.js";
import {
  resolveStadiumAzimuthSpec,
  type AzimuthStatus,
} from "../weather/weather-adjust.js";
import type { StadiumSite } from "./loaders/weather-edge.js";

export type RoofPosture = "open-air" | "fixed-dome" | "retractable";

export interface NflStadiumVenueSpec {
  readonly team: string;
  readonly venueId: string;
  readonly stadium: string;
  readonly aliases: readonly string[];
  readonly latitude: number;
  readonly longitude: number;
  readonly roofPosture: RoofPosture;
  readonly defaultIsIndoor: boolean;
  readonly azimuthStatus: AzimuthStatus;
  readonly axisDeg: number | null;
  readonly crosswindEnabled: boolean;
}

const FIXED_DOMES = new Set(["DET", "LAC", "LAR", "LV", "MIN", "NO"]);
const RETRACTABLE_ROOFS = new Set(["ARI", "ATL", "DAL", "HOU", "IND"]);

const TEAM_ALIASES: Record<string, string> = {
  WSH: "WAS",
  JAC: "JAX",
  LA: "LAR",
};

function buildRegistry(): Readonly<Record<string, NflStadiumVenueSpec>> {
  const out: Record<string, NflStadiumVenueSpec> = {};
  for (const [team, coords] of Object.entries(STADIUM_COORDINATES)) {
    const roofPosture: RoofPosture = FIXED_DOMES.has(team)
      ? "fixed-dome"
      : RETRACTABLE_ROOFS.has(team)
        ? "retractable"
        : "open-air";
    const az = resolveStadiumAzimuthSpec(team, 2026);
    out[team] = {
      team,
      venueId: az?.venueId ?? team,
      stadium: coords.stadium,
      aliases: az?.aliases ?? [],
      latitude: coords.lat,
      longitude: coords.lon,
      roofPosture,
      defaultIsIndoor: roofPosture !== "open-air",
      azimuthStatus: az?.azimuthStatus ?? "UNVERIFIED",
      axisDeg: az?.axisDeg ?? null,
      crosswindEnabled: az?.crosswindEnabled ?? false,
    };
  }
  return Object.freeze(out);
}

export const NFL_STADIUM_VENUE_REGISTRY: Readonly<Record<string, NflStadiumVenueSpec>> =
  buildRegistry();

export function normalizeNflTeamAbbr(raw: string): string {
  const upper = raw.trim().toUpperCase();
  return TEAM_ALIASES[upper] ?? upper;
}

/**
 * Resolve a team's home stadium as a leak-safe `StadiumSite`.
 * Retractable roofs stay conservatively indoor unless `roofOpenConfirmedAsOf` is true.
 */
export function resolveAsOfStadiumSite(
  teamAbbr: string,
  opts?: { readonly roofOpenConfirmedAsOf?: boolean },
): StadiumSite | null {
  const team = normalizeNflTeamAbbr(teamAbbr);
  const spec = NFL_STADIUM_VENUE_REGISTRY[team];
  if (!spec) return null;
  const isIndoor =
    spec.roofPosture === "retractable"
      ? opts?.roofOpenConfirmedAsOf !== true
      : spec.defaultIsIndoor;
  return {
    name: spec.stadium,
    latitude: spec.latitude,
    longitude: spec.longitude,
    isIndoor,
  };
}
