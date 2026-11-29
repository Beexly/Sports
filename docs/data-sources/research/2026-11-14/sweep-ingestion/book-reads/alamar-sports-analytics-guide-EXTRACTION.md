# Extraction Dossier: Alamar, "Sports Analytics: A Guide for Coaches, Managers, and Other Decision Makers" (2013)

## Bibliographic identity (from the document itself)

- Title: Sports Analytics: A Guide for Coaches, Managers, and Other Decision Makers
- Author: Benjamin C. Alamar (foreword by Dean Oliver)
- Publisher: Columbia University Press, New York. Copyright 2013 Benjamin C. Alamar. ISBN 978-0-231-16292-0 (cloth), E-ISBN 978-0-231-53525-0. Library of Congress 2012047188, GV741.A34 2013. This is the first (and only) edition.
- Author background as documented in the foreword: economist; quantitative analyst for the Seattle SuperSonics (succeeded Dean Oliver in Seattle; the team became the Oklahoma City Thunder in 2008); co-builder with Oliver of ESPN's Total Quarterback Rating (QBR).
- Source tonight: Garrett's upload, a calibre (1.23.0) ebook conversion, 139 PDF pages. Text extracted entire (4,022 lines).

## Completeness verdict

COMPLETE as an ebook. All nine chapters are present in full, plus Foreword, Acknowledgments, Notes (organised by chapter), and Index (the file ends with the index entry "Woolner, Keith, 33"). Two extraction caveats, both properties of the calibre conversion rather than missing content: (1) several tables survive only as captions - Table 4.1 (examples of new metrics), Table 5.1's full layout, and Table 6.1 (sack rates by number of rushers) have their numeric cell values absent from the text layer, though the surrounding prose reports the key figures for Tables 5.1 and 6.1; (2) the ebook carries no printed page numbers, so cites below are by chapter, which is how the book's own Notes are organised.

## The framework (Chapter 1)

Definition (Ch. 1): sports analytics is "the management of structured historical data, the application of predictive analytic models that utilize that data, and the use of information systems to inform decision makers and enable them to help their organizations in gaining a competitive advantage on the field of play." The three components - data management, analytic models, information systems - plus a fourth element, leadership, form the book's framework (Figure 1.1). Two goals for any program: (1) save the decision maker time; (2) provide novel insight. Models "provide information; they do not make decisions."

Empirical backbone: the Sports Analytics Use Survey (SAUS), 27 respondents from NFL, MLB, NBA and English Premier League teams (Ch. 1, restated throughout):
- 60 percent of respondents use five or more information sources regularly.
- Only 31.3 percent report all data centralized; another 31.3 percent report only some data centralized.
- Access to most data is dependent on one person at 43.7 percent of teams; nearly all teams report some data dependent on one person (Ch. 2 gives "over 90 percent" for at least some data).
- Only 31.3 percent report data are always checked for errors.
- 37.5 percent have no dedicated database programmer on the sport side; only 12.5 percent have more than two.
- 20 percent have no statistical analyst; 66.6 percent employ one or two.
- Only 13 percent strongly agree they have a clear process for hiring analytic personnel; 14 percent for evaluating them; over 40 percent disagree with both.
- 40 percent report analytic resources not in line with, or neutral toward, the team's strategic plan; only 27 percent strongly agree they are in line.
- Only 31 percent say different departments have easy access to one another's data.
Worked example of the integration problem (Ch. 1): the Celtics drafted Rajon Rondo 21st in 2006 partly because they identified guard rebounding as undervalued; and a 2011 draft prospect for whom decision makers found forty different hundred-yard dash times ranging from 4.62 to 4.82 seconds (Ch. 2) - the "one version of the truth" argument in one number.

## Chapter 2 - Data and Data Management

Three principles, in dependency order: standardization, centralization, integration. Standardization starts from a data inventory: for each variable a standard name, a description, and a standard form (worked example: "Player" = "Lastname, First-name"). Identification hazard: from 1991 to 1996 there were three NFL players named James Williams, two of them James E. Williams, plus a fourth from 2000 to 2003.
Data quality numbers: approximately 59 percent of spreadsheets used for significant business practices contain errors (cited survey); only 31 percent of SAUS respondents always check data. Table 2.3's error-checking parable: play-by-play shows Jacksonville rushing for 12 yards on second-and-ten yet facing third-and-eight - one of down/distance, yards gained, or an unrecorded event must be wrong, and downstream situational splits inherit the error if unchecked.
Integration's showcase synergy is injuries (linking scouting, medical, performance, video) - flagged publicly by Daryl Morey and Mark Cuban as an open problem; the data exist in most organisations but are never assembled.
Implementation routes: build in-house, consultants, or off-the-shelf. Keith Woolner's Cleveland Indians system "totally spoiled us" (user quote). Counter-case: Seattle hired engineer Rich Cho in 1998 to build its database; Cho moved up, nobody maintained the system, and by Sam Presti's arrival in 2007 it needed overhaul or replacement. Rule: a data system is an ongoing process, not a one-time investment. Compliance is a leadership problem - the unnamed NFL defensive coordinator who refused to file practice reports into the shared system ("if that SOB wants my input, he can come ask for it").

## Chapter 3 - Data and Information

Thesis: raw data, quantitative or qualitative, are not information; context is the transformation. Cases:
- Kevin Durant, 3 Nov 2010 vs the Clippers: 0-for-10 on threes in the game a scout attended; in context, 36 percent from three that season outside that game, league scoring leader, over 1.4 points per shot attempt.
- Stats LLC SportVu (presented MIT Sloan 2011): six cameras, 25 observations per second, 72,000 observations per 48-minute game, 5.9 million per team per season - useless raw. A processed split (Durant's shooting percentage roughly doubled on two or fewer dribbles) is still misleading without shot-distance and fast-break context: the two averages "measure entirely different skills."
- Scouting reports are raw data by nature. Unstructured data routes: impose structure (graded scouting fields plus a free-form section - the flexibility must be designed in, or observations like a player nursing an apparently minor injury have nowhere to go) and text analytics (e.g., contradictory scouting reports resolved against structured context: most negative reports came from early-start games).

## Chapter 4 - Predictive Analytics and Metrics

Doctrine: analysis reduces risk; it never eliminates it, and a number is not an exact measurement but an uncertainty reduction. Cases:
- USOC resource allocation: whether "the next $1,000" on athlete A beats athlete B. Worked projection: a sprinter who ran 12.1 s at 15 and 10.3 s at 17 projects to about 10.6 s at just over 18 (next Olympics, not medal contention against a medal time projected from forty years of data) and sub-10 s at 22, still short - fund or fix the program, with evidence.
- Dean Oliver's quantification of "chemistry" as teammate skill-set fit - the template for attacking intangibles ("makes his teammates better", "great leader", "hustles", "coachable"): ask what the word means, then measure that.
- Batting average vs OBP: the better measure created exploitable value precisely because the market had not adopted it.
- 2008 SuperSonics draft question (Alamar was their quantitative analyst): using twenty NBA seasons, a top-level point guard carried more long-term value than a top-level center for building a championship team.
- Coach-hiring case (unnamed NFL team): define "successful head coach" first, assemble twenty seasons of candidate-background data, build a grading scale over the background elements with significant effects; judged by process quality, not the hire's outcome.
The Five Questions for every analysis (verbatim): (1) What was the thought process that led to the analysis? (2) What is the context of the result? (3) How much uncertainty is in the analysis? (4) How does the result inform the decision-making process? (5) How can we further reduce the uncertainty?
Uncertainty worked example: two running backs, both 3.4 yards per carry; at 50 carries the 95 percent range is 1.8 to 5 yards; at 10 carries it is -0.2 to 7. Same point estimate, entirely different decisions. Context worked example: a left tackle allowing a sack on 1 of 100 pass plays vs your own at 1 of 50 is not comparable once you learn the first figure is conditioned on a 2.5-second time to throw and your quarterback averages 3.2 seconds.

## Chapter 5 - New Metrics

Metric creation as a four-phase process: opportunity, survey, analysis, communication.
Worked example, Hollinger's PER: survey found per-game stats incomparable across players (minutes/opportunity ignored) and across statistics (no common unit for a rebound vs two points vs a foul). The construction insight: classify contributions as positive or negative - field-goal attempts count as a negative because a player who needs more attempts for the same points consumes more team resources - yielding an efficiency framework per possession, corrected for minutes and pace, with league average pinned at 15. Missing-data workaround: missed shots while a player was on court (rebound opportunities) had to be estimated.
Communication is where metrics live or die: scale and context determine interpretability. 2011-12 Spurs centers: Blair 9.5 pts / 5.5 reb / 1.2 ast on 53.4 percent shooting vs Splitter 9.3 / 5.2 / 1.1 on 61.8 percent - raw stats give no verdict; PER gives Splitter 20.5 vs Blair 17.6. In position context (centers averaged PER 17, guards 15; 78 percent of centers fell between 14.2 and 19.6 vs 64 percent of guards), Splitter sits at the 88th percentile of centers, Blair the 58th. Age context nearly reverses the long-term read: Splitter (27) is at the 84th percentile for his age, Blair (22) at the 76th for his.
Second case, Alamar's own passing metric for the 2008 draft: assists are subjective (the January 1997 game where a scorekeeper gifted Nick Van Exel 23 assists, still the official record) and only count made shots. His metric: change in team shooting percentage on shots off a player's passes, adjusted for shot distance, hand-collected from film. Russell Westbrook rated above UCLA teammate Darren Collison and just below Derrick Rose, comparable to Jason Kidd and Steve Nash - evidence used in drafting a shooting guard as a point guard.

## Chapter 6 - Information Systems

The baseline system is the magnet board: 15 to 20 hours to set up, 1 to 2 hours per week to maintain, static, shallow, and a security problem (curtains and locked rooms). The contrast case is Stats LLC's ICE system (New Orleans Saints, Minnesota Timberwolves, Toronto Raptors, Milwaukee Bucks): real-time, interactive, access-controlled.
Design vocabulary: information sets (everything a decision actually draws on, including team needs and coaching input, not just stats); KPIs as the highest-value metrics; layered dashboards - overview dashboard to personnel dashboard to individual player page (Figure 6.2) - with an explicit warning that overview overload defeats the purpose. Presentation changes conclusions: sack rates grouped by number of rushers (Figure 6.3) make the Dolphins' six-rusher spike jump out but do not scale to 32 teams; grouped by team (Figure 6.4) they scale but hide the league comparison. Interactivity is the point: model a quarterback trade across a five-year cap horizon inside the system, or the decision does not get modelled at all.

## Chapter 7 - Analytics in the Organization: Innovation and Implementation

The book's most original chapter. Analysts fail not on quality but on adoption: an NBA analyst's validated new data source went two seasons without uptake; an MLB analyst's new pitching metric sat in the weekly report for three months before a personnel staffer asked whether any metric measured exactly what it measured. Prescription: treat every analytic product as an innovation to be sold, in four phases - creative, prototyping (low-cost, quick, engaging; the NBA analyst used trial quiz software with scores enabled), engagement (turn one decision maker into an advocate; the quiz spread through the personnel department by competition before lunch), build (with a feedback loop that verifies actual use, formal or informal). Skipping prototyping and engagement to go straight from creative to build is the named failure mode.
Implementation doctrine: end data silos by leadership action (data as shared resource, not power); predictive tools integrate only through repeated, purposeful use in real decisions; information systems require habit change led from the top. Case: the St. Louis Cardinals resolved the scout-vs-analyst draft war by hiring decision-analysis consultants to build one process in which every input's path into the single draft list was visible to all parties - transparency about influence realigned incentives.

## Chapter 8 - A Blueprint for Analytic Success

Analytics must inform and monitor a three-to-five-year strategy. Worked blueprint: a small-market MLB executive after a hundred-loss season, strategy = build a pitching pool through the farm system to staff the club and trade for hitting; each strategic element is mapped to its data-management, predictive-model, and information-system components, with KPIs and season-by-season benchmarks worked backward from the championship target and monitored on the overview dashboard.
Five principles, in the book's order: (1) Know the foundation (inventory what exists - the example NBA team finds box-score-only metrics and siloed data); (2) Think big (design the unconstrained ideal first); (3) Think organizationally (map information flow and departmental barriers); (4) Define the goals (strategic vs technical, short vs long term, plotted as a roadmap; the example team's four strategic goals: better drafting, better in-game decision making, undervalued athletes, leaguewide trend vision); (5) Have no fear (ship the imperfect model on deadline - a draft model launched in January has a three-month window before draft work begins; a smaller model delivered beats a perfect one deferred a year).

## Chapter 9 - Building and Managing an Analytic Team

Hiring problem: decision makers cannot evaluate skills they do not have (the recurring interview question: "So what are you going to do if we hire you?"). Instruments: peer-reviewed publication as a vetting signal; an analytic review board of outside professionals and academics that vets candidates, reviews staff work once or twice a year in peer-review fashion, and gives isolated analysts a sounding board - the Philadelphia Eagles used Wharton professors this way while ramping up. Evaluation cannot wait for outcomes: four or five years of rare personnel decisions cannot distinguish a good model from a lucky one.
Structures: centralized ACE (analytic center of excellence) - the default for a one-to-two-person start, with consultation and standardization benefits and an isolation risk (the San Francisco 49ers' ACE eventually put an analyst in the booth during games); decentralized - embedded analysts gain trust and sport knowledge (Roland Beech with the Dallas Mavericks coaching staff) at the cost of consistency and cross-talk; hybrid - rotations (two months personnel, two months coaching, two months analytics) capture both at moderate staff size. Closing principle: analytic silos waste the investment exactly as data silos do.

## Tags for GSE

- IMPLEMENTATION (customer-facing reporting): the Chapter 6 layering rule - overview to personnel to player page, KPIs only at the top, overload explicitly warned against - is a ready-made spec for GSE's member-facing dashboards and 360 cards: one screen of highest-value numbers, drill-down behind it, every figure traceable to the same underlying store ("one version of the truth").
- IMPLEMENTATION (metric publication): Chapter 5's communication phase is a checklist GSE can apply to every published metric: state what it measures, how it differs from the incumbent measure, pin a recognisable scale (PER's fixed 15; percentile reporting as the low-friction alternative), and always report position and age context - the Splitter/Blair reversal (raw stats tie, PER separates, age context re-tightens) is the canonical example of why a bare number misleads subscribers.
- TRANSFER: the Five Questions (Ch. 4) are an audit script for GSE's own published analysis: thought process, context, uncertainty, decision fit, further reduction. The two-backs example (3.4 yards per carry at n=50 vs n=10 giving 95 percent ranges of 1.8-5 vs -0.2-7) is the cleanest short statement of why GSE reports intervals, not points.
- TRANSFER: Chapter 7's adoption model (creative, prototyping, engagement, build, with a use-verification feedback loop) maps directly onto GSE's internal problem of getting engine outputs actually consumed by the content operation; the three-months-unnoticed metric is the failure mode to instrument against.
- TRANSFER: Chapter 2's data-quality doctrine (59 percent of business spreadsheets contain errors; the second-and-ten/third-and-eight play-by-play inconsistency) supports GSE's existing ingestion checks with a citable practitioner source.
- CONTEXT-ONLY: the SAUS percentages are a 2013 snapshot of pro-team practice, useful as a baseline for how far the industry has moved, not as current fact.

## Honest scope note

This is a practitioner guide written for decision makers, and its depth is managerial, not technical: there is not a single regression formula, model specification, or line of code in the book; PER's formula is described qualitatively and never printed; Chapter 4's Table 4.1 (its one gesture at a metric catalogue) does not survive the ebook text layer. Its evidence is anecdote plus one small survey (n = 27, self-selected). What it does better than any technical text in tonight's intake is the organisational half of analytics - data governance, adoption, hiring, and strategy alignment - from an author who held the analyst job in an NBA front office. Grade: shallow on methods, genuinely deep on implementation; cite it for process, never for technique.
