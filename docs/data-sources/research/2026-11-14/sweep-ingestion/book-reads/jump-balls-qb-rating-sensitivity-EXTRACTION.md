# Extraction Dossier: Jump Balls, Rating Falls, and Elite Status - A Sensitivity Analysis of Three Quarterback Rating Statistics (Albert and Angelis)

## Bibliographic identity

- Title: Jump balls, rating falls, and elite status: A sensitivity analysis of three quarterback rating statistics
- Authors: Laura A. Albert (University of Wisconsin-Madison) and John N. Angelis (Elizabethtown College), per the title block (p. 1).
- Venue and form: the document prints no journal or proceedings name anywhere in its 19 pages. It is a proceedings-format manuscript (the PDF was produced from a Word proceedings template; PDF creation stamp 16 October 2019), circulated as ResearchGate publication 336889678. Internal evidence dates the drafting earlier than the posting: the web references are stamped "Accessed on 28 November 2016" (p. 18), so the analysis was written in or after late 2016. Treat it as an author-circulated manuscript, not a journal article whose venue can be cited from the document itself.
- Sport and subject: NFL quarterback rating statistics - how much a rating's rankings move when its input statistics move by amounts that luck alone can produce.
- Source: Garrett's upload (ResearchGate full text).
- Local files: links-2026-11-28/jump-balls-qb-rating-sensitivity.pdf (286,042 bytes, 19 pages, A4); text/jump-balls-qb-rating-sensitivity.txt (981 lines, 36,865 characters, full text layer read entire).

## The question, precisely

Rating systems are built to rank quarterbacks, but their inputs (touchdowns, interceptions, completions, sacks) are partly random events outside the quarterback's control. The paper's motivating exhibit (p. 4): Barnwell (2012) found that more than 40 percent of Michael Vick's interceptions across his last 13 starts came from tipped balls, deflected either at the line of scrimmage or off his own receivers - "jump balls" that could as easily have been a completion or a touchdown. The supporting persistence evidence (pp. 2-3, from Berri and Burke 2012): only 15 percent of a quarterback's current rating is determined by his previous season's rating, and the share of current-season performance explained by the previous season is 31.1 percent for completion percentage, 10.1 percent for touchdowns per attempt, and 0.6 percent for interceptions per attempt (quarterbacks, 1998-2010). Interceptions, in other words, are nearly unpredictable year to year, yet every major rating consumes them as if they were skill.

The paper asks: if a team's passing totals shift by luck-sized amounts, how far do its ratings and rankings travel, and can that travel cross the line between "elite" and "mediocre"?

## The three statistics (formulas as printed, p. 7)

All three are summarized from Winston (2009), Mathletics.

1. Traditional rating (Smith, 1971 - the NFL passer rating): (100 / 6) x [ 5 ((COMP/ATT) - 0.3) + 20 (TD/ATT) + (2.375 - 25 (INT/ATT)) + 0.25 ((YDS/ATT) - 3) ]. Note it contains no sack term at all.
2. Burke rating (Brian Burke): 1.543 (YDS - SKYD) / (ATT - SK) + 50.0957 (INT / ATT). Reproduced exactly as printed, including the plus sign on the interception term, which as printed would raise the rating with more interceptions; this is almost certainly a sign error in the paper's printing, and it does not affect the paper's results because the study counts rank movements in either direction (see Honest scope).
3. Wages of Wins rating (the Berri QB Score, Berri, Schmidt and Brook 2007): YDS - 3 (ATT + SK) - 30 (INT).

## Method (Section 2, pp. 7-8)

- Data: team passing-offense season totals for all 32 NFL teams, 2002-2015 (14 seasons, every team-season a full 16 games). Inputs: attempts (ATT), completions (COMP), passing yards (YDS), interceptions (INT), touchdown passes (TD), sacks (SK), sack yards lost (SKYD). The unit is the team passing offense, not the individual quarterback, for two stated reasons (p. 6): one quarterback makes nearly every attempt for most teams, so team totals proxy the passer; and the three ratings live on different scales, so raw rating changes are not comparable across systems while rank changes are.
- Perturbations, one input family at a time, at three magnitudes each: 1, 3, and 5 additional touchdowns (TD+1, TD+3, TD+5); 1, 3, and 5 fewer interceptions (INT-1, INT-3, INT-5); 1, 3, and 5 additional sacks (SK+1, SK+3, SK+5); and a 1, 3, and 5 percent increase in completion rate (Comp+1%, Comp+3%, Comp+5%).
- Perturbation bookkeeping (p. 7): one additional touchdown is one extra completed pass and one extra attempt, with yards equal to the team's average yards per completion. One fewer interception is one fewer attempt. Sacks are handled as offensive plays lost: a sack change does not alter attempts or completions (it moves ATT - SK in the Burke denominator and ATT + SK in Wages of Wins). A completion-rate increase converts existing incompletions into completions at the team's average yards per completion; a 1 percent increase is about 5 passes over a season, 5 percent about 25 completions, roughly 1.5 more completions per game.
- The magnitudes are calibrated to one bad or lucky game: "1 game out of 16 can account for five additional touchdowns, interceptions, or sacks" (pp. 5-6). A further anchor (p. 3): Alamar and Weinstein-Gould (2008) found losing one offensive lineman cost a team 3 percent of its completed passes - the same size as the Comp+3% scenario, from a single non-quarterback event.
- Protocol: perturb one team at a time, recompute that team's rating against the other 31 teams' unchanged ratings, and count the rank positions it crosses. Sum the rank changes across all 32 teams for each season, then average across the 14 seasons. The distribution of rank changes was approximately normal, so pairwise differences between ratings were tested with Student t-tests assuming pooled variance, one-sided, at the 0.05 level (p. 8).
- Case-study layer (Section 4): the top 9 passing teams of 2009 under plus/minus 3 interceptions, with "elite" defined as a top-6 ranking (the Pro Bowl takes roughly the top 3 per conference) and rank 7 or lower flagged non-elite; then two named quarterbacks, Tony Romo (2009) and Peyton Manning (2005-2010 focus).

## Full results

### Average total rank changes per year, summed across 32 teams (Table 1, p. 8)

Standard deviations in parentheses, as printed.

- TD+1: Traditional 17.9 (6.6), Burke 2.7 (1.7), Wages of Wins 3.9 (1.7)
- TD+3: Traditional 48.1 (14.1), Burke 7.8 (3.3), Wages of Wins 12.3 (4.0)
- TD+5: Traditional 60.2 (16.8), Burke 13.1 (3.8), Wages of Wins 21.3 (6.1)
- INT-1: Traditional 24.6 (7.1), Burke 17.0 (4.6), Wages of Wins 15.4 (4.7)
- INT-3: Traditional 65.7 (12.9), Burke 64.2 (32.7), Wages of Wins 51.1 (9.6)
- INT-5: Traditional 108.2 (20.4), Burke 97.1 (24.2), Wages of Wins 82.5 (14.4)
- SK+1: Traditional 0.0 (0.0), Burke 5.6 (2.6), Wages of Wins 1.5 (1.1)
- SK+3: Traditional 0.0 (0.0), Burke 15.6 (5.3), Wages of Wins 4.3 (1.8)
- SK+5: Traditional 0.0 (0.0), Burke 27.8 (5.5), Wages of Wins 7.2 (3.0)
- Comp+1%: Traditional 21.7 (6.9), Burke 15.7 (4.8), Wages of Wins 18.4 (5.7)
- Comp+3%: Traditional 56.4 (11.0), Burke 50.4 (11.8), Wages of Wins 55.6 (11.9)
- Comp+5%: Traditional 91.7 (15.6), Burke 84.8 (16.7), Wages of Wins 90.9 (17.9)

How to read these: divide by 32 for the average team's movement. Five fewer interceptions moves the average team about 3.4 spots in the Traditional rating (108.2 total; the paper's own gloss, p. 6: "3 spots for average team"), 3.0 in Burke, 2.6 in Wages of Wins. One additional touchdown in the Traditional rating produces 17.9 total rank changes, which the paper converts to a per-quarterback statement (p. 6): a quarterback has a greater than 50 percent chance to move up one spot in the rankings by throwing one more touchdown all season. A 3 percent completion-rate increase - one more catch per game - produces 56.4, 50.4, and 55.6 total rank changes, about 1.7 spots for the average team in every system.

The Traditional rating's sack row is exactly 0.0 at every magnitude, not approximately: sacks never enter its formula, so no sack perturbation can move it. The authors count this as a defect, not a virtue (p. 10): it "does not account for potential passing plays that were lost."

### Maximum rank change for a single team (Table 2, p. 9)

Across all 32 teams, the largest single-team swings come from interceptions: under INT-5 the maximum move is 12 places (Traditional), 8 (Burke), 9 (Wages of Wins). Under Comp+5% the maxima are 10, 7, and 10; under TD+5, 8, 3, and 4; under SK+5, 0, 4, and 2.

Restricted to the top 8 teams (the elite band), maxima shrink but do not vanish: under INT-5 a top-8 team can move 4 places (Traditional), 6 (Burke), or 5 (Wages of Wins); under INT-3, 4, 5, and 4. The paper's conclusion from this table (p. 9): "a quarterback's elite status could be lost based on dropped passes (leading to fewer touchdowns and completions) and tipped balls (leading to interceptions)."

### Which differences are statistically significant (Table 3, pp. 10 and 13-14)

- Touchdowns (all three magnitudes) and interceptions (all three): the Traditional rating is significantly more sensitive than both Burke and Wages of Wins. At TD+3 and TD+5, Wages of Wins is also significantly more sensitive than Burke.
- Sacks (all three magnitudes): Burke is significantly more sensitive than both others, and Wages of Wins is significantly more sensitive than Traditional (whose sensitivity is identically zero).
- Completions (all three magnitudes): no significant differences among the three ratings. Every system is completion-fragile to about the same degree.

### The cross-sensitivity yardstick (pp. 11-12) - TRANSFER

The paper's one normative result. Using 2011 league rates, five sacks cost about 6.75 yards per sack, roughly the same yardage as losing five pass attempts (6.5 yards per attempt) but less than losing five completions (11.5 yards per completion). So a well-built rating should be about as sensitive to five additional touchdowns as to a 1 percent completion increase (with a note that a touchdown also carries 6-8 points), and less sensitive to five additional sacks than to five additional touchdowns. Judged against that yardstick: Wages of Wins, and Burke to a lesser extent, are internally consistent across touchdowns, completions, and sacks. The Traditional rating fails both ends - too sensitive to touchdowns, and not sensitive at all to sacks.

### Case studies: where elite status actually flips (Section 4, pp. 12-15)

2009 top 9 (Table 4, p. 15). The top 9 passing teams of 2009 averaged 12.1 interceptions (standard deviation 4.1), so plus/minus 3 is well inside one season's luck range. Findings (pp. 12-13): the top 4 are comparatively stable - the largest top-4 fall under INT+3 is New Orleans from 2nd to 5th (Wages of Wins), and the largest rise is Dallas moving 2 places (Wages of Wins, INT-3). Teams ranked 5 through 9 are not stable: under INT-3 in the Traditional rating, Indianapolis jumps from 9th to 5th, and every team ranked 6th or worse in the Traditional rating can reach 5th with three fewer interceptions. Elite membership at the margin is a function of the interception draw.

Tony Romo, 2009 (Table 5, p. 15). Base case: rating 96.1, rank 5 (Traditional); 138.6, rank 3 (Burke); 2265, rank 4 (Wages of Wins) - elite in all three. With three additional interceptions: 93.8, rank 9 (Traditional); 134.8, rank 5 (Burke); 2175, rank 6 (Wages of Wins). Three tipped balls falling the other way cost him four places and his elite status in the Traditional rating, and drop him to the edge of it in the other two.

Peyton Manning, 2005-2010 (Table 6, pp. 14-15). Manning averaged 13 interceptions over 2005-2010 (high 17, low 9). With three fewer interceptions each year, his elite status "is never questioned." Ranked first in 2005 and 2006, three more interceptions drop him only to second, and only once (Wages of Wins, 2006). But with three more interceptions in 2008-2010 he is not elite, except under the Traditional rating in 2008 and Wages of Wins in 2010; his actual 2009 season was already non-elite in all three systems at base case (ranks 9, 7, and 8). The authors' verdict (p. 14): "judging quarterbacks by a fixed number of elite slots is not recommended, even when the debate is limited to Pro Bowl level (i.e. top 6)."

The paper is careful about the limit of its own claim (p. 13): "The sensitivity of QB Rating systems does not turn a Tom Brady into a mediocre quarterback." The fragility lives at ranks 5-9, exactly where elite arguments, Pro Bowl selections, and salary consequences live.

### Conclusion (pp. 16-17)

All three systems are quite sensitive to interceptions and completions, less to sacks; the Traditional rating is additionally very sensitive to touchdowns. Because the differences between adjacent quarterbacks are smaller than the movement luck produces, "using QB rating statistics to separate quarterbacks with similar skill sets is inherently flawed." Better data (All-22 tracking, better completion measurement) does not fix this, because touchdowns and interceptions are rare events that stay pivotal in any formula built on them. The open need the authors name: a rating system that separates luck from skill and accounts for play-call selection. One population they flag as unstudied: the "game manager" quarterback, whose low touchdowns and low interceptions cancel out in current systems, leaving his skill unidentified.

## What GSE takes

1. A ready-made robustness audit for any rating GSE publishes - IMPLEMENTATION, target: the QB rating and QB prop workflow. Replicate the protocol on GSE's own QB ratings: perturb each team's (or quarterback's) season inputs one at a time by luck-sized amounts (plus/minus 3 interceptions, plus/minus 5 touchdowns, plus/minus 3 percent completions, plus 5 sacks), recompute, and report the distribution of rank changes alongside the ranking itself. A ranking that ships without its perturbation band is making the exact claim this paper refutes.
2. Interception fragility is quantified, not rhetorical - IMPLEMENTATION, target: QB rating construction and interception-prop reasoning. Interceptions carry 0.6 percent year-to-year explainability (p. 3) and a documented tipped-ball share above 40 percent in the Barnwell sample (p. 4), yet moving five of them swings the average team about 3 ranking spots in every system tested. Any GSE quarterback rating should shrink or downweight raw interception counts, and any interception-prop case built on a short interception run inherits this noise floor.
3. Elite cutoffs need bands, not lines - TRANSFER, target: tier lists and top-N content. The case studies show ranks 5-9 flipping across a top-6 elite line under a plus/minus 3 interception draw, for Romo (5 to 9, Traditional) and for Manning in 2008-2010. GSE tier content should present the elite band as a range with the perturbation that breaks it, not a fixed slot count.
4. The cross-sensitivity yardstick as a design check - TRANSFER, target: composite QB score design. A composite whose response to five touchdowns wildly exceeds its response to a 1 percent completion increase, or that ignores sacks entirely, fails the paper's internal-consistency test (pp. 11-12). The Traditional rating's identically-zero sack sensitivity is the standing example of a structural blind spot: audit every GSE rating for inputs that cannot move it.
5. Team-level rank volatility as the reporting unit - TRANSFER, target: evaluation harness reporting. Because the three ratings live on incomparable scales, the paper compares rank changes rather than rating changes (p. 6). The same move applies when GSE compares rating systems against each other or against market-implied ranks: compare movements in rank under perturbation, not raw score deltas.

## Honest scope note

What this is: a clean, small, fully reproducible sensitivity study. Every number in Tables 1-6 can be recomputed from public season totals and the three printed formulas. Its claims are narrow and its own caveats are stated in the text.

Limits, stated plainly:

- Team level, not player level. Team passing totals absorb backup appearances, quarterback rotations, and garbage-time play-calling; the authors argue the proxy is good for most teams (p. 6) but a two-quarterback season is not a quarterback.
- One input at a time. The perturbations hold everything else fixed, but the inputs are not independent in real football - Stimel (2009), cited on p. 5, showed completion percentage and interception percentage are causally related. The authors explicitly decline causal inference; the rank-change counts are volatility measurements under ceteris paribus, not counterfactual seasons.
- Direction-agnostic counting. A rank change is counted whether the perturbed team rises or falls, and only the perturbed team moves (the other 31 are frozen). The totals therefore measure how crowded the ranking is around each team as much as how much the rating itself moves.
- The survivor-bias caveat is the authors' own (p. 9): a real team whose interception rate soared would bench the quarterback or run more, so the INT-5 scenario overstates what an actual season would record.
- Era and data: 2002-2015 team totals. The passing environment, sack rates, and interception rates of that window are not the current league's, and the three systems studied are legacy formulas. ESPN's Total QBR and EPA-based ratings are mentioned (p. 2) but never subjected to the same test - the paper does not show that modern play-by-play ratings are any less fragile, only that these three are.
- The Burke formula's interception term is printed with a plus sign (p. 7). Read literally it rewards interceptions; the sensible reading is a printing error for a negative term. Because the study counts rank movements in both directions, the sensitivity magnitudes in Tables 1-3 are unaffected, but anyone reimplementing Burke from this paper alone would build it wrong.
- The venue is unverifiable from the document: no journal, conference, or proceedings is named in its pages, and the "elite" threshold (top 6) is a judgment call the authors defend from Pro Bowl selection counts rather than from data.

Nothing here supplies a better rating. Its value is a measurement of how little any box-score rating can mean at the margin, a protocol for proving that about any rating including GSE's own, and three named exhibits (Romo 2009, Manning 2008-2010, the 2009 top 9) where the elite line and the luck line cross.
