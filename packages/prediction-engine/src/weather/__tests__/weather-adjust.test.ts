import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  EXPA_FG_INTERCEPT,
  STADIUM_AZIMUTH_TABLE,
  VERIFIED_SUPERDOME_LON,
  computeExpADeepPassDeltaLogit,
  computeExpAWeatherDeltaEpa,
  decomposeCrosswind,
  fgMakeProb,
  normalizeAxisDeg,
  resolveStadiumAzimuthSpec,
  validateStadiumRecord,
} from "../weather-adjust.js";

const REPO_ROOT = resolve(__dirname, "../../../../..");

describe("WS1 — Stadium Azimuth Audit & Exp A Weather/FG Physics", () => {
  it("keeps stadium_table.csv (33 rows) synced with STADIUM_AZIMUTH_TABLE with zero placeholders", () => {
    const csvText = readFileSync(resolve(REPO_ROOT, "data/weather/stadium_table.csv"), "utf8");
    const lines = csvText.trim().split(/\r?\n/);
    expect(lines).toHaveLength(34); // header + 33 venues (32 teams, BUF split into BUF_1973 & BUF_2026)

    const buf1973 = resolveStadiumAzimuthSpec("BUF", 2025)!;
    const buf2026 = resolveStadiumAzimuthSpec("BUF", 2026)!;
    expect(buf1973.venueId).toBe("BUF_1973");
    expect(buf1973.axisDeg).toBe(77.0);
    expect(buf1973.azimuthStatus).toBe("PARTIAL");
    expect(buf1973.crosswindEnabled).toBe(false);

    expect(buf2026.venueId).toBe("BUF_2026");
    expect(buf2026.azimuthStatus).toBe("PARTIAL");
    expect(buf2026.crosswindEnabled).toBe(false);

    const atl = resolveStadiumAzimuthSpec("ATL")!;
    expect(atl.axisDeg).toBe(90.0);
    expect(atl.azimuthStatus).toBe("UNVERIFIED");
    expect(atl.crosswindEnabled).toBe(false);

    const hou = resolveStadiumAzimuthSpec("HOU")!;
    expect(hou.stadiumName).toBe("Reliant Stadium");
    expect(hou.aliases).toContain("NRG Stadium");
    expect(hou.lat).toBeCloseTo(29.68486, 5);
    expect(hou.lon).toBeCloseTo(-95.4108, 5);
    expect(hou.azimuthStatus).toBe("UNVERIFIED");
    expect(hou.crosswindEnabled).toBe(false);

    for (const tm of ["IND", "DAL", "LAR", "LAC"]) {
      const s = resolveStadiumAzimuthSpec(tm)!;
      expect(s.azimuthStatus).toBe("UNVERIFIED");
      expect(s.crosswindEnabled).toBe(false);
    }

    const verifiedTeams = STADIUM_AZIMUTH_TABLE.filter((v) => v.azimuthStatus === "VERIFIED");
    expect(verifiedTeams.map((v) => v.teamAbbr).sort()).toEqual([
      "ARI",
      "CIN",
      "CLE",
      "JAX",
      "KC",
      "MIA",
      "PHI",
      "SF",
      "TEN",
      "WAS",
    ]);

    for (const tm of ["DEN", "GB", "TB", "NYG", "NYJ", "CHI", "PIT", "NE", "CAR", "SEA", "BAL"]) {
      const s = resolveStadiumAzimuthSpec(tm)!;
      expect(s.azimuthStatus).toBe("PARTIAL");
      expect(s.crosswindEnabled).toBe(false);
    }

    for (const tm of ["DET", "LV", "MIN", "NO"]) {
      const s = resolveStadiumAzimuthSpec(tm)!;
      expect(s.azimuthStatus).toBe("DOME_INACTIVE");
      expect(s.crosswindEnabled).toBe(false);
    }
    expect(resolveStadiumAzimuthSpec("NO")!.lon).toBe(VERIFIED_SUPERDOME_LON);
  });

  it("rejects Bliss Superdome typo (-90.811111) and 0 deg placeholders on VERIFIED venues", () => {
    const validNo = resolveStadiumAzimuthSpec("NO")!;
    expect(() =>
      validateStadiumRecord({ ...validNo, lon: -90.811111 }),
    ).toThrow(/Bliss typo/);

    const validKc = resolveStadiumAzimuthSpec("KC")!;
    expect(() =>
      validateStadiumRecord({ ...validKc, axisDeg: 0 }),
    ).toThrow(/0 deg placeholder/);

    expect(normalizeAxisDeg(322.5)).toBeCloseTo(142.5, 9);
    expect(normalizeAxisDeg(180)).toBe(0);
  });

  it("enforces exact 180-degree invariance in decomposeCrosswind and gates non-VERIFIED / closed roofs", () => {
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

    // Gated OFF for PARTIAL and UNVERIFIED
    expect(
      decomposeCrosswind({
        windMph: 18,
        windFromDeg: 215,
        axisDeg: 77.0,
        azimuthStatus: "PARTIAL",
      }).crosswindMph,
    ).toBeNull();
    expect(
      decomposeCrosswind({
        windMph: 18,
        windFromDeg: 215,
        axisDeg: 90.0,
        azimuthStatus: "UNVERIFIED",
      }).crosswindMph,
    ).toBeNull();

    // ARI retractable: 0 when closed, active when roofOpen=true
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
    expect(ariOpen.crosswindMph).toBeCloseTo(14 * Math.abs(Math.sin(((200 - 143.7) * Math.PI) / 180)), 9);
  });

  it("matches Exp A EPA, deep-pass logit, and pinned 50-yd FG golden test (0.704 +/- 0.01)", () => {
    const expA = JSON.parse(
      readFileSync(resolve(REPO_ROOT, "data/engine/expA_results.json"), "utf8"),
    ) as { fg_model: { intercept: number; golden_50yd_calm_dry: number } };
    expect(EXPA_FG_INTERCEPT).toBeCloseTo(expA.fg_model.intercept, 5);

    const p50 = fgMakeProb(50, 0, false);
    expect(Math.abs(p50 - 0.704)).toBeLessThanOrEqual(0.01);
    expect(p50).toBeCloseTo(expA.fg_model.golden_50yd_calm_dry, 5);
    expect(fgMakeProb(50, 20, true)).toBeLessThan(p50);

    expect(
      computeExpAWeatherDeltaEpa({ windMph: 15, isPrecip: true, isSnow: false, tempF: 45 }),
    ).toBeCloseTo(-0.00464 * 15 - 0.0734 + 0.00041 * (45 - 70), 9);

    expect(
      computeExpADeepPassDeltaLogit({ windMph: 15, isPrecip: true, isSnow: true }),
    ).toBeCloseTo(-0.336 + 0.0013 * 15 - 0.0007 * 225 - 0.019, 9);
  });
});
