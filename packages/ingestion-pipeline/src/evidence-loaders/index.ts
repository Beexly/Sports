/**
 * Stage A — assemble the bundle.
 *
 * Every field comes from a loader that either reached its source or said why it
 * could not. Nothing here supplies a default. If a loader returns MISSING, the
 * bundle carries MISSING and Stage B decides whether the run may continue.
 */

import type { SqlClient } from "@sports/prediction-engine/src/literature/literature-retrieval.js";
import type {
  Evidence,
  GameEvidenceBundle,
  InjuryRecord,
} from "@sports/prediction-engine/src/evidence/types.js";
import { isPresent, missing, real } from "@sports/prediction-engine/src/evidence/types.js";
import { canonicalTeamCode } from "@sports/prediction-engine/src/evidence/team-codes.js";

import { loadGameIdentity } from "./schedule.js";
import { loadMarket } from "./market.js";
import { loadRest } from "./rest.js";
import { loadInjuries } from "./injuries.js";
import { loadInjuriesFromDb } from "./injuries-db.js";
import { loadWeather } from "./weather.js";
import { loadWeatherNextLayer } from "./weathernext.js";
import { loadTeamForm } from "./team-form.js";
import { loadCharting } from "./charting.js";
import { loadCoaching } from "./coaching.js";
import { createCorpusLoader } from "./corpus.js";
import { homeVenue } from "./venues.js";
import { loadJevSpine } from "./jev.js";
import { loadNgsTeam } from "./ngs.js";
import { loadPremiseCatalog } from "./premises.js";

export const EVIDENCE_CODE_VERSION = "v5.3.1+evidence-spine.1";

export interface BuildBundleOptions {
  readonly db: SqlClient;
  readonly gameId: string;
  readonly now?: Date;
  readonly trendsPath?: string;
  readonly fetchImpl?: typeof fetch;
  readonly codeVersion?: string;
  /** Reuse one corpus loader across a slate so the facet cache is shared. */
  readonly corpus?: ReturnType<typeof createCorpusLoader>;
  /** Path to a per-game JEV spine file. Absent means zero JEV weight. */
  readonly jevPath?: string | null;
}

function mergeInjuries(
  home: Evidence<readonly InjuryRecord[]>,
  away: Evidence<readonly InjuryRecord[]>,
): Evidence<readonly InjuryRecord[]> {
  if (isPresent(home) && isPresent(away)) {
    return real([...home.value, ...away.value], "espn:injuries", home.asOf);
  }
  // One side missing means the injury picture is incomplete. Report it as
  // missing rather than presenting half a roster as the whole picture.
  const reasons: string[] = [];
  if (!isPresent(home)) reasons.push(`home: ${home.reason}`);
  if (!isPresent(away)) reasons.push(`away: ${away.reason}`);
  return missing(`injury picture incomplete — ${reasons.join("; ")}`, "espn:injuries");
}

export async function buildBundle(opts: BuildBundleOptions): Promise<GameEvidenceBundle> {
  const now = opts.now ?? new Date();
  const codeVersion = opts.codeVersion ?? EVIDENCE_CODE_VERSION;

  const identityEvidence = await loadGameIdentity(opts.db, opts.gameId);
  if (!isPresent(identityEvidence)) {
    throw new Error(
      `cannot build a bundle without a game identity: ${identityEvidence.reason}`,
    );
  }
  const identity = identityEvidence.value;

  const home = canonicalTeamCode(identity.homeTeam);
  const away = canonicalTeamCode(identity.awayTeam);

  // The games table has no venue column, so identity.venue is MISSING. The home
  // team's stadium is a static league fact, not a measurement, and it is the
  // only place a venue name may come from. No venue means MISSING weather.
  const venue = homeVenue(home);
  const venueName = isPresent(identity.venue) ? identity.venue.value : venue?.venue ?? null;

  const [market, rest, dbHomeInjuries, dbAwayInjuries, weather, homeForm, awayForm] =
    await Promise.all([
      loadMarket(opts.db, opts.gameId, now),
      loadRest(opts.db, opts.gameId),
      loadInjuriesFromDb(opts.db, home, { season: identity.season, week: identity.week }),
      loadInjuriesFromDb(opts.db, away, { season: identity.season, week: identity.week }),
      loadWeather(venueName, {
        city: venue?.city,
        state: venue?.state,
        fetchImpl: opts.fetchImpl,
        now,
      }),
      Promise.resolve(loadTeamForm(home, { trendsPath: opts.trendsPath })),
      Promise.resolve(loadTeamForm(away, { trendsPath: opts.trendsPath })),
    ]);

  // The database is the primary injury source; ESPN is the fallback. ESPN
  // returns 403 to this client's User-Agent, so it is not the other way round.
  const homeInjuries = isPresent(dbHomeInjuries)
    ? dbHomeInjuries
    : await loadInjuries(home, { fetchImpl: opts.fetchImpl, now });
  const awayInjuries = isPresent(dbAwayInjuries)
    ? dbAwayInjuries
    : await loadInjuries(away, { fetchImpl: opts.fetchImpl, now });

  const homeCharting = loadCharting(home, { trendsPath: opts.trendsPath });
  const awayCharting = loadCharting(away, { trendsPath: opts.trendsPath });
  // The staff table is an undated constant, so the caller supplies the instant
  // the value describes. Without it the loader returns MISSING rather than
  // inventing a timestamp.
  const staffAsOf = now.toISOString();
  const homeCoaching = loadCoaching(home, { asOf: staffAsOf });
  const awayCoaching = loadCoaching(away, { asOf: staffAsOf });

  const corpusLoader = opts.corpus ?? createCorpusLoader({ db: opts.db, now });
  const corpus = await corpusLoader.load(opts.gameId, {
    isIndoor: isPresent(weather) ? weather.value.isDome : false,
    windMph: isPresent(weather) ? weather.value.windMph : null,
    tempF: isPresent(weather) ? weather.value.temperatureF : null,
    isShortWeekRoad: isPresent(rest) ? rest.value.awayRestDays < 6 : false,
    isHighAltitudeDenver: home === "DEN",
    isDivisional: false,
    window: null,
  });

  // INGEST-EVERYTHING layers at emission weight 0. Each loader returns MISSING
  // on failure, never throws into the bundle and never substitutes zeros.
  const [homeNgs, awayNgs, premiseCatalog, weatherNext] = await Promise.all([
    loadNgsTeam(opts.db, home, { season: identity.season, week: identity.week, asOf: now }),
    loadNgsTeam(opts.db, away, { season: identity.season, week: identity.week, asOf: now }),
    loadPremiseCatalog(opts.db, now),
    // WeatherNext ensemble (weekly cycle layer 5: venues/weather/refs). An
    // input to the reasoning trace for totals/passing/kicking — never a
    // standalone pick generator. Stale or failed pulls arrive as MISSING.
    loadWeatherNextLayer(home, identity.commenceTime, { now }),
  ]);

  return {
    identity,
    market,
    injuries: mergeInjuries(homeInjuries, awayInjuries),
    weather,
    rest,
    homeForm,
    awayForm,
    homeCharting,
    awayCharting,
    homeCoaching,
    awayCoaching,
    corpus,
    extendedLayers: { weathernext: weatherNext },
    // JEV is DERIVED classifier output with emission weight 0. A missing file
    // is MISSING, never last month's spine.
    jev: loadJevSpine(opts.gameId, opts.jevPath ?? null),
    builtAt: now.toISOString(),
    codeVersion,
  };
}

/**
 * The reasoning trace.
 *
 * Every layer that entered the bundle is listed with its honest status. Nothing
 * is dropped because it is missing or unpromoted: the doctrine is that gates
 * govern emission and promotion, never knowledge. A layer with no data appears
 * here as MISSING with the reason, so the audit trail shows what the engine did
 * not know as clearly as what it did.
 */
export interface TraceEntry {
  readonly layer: string;
  readonly status: "REAL" | "DERIVED" | "MISSING";
  readonly source: string | null;
  readonly asOf: string | null;
  readonly detail: string;
  /** Weight this layer carried in the posterior. Zero for everything today. */
  readonly emissionWeight: number;
}

export function buildReasoningTrace(bundle: GameEvidenceBundle): TraceEntry[] {
  const entries: TraceEntry[] = [];
  const add = (
    layer: string,
    e: Evidence<unknown>,
    detail: string,
    emissionWeight = 0,
  ): void => {
    entries.push({
      layer,
      status: e.status,
      source: e.status === "MISSING" ? (e.source ?? null) : e.source,
      asOf: e.asOf ?? null,
      detail: e.status === "MISSING" ? e.reason : detail,
      emissionWeight,
    });
  };

  add("identity", bundle.identity.venue, `venue ${isPresent(bundle.identity.venue) ? bundle.identity.venue.value : "unknown"}`);
  add("market.spread", bundle.market.spread, "home-perspective spread");
  add("market.total", bundle.market.total, "game total");
  add("market.consensusNoVigHome", bundle.market.consensusNoVigHome, "de-vigged consensus, the prior");
  add("market.bookmakerCount", bundle.market.bookmakerCount, "books pooled");
  add("injuries", bundle.injuries, "injury report");
  add("weather", bundle.weather, "venue forecast");
  add("rest", bundle.rest, "rest days");
  add("homeForm", bundle.homeForm, "offensive and defensive EPA per play");
  add("awayForm", bundle.awayForm, "offensive and defensive EPA per play");
  add("homeCharting", bundle.homeCharting, "pass-block and run-block win rates");
  add("awayCharting", bundle.awayCharting, "pass-block and run-block win rates");
  add("homeCoaching", bundle.homeCoaching, "staff and fourth-down aggression");
  add("awayCoaching", bundle.awayCoaching, "staff and fourth-down aggression");
  add("corpus", bundle.corpus, "lit.* grounding, shrink-only");
  add("jev", bundle.jev, "unvalidated classifier shadow output", 0);
  for (const [layer, e] of Object.entries(bundle.extendedLayers ?? {})) {
    add(layer, e, e.status === "MISSING" ? "" : (e.note ?? "ingested layer"), 0);
  }

  return entries;
}
