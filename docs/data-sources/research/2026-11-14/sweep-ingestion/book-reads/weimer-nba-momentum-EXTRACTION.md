# Extraction Dossier: A Causal Approach for Detecting Team-Level Momentum in NBA Games (Weimer, Steinert-Threlkeld, Coltin)

## Bibliographic identity

- Authors: Weimer, Steinert-Threlkeld, Coltin (as printed in the journal version).
- Title: "A causal approach for detecting team-level momentum in NBA games."
- Venue: Journal of Sports Analytics 9 (2023), pages 117-132. DOI: 10.3233/JSA-220592. License CC BY-NC 4.0.
- Length: 16 pages.
- Source read: the full text PDF (Semantic Scholar copy).

## Scope note

The momentum question is one GSE's own sweep corpus could not answer: sweeps found momentum narrative-only, and the book stock had hot-hand material but no causal design for in-game momentum. This paper supplies the design. Its move is to refuse the obvious treatment (coaches' timeouts, which are self-selected by the very runs they are meant to stop) and instead use mandatory TV timeouts as an exogenous interruption. That instrument choice is the paper, and it is directly reusable.

## Design

- Treatment: a mandatory TV timeout interrupting a scoring run. TV timeouts are rulebook-scheduled (first stoppage after the 9-minute mark of Q2 in the seasons studied; 100 seconds), so their timing is independent of game flow. Coaches' timeouts are explicitly rejected as treatment because coaches choose them in response to runs, which is selection into treatment by the outcome's own cause.
- Momentum definition: a run of at least 6 unanswered points. Only 11.85 percent of runs reach 6 or more.
- Identification: propensity-score matching (logistic; Mahalanobis matching as robustness) of interrupted vs uninterrupted runs on run size and substitutions by each team. Outcome: the momentumed team's points in the next 3 minutes. Poisson regression on the matched sample.
- Data: bigdataball.com play-by-play, 13 NBA seasons, 2004-05 through 2016-17, including playoffs.
- Negative control: a Monte Carlo of 130,000 simulated independent plays with zero momentum built in; the identical pipeline is run on it.

## Results

- Main effect: TV timeout coefficient -0.119 (SE 0.012), i.e. 11.2 percent fewer points (0.56 points) in the next 3 minutes for the interrupted team. n = 5,148 matched runs, p < 0.001. A mandatory stoppage measurably cools a run; equivalently, uninterrupted runs do carry real continuation value that a stoppage destroys.
- Larger runs: runs of 10 or more, coefficient -0.123 (11.57 percent decline, n = 576). Runs of 15 or more, -0.368 (30.79 percent decline, n = 48; the authors' own caution applies, tiny n).
- Timing: the effect is about 4x larger in the first minute after resumption and is gone by minutes 3-4. Momentum interruption is a short-window effect.
- Substitutions during the stoppage: the momentumed team substituting a player, coefficient -0.176 (-16.1 percent, larger than the timeout effect itself); opposing team substituting, -0.077 (-7.4 percent). Changing your own lineup while hot hurts more than the stoppage does.
- No mean reversion confound: run-size coefficient -0.002, not significant. Bigger runs do not naturally decay faster in this design.
- Decomposition: in the no-substitution subset (n = 4,644), the TV timeout coefficient is -0.068 (6.57 percent fewer points). Pure stoppage explains about 59 percent of the full effect; strategy and substitution changes around the stoppage explain the rest.
- Negative control: on the zero-momentum Monte Carlo, the pipeline returns 0.002 (SE 0.022), a null. The design does not manufacture the effect it finds in real data.
- Robustness: negative binomial specification identical; first-TV-timeouts only, garbage time dropped (final 3 minutes, lead 20 or more), crunch time dropped (final 5 minutes, margin 5 or less): results unchanged. A coaches'-timeout version gives a slightly larger effect, difference not significant, but the authors do not rest claims on it because of the endogeneity.
- Prior causal literature contrast: Gibbs, Elmore and Fosdick 2022 (coaches' timeouts) found a slight negative effect on momentum-stopping; Assis et al. 2020 found none. Both used endogenous coaches' timeouts, which is the paper's explanation for the weaker and mixed findings.
- Coaching implications stated by the authors: call timeouts more liberally against opponent runs; do NOT substitute your own players during a TV timeout while your team has momentum.

## What transfers to GSE

- IMPLEMENTATION (momentum signal): GSE's momentum family is currently narrative-only in every lineage. This paper gives a computable, causal version for NBA: run state (6 or more unanswered), interruption events, and a next-3-minutes scoring expectation with a published effect size (-11.2 percent after a mandatory stoppage; -16.1 percent if the hot team substitutes). That is a wireable live-game adjustment with a citation, not a vibe.
- TRANSFER (instrument discipline): when the obvious treatment is chosen by the actor in response to the outcome (coaches' timeouts, challenges, intentional fouls), find the rulebook-scheduled analogue (TV timeouts, quarter breaks, two-minute warnings, replay reviews) before estimating anything. This rule generalizes across GSE's causal backlog.
- TRANSFER (negative-control standard): the 130,000-play zero-momentum Monte Carlo run through the identical pipeline is the template for GSE's own validation: every causal pipeline ships with a synthetic null it must return zero on.
- TRANSFER (decomposition habit): splitting the stoppage effect into pure stoppage (about 59 percent) vs substitution/strategy (the rest) via the no-substitution subset is a cheap, powerful robustness move for any interruption-type treatment.

## Honest limits

- The estimand is the effect of interrupting a run, used as evidence about momentum; it is not a direct estimate of "momentum" as a latent quantity, and the paper's framing should be kept that precise.
- TV timeout timing rules changed across and after the sample window (2004-05 to 2016-17); modern NBA stoppage structure differs, so the effect size needs re-estimation on current data before any live use.
- Runs of 15 or more rest on n = 48; the -30.79 percent figure is suggestive only.
- Matching covers run size and substitutions; unobserved differences between interrupted and uninterrupted runs (for example, which team called the preceding plays) remain possible.
- Points in the next 3 minutes is a short-horizon outcome; nothing here speaks to quarter or game outcomes.
