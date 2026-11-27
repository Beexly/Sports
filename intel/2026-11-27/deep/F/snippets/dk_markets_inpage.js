/* DraftKings league board -> JSON rows with prices.
 *
 * PROVEN 2026-11-27 (200, 10 events / 30 markets / 60 selections).
 *
 * DraftKings answers 403 "Access Denied" to curl/curl_cffi from datacenter IPs,
 * even with a full cookie jar and chrome TLS fingerprint (see API_MAP.md), so the
 * call has to come from the page's own origin. Two ways to run:
 *
 *   a) paste this file into DevTools console on https://sportsbook.draftkings.com/leagues/football/nfl
 *   b) from Hermes: browser_exec(code="print(open('dk_markets_inpage.js').read())") after js()
 *
 * Only required header is `accept: application/json`; the session cookies do the rest.
 * Entity ids are the only input: leagueId from the /leagues/<sport>/<league> URL, and
 * subcategoryId from the tab the page requests (NFL Game Lines = 4518, NBA = 4511).
 */
(async () => {
  const LOC = "US-NJ";                  // X-PE-Loc / site segment: US-NJ, US-PA, US-CO ...
  const LEAGUE = { nfl: 88808, nba: 42648, mlb: 84240, nhl: 42133 };
  const SUBCAT = { nfl: 4518, nba: 4511 };   // 4518/4511 = "Game Lines"

  // nash host serves JSON; the page origin path falls through to the SPA shell, so it is only a fallback
  const ORIGINS = ["https://sportsbook-nash.draftkings.com", ""];

  async function board(league) {
    const id = LEAGUE[league] ?? league;
    const sub = SUBCAT[league] ?? 4518;
    const eq = (f) => encodeURIComponent(f);
    const path = `/sites/${LOC}-SB/api/sportscontent/controldata/league/leagueSubcategory/v1/markets`
      + `?isBatchable=false&templateVars=${id}`
      + `&eventsQuery=${eq(`$filter=leagueId eq '${id}' AND clientMetadata/Subcategories/any(s: s/Id eq '${sub}')`)}`
      + `&marketsQuery=${eq(`$filter=clientMetadata/subCategoryId eq '${sub}' AND tags/all(t: t ne 'SportcastBetBuilder')`)}`
      + `&include=Events&entity=events`;

    let last;
    for (const origin of ORIGINS) {
      try {
        const r = await fetch(origin + path, { headers: { accept: "application/json" } });
        const ct = r.headers.get("content-type") || "";
        if (r.ok && ct.includes("json")) return r.json();
        last = `${r.status} ${ct}`;
      } catch (e) { last = String(e); }
    }
    throw new Error(`market board failed (${last}) — usually an Akamai IP flag, reload the page and retry`);
  }

  const d = await board("nfl");
  const events = Object.fromEntries((d.events || []).map(e => [String(e.id), e]));
  const markets = Object.fromEntries((d.markets || []).map(m => [String(m.id), m]));
  const rows = (d.selections || []).map(s => {
    const m = markets[String(s.marketId)] || {};
    const e = events[String(m.eventId)] || {};
    return {
      event: e.name,
      start: e.startEventDate,
      market: m.name,
      selection: s.label,
      american: s.displayOdds && s.displayOdds.american,
      decimal: s.displayOdds && s.displayOdds.decimal,
      implied_pct: s.displayOdds && s.displayOdds.percentage,
      selection_id: s.id,
      market_id: s.marketId,
    };
  });

  console.table(rows.slice(0, 20));
  return rows;
})();
