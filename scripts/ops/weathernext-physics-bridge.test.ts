import assert from "node:assert/strict";
import test from "node:test";
import { computeWeatherPhysicsAdjustment } from "../../apps/web/lib/weather/weathernext-physics-bridge";
import type { StadiumWeatherEnsemble } from "../../apps/web/lib/weather/weathernext-adapter";

test("dome stadium yields exact zero adjustments", () => {
  const adj = computeWeatherPhysicsAdjustment({ isDome: true, team: "det" });
  assert.equal(adj.team, "DET");
  assert.equal(adj.isDome, true);
  assert.equal(adj.passEpaDelta, 0);
  assert.equal(adj.expectedTotalPointsDelta, 0);
  assert.equal(adj.fgMakeProbDeltaOver45Yd, 0);
  assert.equal(adj.rushProeShift, 0);
});

test("high-wind cold game applies strictly negative passing EPA, totals, FG & PROE adjustments", () => {
  const calm: StadiumWeatherEnsemble = {
    team: "TB",
    stadium: "Raymond James Stadium",
    isDome: false,
    provider: "weathernext3",
    resolutionKm: 5,
    windMph: { p10: 5, p50: 7, p90: 9 },
    gustMph: { p10: 8, p50: 11, p90: 14 },
    precipPct: { p10: 0, p50: 5, p90: 15 },
    tempF: { p10: 70, p50: 74, p90: 78 },
  };
  const windyCold: StadiumWeatherEnsemble = {
    team: "BUF",
    stadium: "Highmark Stadium",
    isDome: false,
    provider: "weathernext3",
    resolutionKm: 5,
    windMph: { p10: 14, p50: 21, p90: 28 },
    gustMph: { p10: 22, p50: 30, p90: 38 },
    precipPct: { p10: 40, p50: 65, p90: 85 },
    tempF: { p10: 22, p50: 26, p90: 30 },
  };
  const calmAdj = computeWeatherPhysicsAdjustment(calm);
  const windyAdj = computeWeatherPhysicsAdjustment(windyCold);

  assert.equal(calmAdj.passEpaDelta, 0);
  assert.equal(calmAdj.expectedTotalPointsDelta, 0);
  assert.ok(windyAdj.passEpaDelta < -0.08);
  assert.ok(windyAdj.expectedTotalPointsDelta < -3.0);
  assert.ok(windyAdj.fgMakeProbDeltaOver45Yd < -0.10);
  assert.ok(windyAdj.rushProeShift < -0.05);
  assert.equal(windyAdj.weatherUncertaintyBandMph, 14);
});
