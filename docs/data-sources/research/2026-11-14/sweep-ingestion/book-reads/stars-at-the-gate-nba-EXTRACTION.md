# Extraction Dossier: Stars at the Gate: The Impact of Star Power on NBA Gate Revenues

## Bibliographic identity

- Title: Stars at the Gate: The Impact of Star Power on NBA Gate Revenues
- Authors: David J. Berri (California State University-Bakersfield), Martin B. Schmidt (Portland State University), Stacey L. Brook (University of Sioux Falls)
- Venue: Journal of Sports Economics, Vol. 5, No. 1, February 2004, pp. 33-50. DOI 10.1177/1527002503254051.
- Source: publisher PDF (SAGE Journals download stamp: College of William and Mary, 22 October 2007), supplied directly by Garrett 2026-11-29. Read entire: journal pp. 33-50, all four tables, all 25 notes, full reference list.
- Local files: links-2026-11-28/stars-at-the-gate-nba.pdf (151,546 bytes, 19 PDF pages: SAGE cover sheet plus the 18 journal pages); text/stars-at-the-gate-nba.txt (1,016 lines, 69,498 chars).
- Note on the author team: these are the same three authors as the NFL chapter in the 2012 SAGE Handbook of Sports Economics (see the sage-preview-9781526444523 dossier for the two-handbook disambiguation). This 2004 paper is their NBA demand work, not an NFL text.

## The question and the design

The NBA has the worst competitive balance of the four major North American leagues by virtually any measure (p. 34). If fans of bad teams are near-certain of an unwelcome outcome, what keeps demand alive? The paper tests the Hausman and Leonard (1997) hypothesis that star players, rather than team performance, are the draw - and its headline methodological finding is that the answer depends on functional form: the star effect exists in a multiplicative (double-log) revenue model and is invisible in the linear model the literature standardly used.

## Data

- Four seasons, 1992-93 through 1995-96; 108 team-season observations (27 teams x 4 seasons; the 1995-96 expansion teams Vancouver and Toronto are excluded because lagged regressors are unavailable for them, note 6, p. 46).
- Dependent variable: GATE, team gate revenue in $ millions, from Financial World (note 7, p. 46 - the last season Financial World reported gate revenue separately is 1995-96, which is what bounds the sample). Sample mean $20.13M, min $9.90M, max $41.20M, SD $7.67M (Table 1, p. 35). League-average gate rose from $16.5M in 1992-93 to $23.3M in 1995-96, +41% (p. 39).
- Why gate revenue and not attendance: 43 of the 108 team-seasons (40%) sold out every home game, so attendance is capacity-censored and cannot register demand variation; gate revenue varies through price even at capacity (p. 36).

## How star power is measured

- STARVOT: the team's total fan All-Star votes. Starters for the midseason All-Star Game are chosen by fan balloting; the authors obtained votes for the top 10 vote-getters at guard and forward and the top 5 at center, and summed the votes of each team's players (pp. 36-37, note 11). This is deliberately a fan-preference measure of star attraction, against the literature's alternatives: All-Pro selections (Scott et al. 1985), All-Star appearances in at least 50% of career years (Brown et al. 1991), media All-NBA teams (Burdekin and Idson 1991) - of which only Brown et al. had ever found a significant demand effect (p. 36).
- STARVOT sample stats (Table 1): mean 894,482 votes, max 3,176,443, min 0, SD 813,666.
- Four individual superstar dummies, following Hausman and Leonard plus the sample's own vote leaders (p. 37): DMJ (Michael Jordan), DSHAQ (Shaquille O'Neal), DCB (Charles Barkley), DHILL (Grant Hill).

## The model

Team-season OLS of GATE on 19 regressors plus year fixed effects (Eq. 1, p. 39), estimated in two functional forms, with White heteroskedasticity-consistent standard errors:
- Team performance: WINS, WPLAY (playoff wins), WPLAY(-1), WCHM20 (championships in the past 20 years, weighted 20 for last season's title down to 1 for a title 20 years ago, following Berri and Brook 1999; pp. 36, 39), STARVOT, and the four star dummies.
- Franchise: SCAP (stadium capacity), DCAP (dummy, team at capacity - the Shmanske 1998 correction), OLD (stadium age), DEXP5 (expansion team under 5 years old), RSTAB (roster stability: minutes-weighted share of minutes played by returning players, averaged over current and prior seasons, pp. 37, 46 note 14).
- Market: CB (conference competitive balance, the Noll-Scully ratio of actual to ideal SD of winning percentage, Eq. on p. 38; sample mean 2.944), COMPTM (competing major-league teams in the city), POP (MSA population), RYCAP (real per-capita income, cost-of-living adjusted), WHITERATIO (share of team minutes played by White players divided by the White share of city population, following Hoang and Rascher 1999).
- Functional form chosen by the Box-Cox test in Zarembka's (1968) version: with GATE scaled by its geometric mean, residual sum of squares is 4.25 linear vs 3.63 double-log; test statistic 3.74 on chi-square(1), so the double-log model is preferred at the 10% level (note 21, pp. 47-48). The theoretical argument is Rottenberg's (1956): if the value of a win varies with market size, the revenue function cannot be linear; in the log form the marginal value of a win is (GATE/WINS) x elasticity, so wins are worth more to high-revenue teams and exhibit diminishing returns (pp. 39-41).
- Multicollinearity checked: VIF 3.04 for WINS, 1.60 for STARVOT (note 22, p. 48).

## Results, with page cites

Double-log specification (Table 2, p. 42; R-squared .815, adjusted .767, F = 17.038, n = 108):
- WINS elasticity .171 (p = .022); WPLAY .079 (p = .008); WPLAY(-1) .084 (p = .000); WCHM20 .072 (p = .001). All significant, all positive.
- STARVOT elasticity .010 (SE .004, t = 2.474, p = .015): statistically significant at the 5% level, and the smallest elasticity in the model.
- SCAP elasticity .675 (p = .000); OLD -.092 (p = .004); DEXP5 .159 (p = .023); POP .106 (p = .031).
- Not significant: RSTAB (.437), COMPTM (.706), RYCAP (.912), WHITERATIO (.639), CB (.572), DCAP (.115).
- Star dummies: DMJ -.194 (p = .370), DSHAQ .086 (p = .353), DCB -.018 (p = .655) - all insignificant. DHILL -.164 (p = .071): significant at 10% and NEGATIVE - Grant Hill's presence is associated with lower Detroit gate revenue, which the authors attribute to the Pistons winning no playoff game in Hill's first two seasons (p. 41).

Linear specification (Table 3, p. 43; R-squared .760, adjusted .698):
- STARVOT coefficient .000, t = 0.407, p = .685: no star-votes effect at all. This is the paper's central contrast: the linear form used by Scully (1974) and the literature finds no star power; the multiplicative form finds it.
- Wins block still significant (WINS p = .001, WPLAY p = .001, WPLAY(-1) p = .001, WCHM20 p = .003). DHILL again negative and now significant at 5% (-4.378, p = .029). DCAP becomes significant (2.469, p = .044); OLD, DEXP5, POP lose significance. Functional form flips the interpretation of OLD, DEXP5, POP and DCAP as well as STARVOT (p. 41).

Marginal values at sample means (Table 4, p. 44):
- One additional regular-season win: +$83,036.89 of gate revenue on average.
- One additional playoff win: +$587,485.81; one additional lagged playoff win: +$610,632.91; one unit of WCHM20: +$185,771.69.
- One additional All-Star vote: +$0.22. A team needs nearly 370,000 additional votes to match the gate value of one win, and about 15.1 million votes to match 41 wins - nearly 5 times the maximum team vote total in the sample (p. 44). The authors' conclusion: "it is performance on the court, not star power, that attracts the fans in the NBA" (p. 44).
- One additional seat of capacity: +$757.32 (elasticity .675, the largest in the model). One additional year of stadium age: -$112,124.14. One additional resident: +$0.40; moving to a market 1 million people larger is worth $399,503 of revenue and raises the value of a win by $1,648 (pp. 44-45) - the Rottenberg market-size interaction in numbers.

Other findings:
- Competitive balance in the conference (CB) is insignificant in both forms - contrary to Schmidt and Berri's own (2001) MLB result; over this short window, NBA fans do not respond to conference balance (pp. 42-43).
- Roster stability, per-capita income, competing teams, and the racial-match ratio are insignificant in both forms (p. 41-42).
- Pricing test: adding ATTEND as a regressor returns a positive, significant coefficient in both forms, so NBA teams are NOT pricing in the inelastic region of demand, contrary to much of the earlier literature (p. 45).
- Robustness caveat the authors flag themselves (note 23, p. 48): in an earlier specification without DCAP, CB and year effects, DSHAQ was positive and significant and DHILL insignificant - the individual-star dummies are specification-fragile, which is why the votes aggregate is the paper's credible star measure.
- Framing numbers from the cited literature: MLB attendance is maximized at a home win probability of about .6 (Knowles et al. 1992) to .66 (Rascher 1999) (p. 34, note 5); Hausman and Leonard (1997) found stars substantially raised television ratings even controlling for team quality (p. 34).

## Home vs road draws: what the paper does NOT do

The estimation is team-season HOME gate revenue against the team's OWN stars. The visiting team's star draw is never estimated. The paper's closing move is to name exactly this as the open question (pp. 45-46): "The true power of star power may lie in the revenue received by the star's opponent... in his ability to enhance attendance on the road. This is certainly a plausible subject for future research." Any road-draw number attributed to this paper would be fabricated; the road effect is a conjecture here, not a result.

## Transfers to GSE

- IMPLEMENTATION (NBA build plan, demand side): the wins-vs-draw decomposition is the paper's usable core. Star power has a real but tiny demand elasticity (.010) against a wins elasticity 17 times larger (.171), and one win is worth roughly 370,000 fan votes at the gate. For an NBA availability/star valuation layer, this prices the two channels separately: a star's absence costs (a) expected wins lost - the dominant term, valued through the wins elasticity, and (b) a direct draw term an order of magnitude smaller. Any NBA model that prices star absence as mostly draw is contradicted by the only clean estimate in this dossier set.
- IMPLEMENTATION (modeling discipline, all sports): the functional-form result is a standing warning for GSE's own demand and valuation regressions. A linear specification reported STARVOT at p = .685 (nothing there); the Box-Cox-preferred multiplicative form reports p = .015. Null results on multiplicative processes (revenue, demand, prices) are not believable until functional form is tested. The paper hands over the exact test (Zarembka-scaled Box-Cox) and its decision values (RSS 4.25 vs 3.63, statistic 3.74).
- TRANSFER (measurement design): STARVOT is the design lesson - measure star power with a fan-preference instrument (All-Star balloting) rather than a performance or media instrument, because the estimand is demand. The modern equivalents (All-Star votes are still published; social and jersey-sales proxies extend it) slot into the same slot in the regression. The paper also shows the failure mode of the alternative: four hand-picked superstar dummies produced one negative "effect" (Hill) and one effect that vanished across specifications (O'Neal, note 23).
- TRANSFER (censoring): when 40% of the sample is at capacity, quantity demanded is unobservable and the paper switches the dependent variable to revenue, which keeps varying through price. The same move applies anywhere GSE models a capped quantity (sellout games, capped DFS contest entries, capped ticket inventory).
- OPEN GAP (named, not filled): the road-draw effect - visiting stars' effect on home gate - is asserted plausible and left unestimated in 2004. A game-level (not team-season) version of this regression is the direct way to estimate it, and it is the natural first demand study inside the NBA build.

## Honest scope note

Four seasons and 108 team-season observations from 1992-96, an era of $20M average gates and Financial World reporting; elasticities are era-specific and should be used as orders of magnitude and signposts, not as current NBA parameters. Aggregation is team-season, so no game-level variation (opponent, day of week, road stars) is identified. The star-votes measure covers only top-10/top-5 vote-getters by position, truncating smaller stars to zero. The headline star result rests on a functional-form choice that the Box-Cox test supports only at the 10% level. Within those limits the paper is careful, self-critical (note 23), and its central qualitative findings - wins dominate draw, star draw is real but small, functional form decides whether you see it - are stated at the strength the evidence carries.
