# SIGNAL COVERAGE MAP — books x sweeps x engine (2026-11-28)

Built for Garrett's question: is every signal accounted for? Three independent mines, Motif spot-verified (counts re-read from the stored classification JSONs; the bayes.py market-prior line read verbatim; fair-catch greps re-run).

- Books: SITUATIONAL-MASTER.jsonl (102,082 rows) + EQUATIONS-MASTER.jsonl (940,102 rows), classified into 32 families. Full detail: SIGNAL-TAXONOMY-BOOKS.md.
- Sweeps: 15,324 parseable corpus records, ~100 signal patterns with method sub-counts. Full detail: SIGNAL-TAXONOMY-SWEEPS.md.
- Engine: Beexly/Sports main @ bb2542e, code + shipped artifacts, three lineages separated. Full detail: ENGINE-SIGNAL-REALITY.md.

## The three answers

**1. Were the books aligned to the engine? No.** The book corpus is genuinely ingested and gates the reasoning engine at the equation level (a validated-equation gate), but NO book-derived situational quantity reaches any signal or sim input. The sims' situational constants (circadian EPA bands, glycogen multipliers, bye +0.012) carry no corpus provenance in code — nobody can point at the book and page any of them came from. The library and the engine run side by side; the library was never made the source of the engine's situational numbers.

**2. Is every NFL signal accounted for? No — and it depends which "engine" you mean.** There are three lineages and they disagree:
- The **sovereign sims (v61)** are the real thing: rest days with real nflverse values, time zones and body-clock bands, altitude, real per-game weather, roof/surface, divisional flag, primetime term, referee crews, injuries by position group, pace, venue-modeled home field, fatigue/contact load, coaching-tree scheme joins. The doctrine holds here, enforced by a firewall that errors if a bookmaker key touches Stages 0-4.
- The **26-layer packets** implement the doctrine on paper (market weight 0.05, applied last) but the dynamic builder defaults half its inputs: rest differential never set (0.0), timezone delta 0.0, precipitation unset, referee a default ID, cluster injuries 1, schemes unset — so **every game computes as Shanahan wide-zone vs Cover-4**, and weather is two dome-flag constants. L05's "contract milestone incentive" is the constant 0.012; L10's return-to-play factor is the constant 0.94; L22's "separation & YAC" is arithmetic on EPA, not tracking data.
- The **shipped slate board** inverts the doctrine outright. bayes.py line 15: "The prior ALWAYS comes from a real market price... never from a model feeling." The shipped emitter never passes ingested_signals at all, so on every board candidate the posterior IS the de-vigged ESPN moneyline. On the artifact that ships, the market is not a small input. It is the only number.

**3. NBA? There is no NBA engine in any production path** — one pick'em kernel and one fixture JSON. NBA rest/travel/schedule signals are absent because there is nothing for them to live in. The books' rest/travel evidence is actually NBA-schedule-native (arXiv rest-differential work), and the physiology stock is soccer-study-heavy — both are transfer paths into a build that does not exist yet.

## Coverage table

Books = situational rows / equations rows (Q = the books quantify it). Sweeps = corpus records (M = method/dataset attached). Engine = Sims v61 / 26-layer / Shipped board.

| Signal family | Books | Sweeps | Engine |
|---|---|---|---|
| Injuries & availability | 2062 / big, Q | 1119, M | Wired / partial / OL-only |
| Streaks, momentum, psychology | 1490 / 152 Q | thin | Absent / absent / absent |
| Pace & style matchup | 609 / Q | deep | Wired / default scheme / no |
| Weather | 528 / noise-heavy, no quantified adjustment in stock | present | Wired real data / dome constants / named gap |
| Coaching & scheme | 475 / Q | deep (coverage 631) | Wired FTN / default Cover-4 / no |
| Fatigue & workload | 434 / Q | moderate | Wired (glycogen/contact) / const / no |
| Market signals | 391 / Q | deep | Firewalled / 0.05 last / ONLY input |
| Sleep & circadian | 207 / 24 Q (Hooper index) | ZERO genuine | Wired TZ bands / 0.0 delta / no |
| Lineup continuity | 190 / thin | moderate | partial / 1 / continuity index |
| Strength of schedule / ratings | 189 / Q | deep | Wired / wired / no |
| Nutrition & recovery | 171 / 13 Q | ONE genuine record | Label only; no data anywhere |
| Chance quality (xG/EPA family) | 157 / Q | EPA 1196, M | Wired / EPA arithmetic / EPA facets |
| Situational spots (generic) | 134 / 4 Q | revenge 5, lookahead 6, narrative only | Primetime wired in sims; revenge = an X-overlay boolean |
| Venue & environment | 133 / thin | dome splits 2, surface dataset 1 | Wired / constants / no |
| Home advantage | 111 / Q | present | Wired acoustic model / wired / no |
| Aging & experience | 103 / Q | thin | Absent everywhere |
| Officiating | 99 / Q (Congelio code p.111) | penalty splits 45; crew tendencies ONE record | Wired crews in sims / default ID / no |
| Playoffs | 81 / thin | present | n/a |
| In-game state | 79 / Q | deep | Wired / wired / refused (WP ships null) |
| Equipment & ball | 60 / thin | ~2, not performance | Absent |
| Recovery physiology | 52 / thin | thin | Partial (fatigue model) |
| Special teams | 51 / thin | ST EPA 74, drive-start 74, fair-catch ONE | COMPUTED NOWHERE (0 code hits) |
| Luck & variance | 50 / Q (Cowan Lambda) | moderate | partial |
| Player impact (RAPM family) | 50 / Q (NBA/NHL-native) | perf/difficulty 67, M | Not as RAPM; EPA facets only |
| Turnovers | 44 / thin | present | Wired via PBP |
| Rest & schedule density | 25 / ZERO equations | net-rest ledger, M (sfdata9ers) | Wired real values / 0.0 default / no |
| Front office / draft | 20 / thin | n/a | n/a |
| Divisional & rivalry | 11 / 1 | divisional thin; rivalry 7 mention-only | Divisional flag wired in sims / - / - ; rivalry ABSENT |
| Travel (situational sense) | 6 / 2 Q | ZERO genuine records | Travel DISTANCE absent; TZ wired in sims only |
| Day/night scheduling | 3 / 0 | thin | Primetime term only |
| Contract motivation / tanking | 2 / 0 (assumed effects) | ZERO (contract-year) | One constant (0.012) in L05 |

Residual honesty: 92.8% of situational rows and 919k equations rows matched no family — sampled and clustered: general methods text and vintage narrative prose, no large hidden family. Probes for altitude adjustments, heat stress, surface effects, doping, media pressure, genetics in the book stock returned zero: confirmed absences, not misses.

## The gap list, ranked

1. **The shipped board is a market echo.** Posterior = de-vigged ESPN moneyline on every candidate because the emitter never passes the signals. This is the 2026-10-23 failure mode, still live in the shipping artifact while the sims do it right.
2. **The books were never wired as the source.** Engine situational constants have no book provenance. The fix is a provenance pass: every situational constant in v61 and the layers gets a book/page citation from the masters, or gets flagged as unsourced and re-derived.
3. **The 26-layer builder computes a fictional game.** Rest 0.0, TZ 0.0, default referee, default schemes for both teams, constant weather. Any packet built through it carries those defaults silently.
4. **Built, never called.** NGS separation / RYOE / time-to-throw loaders, Action Network dispersion, Firecrawl practice reports (DNP), ESPN injury digest, presser/coach-speak digest — all written, none with a production caller. Nemotron vision tracking is ingested at likelihood ratio 1.0: weight zero, by its own comment.
5. **Absent everywhere — no lineage computes them:** travel distance, rivalry, lookahead/sandwich spots, momentum/streaks, aging curves, crowd data, sleep data, nutrition data, and the special-teams trio (ST EPA, drive-start value, fair-catch EP — zero code hits; the sweeps flagged this as the cheapest fix in the whole system and it is still true).
6. **The library itself is thin where Garrett pointed:** divisional/rivalry is 11 situational rows and 1 equation in the entire book stock; rest has 25 rows and ZERO equations (the content lives in arXiv papers, not the books); there is NO quantified weather or altitude/turf/dome adjustment anywhere in the book stock despite large raw counts (physics noise). The sweeps are blind in the same places: zero genuine travel, sleep, or contract-year records; nutrition is one explainer post. Garrett named rest, nutrition, travel, divisional, and rivalry from his own knowledge — neither the books nor the sweeps had fed them to anyone.
7. **NBA does not exist as an engine.** Every NBA signal discussion is moot until there is a production NBA path; the books' best rest/travel evidence is NBA-native and waiting.

## What is genuinely solid

- v61 sims: the weekly-cycle layers run on real data with the market firewalled out until last. This is the doctrine, working.
- The books quantify: ratings, markets, player impact (RAPM), game state, home advantage, luck, injuries, workload/recovery. The FINDING-TO-MATH-MAP (2026-11-28) already ties the top of this shelf to the sweep findings.
- The sweeps are deep where the public analytics lane lives: EPA family, coverage, QB pressure, injuries — plus two genuinely novel assets: the net-rest ledger (@sfdata9ers) and the special-teams trilogy.

## Method and limits

Keyword-cluster classification (families flagged in the taxonomy where physics/ML senses inflate counts — weather, momentum, continuity, scheme). Sweeps counts are regex over title/summary/ETV/metrics fields with manual genuineness filtering on the mandated-eight. Engine verdicts are from code read on main @ bb2542e; apps/ inventoried, not deep-read; generated *_engine.py modules not individually read (the claim is: no caller path from them to the four real entry points was found). Full evidence in the three companion files in this folder.
