ABSTRACT-ONLY - the full text of this entry is paywalled; this dossier is built from the publisher's public abstract, reference list, and bibliographic metadata only. No full text was read.

# Extraction Dossier: NFL Data Analytics and Predictions Using Machine Learning (Springer handbook entry)

## Bibliographic identity

- Entry title: NFL Data Analytics and Predictions Using Machine Learning
- Authors: Barry Husowitz, Mark Mixer, Steven Morrow (all Wentworth Institute of Technology, Boston, MA, USA). Corresponding author: Mark Mixer.
- Parent work: Handbook of Visual, Experimental and Computational Mathematics, edited by Bharath Sriraman (Dept. of Mathematical Sciences, University of Montana, Missoula). Section editors: Diana Cheng (Towson University) and John B. Gonzalez (Department of Defense, Fort George Meade).
- Publisher: Springer, Cham. A Springer "living reference" entry (reference-work entry, rwe series).
- DOI: 10.1007/978-3-030-93954-0_22-1
- Published online: 01 October 2024 (Springer page). Citation year 2025: Husowitz, B., Mixer, M., Morrow, S. (2025), in Sriraman, B. (ed.), Handbook of Visual, Experimental and Computational Mathematics, Springer, Cham. Copyright 2025 Springer Nature Switzerland AG.
- Pagination: pp. 1147-1167 in the handbook's print numbering (per the IDEAS/RePEc listing for the handbook), 21 pages. Print ISBN 978-3-030-93954-0; Online ISBN 978-3-030-93954-0 (as listed on the Springer page).
- Source accessed: the Springer Link entry page, which exposes the abstract, the full reference list (44 references), author/editor metadata, and citation data. The chapter body is behind subscription access. One alternate route was checked (a web search for an openly accessible author or publisher full text); none was found. No paywall circumvention was attempted.
- Local files: no PDF exists for this item; this dossier is the artifact. The Springer page text was read in full as rendered (abstract, all 44 references, author and editor information, citation block).

## What the abstract says the chapter does

Per the abstract, the chapter is a survey of machine learning methods applied to NFL data, in four movements:

1. Regression models, described as foundational tools for predicting continuous outcomes from historical data, used to estimate win probabilities and player performances as a statistical basis for strategic decisions.
2. Classification models, specifically decision trees and random forests, which sort observations into predefined classes to predict game outcomes, individual plays, and player decisions.
3. Deep learning: artificial neural networks used to predict play types, assess player movements, and evaluate team strategies.
4. A novel passing statistic, built by combining multiple features and machine learning algorithms, offered as a more nuanced evaluation of quarterback performance than existing metrics.

The abstract promises detailed discussions and practical examples and frames the chapter as a guide to both the potential and the challenges of applying ML techniques to NFL data. No formula for the novel passing statistic, no feature list, no sample sizes, no accuracy figures, and no validation results appear in the abstract. Nothing quantitative about the chapter's own work is publicly visible; every number in this dossier comes from the metadata or the reference list, not from the chapter's results.

## The reference list as evidence (44 references, all public)

The bibliography is the most informative public part of the entry, because it shows which literature the chapter builds on. Grouped:

- Win probability and game outcome modeling: Lock and Nettleton 2014 (random forests to estimate win probability before each play); Boulier and Stekler 2003 (predicting NFL game outcomes); Baker and McHale 2013 (forecasting exact scores); Beal, Norman and Ramchurn 2020 (critical comparison of ML classifiers for NFL match outcomes); Roumani 2023 (classifying the Super Bowl winner); Zuber, Gandar and Bowers 1985 (beating the spread, market efficiency).
- Play prediction: Baker and Kwartler 2015 (logistic regression to classify upcoming play type); Fernandes et al. 2019 (predicting plays).
- Quarterback evaluation and passing metrics: Burke 2019 (ESPN DeepQB, deep learning with player tracking); Reyers and Swartz 2023 (QB evaluation using tracking data); Deshpande and Evans 2020 (expected hypothetical completion probability); Purucker 1996 (neural network quarterbacking); von Dohlen 2011 (tweaking the passer rating); Pitts and Evans 2018 (Wonderlic scores, draft position, performance).
- Tracking-data valuation: Yurko et al. 2020 (continuous-time within-play valuation with tracking data); Chu et al. 2019 (route identification); Schmid, Blauberger and Lames 2021 (simulating defensive trajectories).
- Player value and the draft: Yurko et al. 2019 (nflWAR); Berri and Simmons 2011 (selecting quarterbacks in the draft); Mulholland and Jensen 2014 (tight end draft and career success); Craig and Winchester 2021 (predicting NFL potential of college quarterbacks); Wolfson, Addona and Schmicker 2011 (forecasting drafted college QBs); Rosen and Olbrecht 2020 (data-driven drafting of quarterbacks); Kitchens 2015 (winners promoted too often, draft 1999-2012); Massey and Thaler 2013 (the loser's curse, draft decision making and market efficiency).
- Decision analysis: Romer 2006 (do firms maximize, fourth-down evidence); Yam and Lopez 2019 (a causal estimate of fourth-down behavior); Goldner 2019 (situational success and decision-making, in the Handbook of Statistical Methods and Analyses in Sports).
- Foundations and data: James, Witten, Hastie and Tibshirani 2013 (An Introduction to Statistical Learning); Carroll, Palmer and Thorn 1988 (The Hidden Game of Football); Carter and Machol 1971 (operations research on football); Pelechrinis and Papalexakis 2016 (anatomy of American football, 7 years of NFL data); Yurko et al. 2017 (nflscrapr R package); Wagner 1987 (multiple regression on college and pro scores); Kahn 2003 (neural network prediction of NFL games); Nwachukwu and Uzoma 2015 (hybrid prediction system); Prasetio and Harlili 2016 (logistic regression for match results); Bock 2016 (empirical prediction of turnovers); Berri 2007 and Berri, Schmidt and Brook 2007 (player evaluation and the wages of wins); Winchester 2017 and Winchester and Stefani 2013 (standings systems); Xia et al. 2018 (network-driven ranking and prediction).

## Assessment and transfers

- The chapter is a survey-plus-one-metric entry in a mathematics handbook, written by three Wentworth Institute of Technology authors. On the public evidence it is a competent orientation piece, not a research contribution GSE needs at working depth: its method families (regression for win probability, trees and forests for classification, neural nets for play type and tracking) are the standard toolkit the engine already uses or has superseded with its own sims. TRANSFER: none required for methods.
- The one original claim, the novel passing statistic, cannot be evaluated from the abstract: no construction, no comparator, no validation numbers are public. GSE already works with completion-probability-above-expectation style metrics (the EHCP paper, Deshpande and Evans 2020, is in the chapter's own reference list and in GSE's corpus from earlier waves). Verdict: do not acquire this chapter for the statistic without first seeing its construction; the abstract does not carry enough to judge it, and this dossier must not be cited as if it did.
- The durable value of the entry for GSE is its reference list, which is a clean, recent map of the canonical NFL analytics literature. Cross-checked against what the sweeps and book digs have already surfaced, it confirms the same spine: Lock and Nettleton win probability, Yurko et al. tracking valuation and nflWAR, EHCP, Romer on fourth downs, Yam and Lopez's causal fourth-down estimate, Massey and Thaler on the draft. TRANSFER: bibliography confirmation only. If a future acquisition pass wants the handbook itself, it is for the mathematics entries, not for this chapter.
- One caution the abstract itself supports: the chapter presents classification accuracy on game outcomes and play types as the headline use of ML in the NFL. GSE doctrine holds that the market is one small input and that reasoning over matchup, situation, and tracking is the product; a survey organized around outcome classification is background reading, not an engine input.

## Honest scope note

ABSTRACT-ONLY, stated plainly: the 21-page chapter body was not read. Everything above derives from the publisher's abstract (about 200 words), the complete 44-item reference list, and Springer/IDEAS metadata (authors, affiliations, editor, section editors, DOI, dates, ISBNs, page range 1147-1167). Any statement about the chapter's internal arguments, its passing statistic's formula, its data, or its results would be invention, and none is made. If Garrett later obtains subscription or library access to the Handbook of Visual, Experimental and Computational Mathematics, this entry can be upgraded to a full read in one pass; until then it stays at abstract grade, and the reference list is the only part of it that should feed any downstream work.
