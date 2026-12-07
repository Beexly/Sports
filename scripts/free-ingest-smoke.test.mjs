import assert from "node:assert/strict";
import test from "node:test";

import {
  resolveNcaaConsensusWithFallback,
  shiftIsoDate,
} from "./free-ingest-consensus.mjs";

function makeGame(source, date, completed, homeAbbr, awayAbbr, homeScore, awayScore) {
  return {
    source,
    date,
    completed,
    home: { abbr: homeAbbr, name: homeAbbr, score: homeScore },
    away: { abbr: awayAbbr, name: awayAbbr, score: awayScore },
  };
}

test("shiftIsoDate subtracts whole UTC days safely across month boundaries", () => {
  assert.equal(shiftIsoDate("2026-12-01", 1), "2026-11-30");
  assert.equal(shiftIsoDate("2026-12-07", 2), "2026-12-05");
});

test("returns ok=true without fallback when current slate confirms games with zero conflicts", async () => {
  const calls = [];
  const deps = {
    async fetchHenrygd(path) {
      calls.push(["henry", path]);
      return [{ id: "h1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 80, as: 75 }];
    },
    async fetchEspn(sport, opts) {
      calls.push(["espn", sport, opts.dates]);
      return [{ id: "e1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 80, as: 75 }];
    },
    toComparableFromHenrygd: (g) => makeGame("henrygd-ncaa", g.date, g.completed, g.home, g.away, g.hs, g.as),
    toComparableFromEspn: (g) => makeGame("espn-public-api", g.date, g.completed, g.home, g.away, g.hs, g.as),
    datedPath: (base, d) => `${base}/${d.replaceAll("-", "/")}/all-conf`,
    crossCheck(espn, henry) {
      const ok = espn.length > 0 && henry.length > 0 && espn[0].home.score === henry[0].home.score;
      return {
        agreements: ok ? [{ matchup: "UNC @ DUKE", a: { away: 75, home: 80 } }] : [],
        disagreements: [],
        pending: [],
        summary: { confirmed: ok ? 1 : 0, conflicts: 0, pending: 0 },
      };
    },
  };

  const out = await resolveNcaaConsensusWithFallback("ncaab", "ncaab", "basketball-men/d1", deps);
  assert.equal(out.ok, true);
  assert.equal(out.usedFallbackDate, null);
  assert.equal(out.summary.confirmed, 1);
  assert.equal(calls.length, 2);
});

test("fails hard WITHOUT fallback when scores conflict on primary slate", async () => {
  const calls = [];
  const deps = {
    async fetchHenrygd(path) {
      calls.push(["henry", path]);
      return [{ id: "h1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 80, as: 75 }];
    },
    async fetchEspn(sport, opts) {
      calls.push(["espn", sport, opts.dates]);
      return [{ id: "e1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 79, as: 75 }];
    },
    toComparableFromHenrygd: (g) => makeGame("henrygd-ncaa", g.date, g.completed, g.home, g.away, g.hs, g.as),
    toComparableFromEspn: (g) => makeGame("espn-public-api", g.date, g.completed, g.home, g.away, g.hs, g.as),
    datedPath: (base, d) => `${base}/${d.replaceAll("-", "/")}/all-conf`,
    crossCheck() {
      return {
        agreements: [],
        disagreements: [{ matchup: "UNC @ DUKE" }],
        pending: [],
        summary: { confirmed: 0, conflicts: 1, pending: 0 },
      };
    },
  };

  const out = await resolveNcaaConsensusWithFallback("ncaab", "ncaab", "basketball-men/d1", deps);
  assert.equal(out.ok, false);
  assert.equal(out.summary.conflicts, 1);
  assert.equal(calls.length, 2, "must not bypass conflicts with prior-date fallback");
});

test("falls back to prior completed date ONLY when confirmed===0, conflicts===0, pending>0", async () => {
  const calls = [];
  const deps = {
    async fetchHenrygd(path) {
      calls.push(["henry", path]);
      if (path === "basketball-men/d1") {
        // Early day slate: henrygd marks final or mismatched date, ESPN still pre-game (pending=9)
        return [{ id: "h1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 70, as: 65 }];
      }
      if (path === "basketball-men/d1/2026/12/06/all-conf") {
        return [{ id: "h2", date: "2026-12-06", completed: true, home: "KU", away: "MU", hs: 88, as: 72 }];
      }
      return [];
    },
    async fetchEspn(sport, opts) {
      calls.push(["espn", sport, opts.dates]);
      if (opts.dates === "20261207") {
        return [{ id: "e1", date: "2026-12-07", completed: false, home: "DUKE", away: "UNC", hs: null, as: null }];
      }
      return [{ id: "e2", date: "2026-12-06", completed: true, home: "KU", away: "MU", hs: 88, as: 72 }];
    },
    toComparableFromHenrygd: (g) => makeGame("henrygd-ncaa", g.date, g.completed, g.home, g.away, g.hs, g.as),
    toComparableFromEspn: (g) => makeGame("espn-public-api", g.date, g.completed, g.home, g.away, g.hs, g.as),
    datedPath: (base, d) => `${base}/${d.replaceAll("-", "/")}/all-conf`,
    crossCheck(espn, henry) {
      const e0 = espn[0];
      const h0 = henry[0];
      if (!e0.completed || !h0.completed) {
        return {
          agreements: [],
          disagreements: [],
          pending: [{ matchup: "UNC @ DUKE" }],
          summary: { confirmed: 0, conflicts: 0, pending: 9 },
        };
      }
      return {
        agreements: [{ matchup: "MU @ KU", a: { away: 72, home: 88 } }],
        disagreements: [],
        pending: [],
        summary: { confirmed: 1, conflicts: 0, pending: 0 },
      };
    },
  };

  const out = await resolveNcaaConsensusWithFallback("ncaab", "ncaab", "basketball-men/d1", deps);
  assert.equal(out.ok, true);
  assert.equal(out.usedFallbackDate, "2026-12-06");
  assert.equal(out.summary.confirmed, 1);
  assert.equal(calls.some((c) => c[1] === "basketball-men/d1/2026/12/06/all-conf"), true);
});

test("fails hard if fallback dates also find conflicts or zero confirmations", async () => {
  const deps = {
    async fetchHenrygd(path) {
      if (path === "basketball-men/d1") {
        return [{ id: "h1", date: "2026-12-07", completed: true, home: "DUKE", away: "UNC", hs: 70, as: 65 }];
      }
      return [{ id: "h2", date: "2026-12-06", completed: true, home: "KU", away: "MU", hs: 88, as: 72 }];
    },
    async fetchEspn(_sport, opts) {
      if (opts.dates === "20261207") {
        return [{ id: "e1", date: "2026-12-07", completed: false, home: "DUKE", away: "UNC", hs: null, as: null }];
      }
      return [{ id: "e2", date: "2026-12-06", completed: true, home: "KU", away: "MU", hs: 99, as: 72 }];
    },
    toComparableFromHenrygd: (g) => makeGame("henrygd-ncaa", g.date, g.completed, g.home, g.away, g.hs, g.as),
    toComparableFromEspn: (g) => makeGame("espn-public-api", g.date, g.completed, g.home, g.away, g.hs, g.as),
    datedPath: (base, d) => `${base}/${d.replaceAll("-", "/")}/all-conf`,
    crossCheck(espn) {
      if (!espn[0].completed) {
        return { agreements: [], disagreements: [], pending: [{ matchup: "x" }], summary: { confirmed: 0, conflicts: 0, pending: 4 } };
      }
      return { agreements: [], disagreements: [{ matchup: "MU @ KU" }], pending: [], summary: { confirmed: 0, conflicts: 1, pending: 0 } };
    },
  };

  const out = await resolveNcaaConsensusWithFallback("ncaab", "ncaab", "basketball-men/d1", deps);
  assert.equal(out.ok, false);
  assert.equal(out.summary.conflicts, 1);
});
