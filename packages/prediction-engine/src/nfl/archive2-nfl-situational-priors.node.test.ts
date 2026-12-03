import assert from "node:assert/strict";
import { describe, it } from "node:test";
import {
  ARCHIVE2_LOUD_VENUES_TOP,
  ARCHIVE2_SKY_EMPIRICAL_BANDS,
  ARCHIVE2_WIND_EMPIRICAL_BANDS,
  computeArchive2CrowdDisruptionPrior,
  computeArchive2RefVariancePrior,
  computeArchive2WeatherEmpiricalPrior,
} from "../index.js";

describe("Archive2 zero-bookmaker empirical NFL situational priors", () => {
  it("keeps indoor dome weather deltas at exact zero and scales outdoor wind/rain penalties", () => {
    assert.equal(ARCHIVE2_WIND_EMPIRICAL_BANDS.length, 5);
    assert.equal(ARCHIVE2_SKY_EMPIRICAL_BANDS.length, 5);

    const dome = computeArchive2WeatherEmpiricalPrior({ isDome: true, windMph: 25, sky: "heavy_rain" });
    assert.equal(dome.empiricalTotalDeltaPts, 0);
    assert.equal(dome.bookmakerFeaturesCount, 0);

    const galeRain = computeArchive2WeatherEmpiricalPrior({
      isDome: false,
      windMph: 23,
      sky: "heavy_rain",
      tempF: 18,
    });
    assert.equal(galeRain.bookmakerFeaturesCount, 0);
    assert.ok(galeRain.empiricalTotalDeltaPts <= -7.5 && galeRain.empiricalTotalDeltaPts >= -9.5);
    assert.ok(galeRain.expectedUnderShift > 0.05);
    assert.equal(galeRain.empiricalPassRatePrior, 0.54);
  });

  it("identifies top noisy venues vs roof baseline and referee variance priors", () => {
    assert.ok(ARCHIVE2_LOUD_VENUES_TOP.length >= 8);
    const sea = computeArchive2CrowdDisruptionPrior("SEA", false);
    assert.equal(sea.matchedVenue, "Lumen Field");
    assert.ok(sea.zScore > 2.0);
    assert.equal(sea.bookmakerFeaturesCount, 0);

    const genericDome = computeArchive2CrowdDisruptionPrior("DET", true);
    assert.equal(genericDome.matchedVenue, null);
    assert.equal(genericDome.noiseIdx, 0.11);

    const refPrior = computeArchive2RefVariancePrior(13.1, -1.4);
    assert.ok(refPrior.scaledPenaltySpread > 0);
    assert.ok(refPrior.overRateTilt < 0);
    assert.equal(refPrior.bookmakerFeaturesCount, 0);
  });
});
