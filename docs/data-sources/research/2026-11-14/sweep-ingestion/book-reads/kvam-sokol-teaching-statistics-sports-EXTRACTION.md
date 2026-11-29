# Extraction Dossier: Kvam and Sokol, "Teaching Statistics with Sports Examples" (2004)

## Bibliographic identity (from the document itself)

- Title: "Teaching Statistics with Sports Examples"
- Authors: Paul H. Kvam and Joel Sokol, School of Industrial and Systems Engineering, Georgia Institute of Technology (emails pkvam@isye.gatech.edu, jsokol@isye.gatech.edu, printed on p. 1)
- Venue/form: conference paper prepared for INFORMS Denver 2004. The PDF metadata title path reads "file://C:\Kvam\Conferences\INFORMS_Denver2004\KvamSokolSports.htm" and every page footer carries the print stamp "2/22/2004". The file is a print-to-PDF of the authors' HTML version, produced with Acrobat Distiller 6.0 on 22 Feb 2004.
- Source tonight: Garrett's upload, originally hosted on Georgia Tech's ISYE site (www2.isye.gatech.edu/~brani/isyestat/04-21.pdf, Branislava Ivanovic's course pages).
- Length: 11 PDF pages, complete (Introduction through References; the reference list ends on p. 11 with Westfall 1990).

## What the paper is

A pedagogy paper: how to teach an introductory statistics course (Georgia Tech ISYE, textbook Hayter 2002) using sports examples for probability, graphics, Simpson's paradox, regression, logistic regression, and team ratings. Its research content is illustrative rather than novel, but two of its worked examples carry real quantitative findings that outlived the classroom (Sections 6 and 7 below). The paper also contains a small bibliometric fact: for its eight most published sports topics, the Current Index to Statistics lists 230 articles in statistics-related journals between 1960 and 2002, and baseball dominates the count (p. 1, Figure 1).

## Section-by-section extraction

### 1. Introduction (pp. 1-2)
Motivation: students choose sports themes for data-analysis projects year after year (Braves attendance, goodness-of-fit on NCAA basketball outcomes), including students with no US sports background. Precedents cited: Albert (2002), a full statistics course taught through baseball; Simonoff (1998) on the 1998 Sosa-McGwire home run race using intro methods plus logistic regression and smoothing.

### 2. NBA Draft Lottery: a probability teaching example (pp. 2-3)
- 1985: unweighted lottery among non-playoff teams; Knicks won the first pick (Patrick Ewing) at 1-in-7 odds.
- 1990: weighted system, 11 teams, weights w_i = i for the i-th best of the 11, so the worst team was 11 times as likely as the 11th worst to pick first.
- 1993: Orlando Magic, the 11th worst team, won the first pick at probability 1/(1+2+...+11) = 0.0152 (p. 3). Critics demanded change without grasping the rarity; the "catastrophic error" rate was then changed from 0.015 to 0.005.
- Later system: 14 numbered balls, 4 drawn without replacement (14-choose-4 = 1001 combinations); 1000 combinations assigned to 11 lottery teams, 250 to the worst team and 5 to the best, 1 combination left over triggering a redraw.
- 1995: two more teams added, combinations reassigned, worst team kept 250, chances for the 2nd to 6th worst teams reduced.

### 3. Graphical statistics (pp. 3-6)
- 3.1 Misuse: axis truncation. Default Excel charts restrict both axes to the smallest range containing the data, exaggerating differences (example: average attendance at NCAA Women's Soccer, 1998-2003, Figure 2). Image-based charts: New England Patriots season wins drawn as football icons (Figure 3); wins rose 56% from 2002 to 2003 but the icon AREA rose over 150%, so the picture overstates the change roughly threefold.
- 3.2 Boxplots: 2003 MLB team salary boxplots (Figure 4); outliers Alex Rodriguez (Texas) and Carlos Delgado (Toronto) draw attention away from the quartiles; plotting without outliers shows team salary quartiles better.
- 3.3 Westfall (1990) game-flow chart: point difference plotted across game time. Worked example, Minnesota Timberwolves vs Philadelphia 76ers, 1 Feb 2004: Minnesota won 106-101 (quarters 23-36, 29-27, 27-17, 27-21, Table 1, p. 6) after overcoming an 18-point deficit and taking its first lead late; the box score alone does not show this.

### 4. Simpson's paradox (pp. 6-7)
Baseball batting averages by situation (runners in scoring position vs not). One of 56 pairings in the 2003 MLB season exhibiting the paradox (Table 2, p. 7):
- Dustan Mohr: 19/97 = 0.196 with RISP; 68/251 = 0.271 without; overall 87/348 = 0.250.
- Darin Erstad: 9/50 = 0.180 with RISP; 56/208 = 0.269 without; overall 65/258 = 0.252.
Mohr beats Erstad in both situations but loses overall, because Erstad batted with RISP a smaller share of the time (20%) than Mohr (28%). Other 2003 pairings named: Carl Everett vs Hideki Matsui, Jose Reyes vs Carlos Beltran, Frank Thomas vs Josh Phelps.

### 5. Regression: fantasy player value (p. 7)
Class project: model a baseball player's value from individual statistics. Data: 2003 MLB batting statistics for 336 batters, 23 basic statistics per player; response is "fantasy league value" from The Sporting News 2003 Fantasy Players Guide. Instructor observation with direct modeling relevance: students who knew the most baseball did NOT produce the best-fitting models; pairs who knew little about the game and let empirical results guide variable selection did best, while fans inserted subjectively preferred but suboptimal regressors.

### 6. Logistic regression: home-court advantage in NCAA basketball (pp. 8-9)
Question: given team A beat team B at home (or on the road) by X points, how likely is A to win the return match? Data: home-and-home conference pairs, 1999-2000 through 2002-2003 seasons.
Model (p. 8): P(Win | point spread = x) = exp(-(ax+b)) / (1 + exp(-(ax+b))), with (a, b) estimated as (-0.6228, 0.0292), standard errors (0.0231, 0.0017). Figure 6 plots observed vs fitted win probabilities; Figure 7 shows the observation counts by point spread (few observations beyond 40-point margins).
Headline finding (p. 9): home-court advantage, conventionally valued at 3-5 points (Sagarin 2004 cited), is "probably more on the order of 10-15 points" by their estimate. NOTE: this is the authors' classroom interpretation of the fitted curve, stated without a formal derivation in the paper; treat the 10-15 figure as the paper's claim, not a settled constant.

### 7. Regression vs linear programming: team power ratings (pp. 9-10)
1999 Big Ten football (Table 3, p. 10, full head-to-head score matrix). Same game results rated two ways: linear programming (absolute-error loss) vs least-squares regression (squared-error loss). Table 4 (p. 10):
- LP ratings: Wisconsin 17.2, Michigan State 14.2, Michigan 11.2, Minnesota 8.2, Penn State 7.2, Purdue 1.2, Ohio State -1.8, Illinois -2.8, Indiana -13.8, Northwestern -19.8, Iowa -20.8.
- Regression ratings: Wisconsin 19.6, Michigan 9.4, Michigan State 8.2, Penn State 7.8, Minnesota 5.5, Purdue 2.6, Illinois -2.4, Ohio State -2.6, Indiana -10.2, Northwestern -17.0, Iowa -19.9.
The lesson the paper draws: the choice of loss function materially changes the ratings and the gaps between teams (Wisconsin's edge over the Michigan schools is much larger under squared error); LP (L1) ratings compress the top group.

### 8. References (pp. 10-11)
Albert (2002); Cochran (2002); Crowder, Dixon, Ledford and Robinson (2002) on dynamic modelling of English league football; Gill (2000) on late-game reversals; Harville and Smith (1994) on home-court advantage magnitude and team variation; NBA draft lottery history pages (2003); Sagarin (2004); Samaniego and Watnik (1997); Simonoff (1998); Westfall (1990).

## Tags for GSE

- TRANSFER: Section 7 is a compact, citable demonstration that rating systems are loss-function choices, not facts: L1 vs L2 fitting of the same 1999 Big Ten results moves Michigan from 11.2 (LP) to 9.4 (regression) and Michigan State from 14.2 to 8.2. Directly relevant to GSE's rating-engine work (Bradley-Terry / least-squares ratings): report which loss a rating uses and expect rank churn when it changes.
- TRANSFER: Section 5's classroom finding is a model-selection warning that matches GSE doctrine: domain enthusiasm degrades variable selection; empirical fit beat fan intuition across student pairs modeling fantasy value for 336 batters. Supports ablation-driven feature admission over narrative-driven features.
- IMPLEMENTATION (light): Section 6's logistic form, P(win) as a function of a prior meeting's margin with fitted (a, b) = (-0.6228, 0.0292), is a template for rematch/return-game adjustments; the paper's 10-15 point home-court claim should be re-estimated on modern data before any use, not adopted.
- CONTEXT-ONLY: Sections 2-4 (draft lottery probabilities, chart misuse, Simpson's paradox) are teaching material; the Simpson's paradox table (Mohr vs Erstad, 2003) is a clean citation for why GSE splits must be situation-stratified before aggregation.

## Honest scope note

This is a 2004 pedagogy paper, not a research contribution: no new estimators, no out-of-sample validation, and the home-court figure is asserted from a fitted curve rather than derived. Its durable value is (a) the L1-vs-L2 ratings comparison with full numbers, (b) the fantasy-value modeling anecdote, and (c) a period snapshot of how sports statistics was taught at Georgia Tech ISYE. Data are 1999-2004 vintage throughout. Completeness: the document is whole - all 8 sections and the full reference list are present; nothing is truncated.
