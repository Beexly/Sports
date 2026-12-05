import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  EXPA_DEEP_BALL_SNOW_LOGIT,
  EXPA_DROPBACK_EPA_PRECIP,
  EXPA_DROPBACK_EPA_SNOW,
  EXPA_DROPBACK_EPA_WIND_PER_MPH,
  EXPA_FG_DISTANCE_PER_YD,
  EXPA_FG_INTERCEPT,
  EXPA_FG_WIND_PER_MPH,
  STADIUM_AZIMUTH_TABLE,
  VERIFIED_SUPERDOME_LON,
  adjustDeepTargetShare,
  adjustPassingProjection,
  computeExpADeepPassDeltaLogit,
  computeExpAWeatherDeltaEpa,
  decomposeCrosswind,
  fgMakeProb,
  normalizeAxisDeg,
  resolveStadiumAzimuthSpec,
  validateStadiumRecord,
} from "../weather-adjust.js";

const REPO_ROOT = resolve(__dirname, "../../../../..");

describe("WS1 -- Stadium Azimuth Audit (24 VERIFIED / 6 UNVERIFIED) & Exp A Physics", () => {
  it("keeps stadium_table.csv (30 venues: 24 VERIFIED, 6 UNVERIFIED) synced with STADIUM_AZIMUTH_TABLE", () => {
    const csvText = readFileSync(resolve(REPO_ROOT, "data/weather/stadium_table.csv"), "utf8");
    const lines = csvText.trim().split(/\r?\n/);
    expect(lines).toHaveLength(31); // header + 30 physical NFL stadiums (MetLife NYG/NYJ, SoFi LAR/LAC)
    expect(STADIUM_AZIMUTH_TABLE).toHaveLength(30);

    const verified = STADIUM_AZIMUTH_TABLE.filter((v) => v.azimuthStatus === "VERIFIED");
    const unverified = STADIUM_AZIMUTH_TABLE.filter((v) => v.azimuthStatus === "UNVERIFIED");
    expect(verified).toHaveLength(24);
    expect(unverified).toHaveLength(6);
    expect(unverified.map((v) => v.venueId).sort()).toEqual(["ATL", "BUF", "DET", "HOU", "IND", "SOFI"]);

    // All UNVERIFIED venues are strictly barred from crosswind
    for (const v of unverified) {
      expect(v.crosswindEnabled).toBe(false);
      expect(v.axisDeg).toBeNull();
      const res = decomposeCrosswind({
        windMph: 20,
        windFromDeg: 215,
        axisDeg: 90.0,
        azimuthStatus: v.azimuthStatus,
        roofType: v.roofType,
        roofOpen: true,
      });
      expect(res.crosswindMph).toBeNull();
      expect(res.alongwindMph).toBeNull();
    }

    // Verified roof taxonomy matches Wave 3 audit (20 open, 5 retractable, 2 fixed, 3 fixed-translucent)
    expect(STADIUM_AZIMUTH_TABLE.filter((v) => v.roofType === "open-air")).toHaveLength(20);
    expect(STADIUM_AZIMUTH_TABLE.filter((v) => v.roofType === "retractable")).toHaveLength(5);
    expect(STADIUM_AZIMUTH_TABLE.filter((v) => v.roofType === "fixed-dome")).toHaveLength(2);
    expect(STADIUM_AZIMUTH_TABLE.filter((v) => v.roofType === "fixed-translucent")).toHaveLength(3);

    // Season lookup and alias coverage
    expect(resolveStadiumAzimuthSpec("NYG", 2026)!.venueId).toBe("METLIFE");
    expect(resolveStadiumAzimuthSpec("NYJ", 2026)!.venueId).toBe("METLIFE");
    expect(resolveStadiumAzimuthSpec("LAR", 2026)!.venueId).toBe("SOFI");
    expect(resolveStadiumAzimuthSpec("LAR", 2019)).toBeNull(); // SoFi inactive before 2020
    expect(resolveStadiumAzimuthSpec("BUF_1973", 2024)!.venueId).toBe("BUF");
    expect(resolveStadiumAzimuthSpec("HOU")!.aliases).toContain("NRG Stadium");
    expect(resolveStadiumAzimuthSpec("NO")!.lon).toBe(VERIFIED_SUPERDOME_LON);
  });

  it("rejects Bliss Superdome typo (-90.811111) and 0 deg placeholders on VERIFIED venues", () => {
    const validNo = resolveStadiumAzimuthSpec("NO")!;
    expect(() => validateStadiumRecord({ ...validNo, lon: -90.811111 })).toThrow(/Bliss typo/);

    const validKc = resolveStadiumAzimuthSpec("KC")!;
    expect(() => validateStadiumRecord({ ...validKc, axisDeg: 0 })).toThrow(/0 deg placeholder/);

    expect(normalizeAxisDeg(322.5)).toBeCloseTo(142.5, 9);
    expect(normalizeAxisDeg(180)).toBe(0);
  });

  it("enforces exact 180-degree invariance in decomposeCrosswind and bars non-VERIFIED / closed roofs", () => {
    const wA = decomposeCrosswind({
      windMph: 18,
      windFromDeg: 215,
      axisDeg: 142.5,
      azimuthStatus: "VERIFIED",
      roofType: "open-air",
    });
    const wB = decomposeCrosswind({
      windMph: 18,
      windFromDeg: 215,
      axisDeg: 142.5 + 180,
      azimuthStatus: "VERIFIED",
      roofType: "open-air",
    });
    expect(wA.crosswindMph).not.toBeNull();
    expect(wA.crosswindMph!).toBeCloseTo(wB.crosswindMph!, 12);
    expect(wA.alongwindMph!).toBeCloseTo(wB.alongwindMph!, 12);

    // Retractable VERIFIED: 0 when closed, active when roofOpen=true
    const ariClosed = decomposeCrosswind({
      windMph: 14,
      windFromDeg: 200,
      axisDeg: 143.7,
      azimuthStatus: "VERIFIED",
      roofType: "retractable",
      roofOpen: false,
    });
    expect(ariClosed.effectiveWindMph).toBe(0);
    expect(ariClosed.crosswindMph).toBe(0);

    const ariOpen = decomposeCrosswind({
      windMph: 14,
      windFromDeg: 200,
      axisDeg: 143.7,
      azimuthStatus: "VERIFIED",
      roofType: "retractable",
      roofOpen: true,
    });
    expect(ariOpen.crosswindMph).toBeCloseTo(
      14 * Math.abs(Math.sin(((200 - 143.7) * Math.PI) / 180)),
      9,
    );
  });

  it("pins measured Exp A coefficients (-0.00464/mph, -0.0734, -0.0443, FG -0.0180/mph, -0.1155/yd) & 50-yd FG 70.4% -> 58.1%", () => {
    const expA = JSON.parse(
      readFileSync(resolve(REPO_ROOT, "data/engine/expA_results.json"), "utf8"),
    ) as {
      fg_model: { intercept: number; golden_50yd_calm_dry: number; golden_50yd_30mph_dry: number };
      epa_weather_coeffs: { wind_mph: number; precip_indicator: number; snow_indicator: number };
    };
    expect(EXPA_DROPBACK_EPA_WIND_PER_MPH).toBe(-0.00464);
    expect(EXPA_DROPBACK_EPA_PRECIP).toBe(-0.0734);
    expect(EXPA_DROPBACK_EPA_SNOW).toBe(-0.0443);
    expect(EXPA_DEEP_BALL_SNOW_LOGIT).toBe(-0.336);
    expect(EXPA_FG_DISTANCE_PER_YD).toBe(-0.1155);
    expect(EXPA_FG_WIND_PER_MPH).toBe(-0.018);

    expect(EXPA_FG_INTERCEPT).toBeCloseTo(expA.fg_model.intercept, 5);
    expect(EXPA_DROPBACK_EPA_WIND_PER_MPH).toBe(expA.epa_weather_coeffs.wind_mph);

    // Pinned Wave 3 50-yd FG curve: 70.4% at 0 mph -> 58.1% at 30 mph
    const p50Calm = fgMakeProb(50, 0, false);
    const p50Wind30 = fgMakeProb(50, 30, false);
    expect(p50Calm).toBeCloseTo(0.704, 3);
    expect(p50Wind30).toBeCloseTo(0.581, 3);
    expect(p50Calm).toBeCloseTo(expA.fg_model.golden_50yd_calm_dry, 5);
    expect(p50Wind30).toBeCloseTo(expA.fg_model.golden_50yd_30mph_dry, 5);

    expect(
      computeExpAWeatherDeltaEpa({ windMph: 15, isPrecip: true, isSnow: true, tempF: 45 }),
    ).toBeCloseTo(-0.00464 * 15 - 0.0734 - 0.0443 + 0.00041 * (45 - 70), 9);

    expect(
      computeExpADeepPassDeltaLogit({ windMph: 15, isPrecip: true, isSnow: true }),
    ).toBeCloseTo(-0.336 + 0.0013 * 15 - 0.0007 * 225 - 0.019, 9);

    expect(
      adjustPassingProjection(0.12, { windMph: 20, isPrecip: false, isSnow: false, tempF: 70 }),
    ).toBeCloseTo(0.12 - 0.00464 * 20, 9);
    expect(adjustDeepTargetShare(0.425, { windMph: 21, isPrecip: false, isSnow: true })).toBeLessThan(0.425);
  });
});
