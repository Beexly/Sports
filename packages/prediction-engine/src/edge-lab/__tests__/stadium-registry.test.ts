import { describe, expect, it } from "vitest";
import { STADIUM_COORDINATES } from "../../nfl/stadium-coordinates-c33.js";
import { getAsOfGameWeatherPreviousRuns } from "../loaders/weather-previous-runs.js";
import {
  NFL_STADIUM_VENUE_REGISTRY,
  normalizeNflTeamAbbr,
  resolveAsOfStadiumSite,
} from "../stadium-registry.js";

describe("NFL_STADIUM_VENUE_REGISTRY and resolveAsOfStadiumSite", () => {
  it("covers all 32 NFL teams with coordinates matching STADIUM_COORDINATES", () => {
    const teams = Object.keys(NFL_STADIUM_VENUE_REGISTRY);
    expect(teams).toHaveLength(32);
    for (const [team, coords] of Object.entries(STADIUM_COORDINATES)) {
      const spec = NFL_STADIUM_VENUE_REGISTRY[team]!;
      expect(spec).toBeDefined();
      expect(spec.latitude).toBe(coords.lat);
      expect(spec.longitude).toBe(coords.lon);
      expect(spec.stadium).toBe(coords.stadium);
    }
  });

  it("classifies fixed domes, retractable roofs, and open-air venues conservatively", () => {
    expect(NFL_STADIUM_VENUE_REGISTRY["DET"]!.roofPosture).toBe("fixed-dome");
    expect(NFL_STADIUM_VENUE_REGISTRY["IND"]!.roofPosture).toBe("retractable");
    expect(NFL_STADIUM_VENUE_REGISTRY["GB"]!.roofPosture).toBe("open-air");

    expect(resolveAsOfStadiumSite("DET")!.isIndoor).toBe(true);
    expect(resolveAsOfStadiumSite("SF")!.isIndoor).toBe(false);
    // Retractable defaults to closed (indoor) unless explicitly confirmed open
    expect(resolveAsOfStadiumSite("IND")!.isIndoor).toBe(true);
    expect(resolveAsOfStadiumSite("DAL", { roofOpenConfirmedAsOf: false })!.isIndoor).toBe(true);
    expect(resolveAsOfStadiumSite("DAL", { roofOpenConfirmedAsOf: true })!.isIndoor).toBe(false);
    // Fixed domes stay indoor even if roofOpenConfirmedAsOf is passed true
    expect(resolveAsOfStadiumSite("DET", { roofOpenConfirmedAsOf: true })!.isIndoor).toBe(true);
  });

  it("normalizes common legacy team aliases and rejects unknown teams cleanly", () => {
    expect(normalizeNflTeamAbbr("wsh")).toBe("WAS");
    expect(normalizeNflTeamAbbr("jac")).toBe("JAX");
    expect(normalizeNflTeamAbbr("la")).toBe("LAR");
    expect(resolveAsOfStadiumSite("WSH")!.name).toBe("Northwest Stadium");
    expect(resolveAsOfStadiumSite("XYZ")).toBeNull();
  });

  it("composes with getAsOfGameWeatherPreviousRuns for indoor short-circuit with zero HTTP calls", async () => {
    let calls = 0;
    const site = resolveAsOfStadiumSite("IND")!;
    const wx = await getAsOfGameWeatherPreviousRuns(
      {
        site,
        kickoffUtc: "2026-11-22T18:00:00Z",
        asOfUtc: "2026-11-22T12:00:00Z",
      },
      {
        fetchJson: async () => {
          calls += 1;
          return {};
        },
      },
    );
    expect(calls).toBe(0);
    expect(wx.available).toBe(true);
    expect(wx.indoor).toBe(true);
    expect(wx.source).toBe("indoor-neutral");
  });
});
