# Referee crews

One paragraph: officials are published in ESPN's summary payload, so a crew's home-penalty differential and
over rate can be tallied directly. `referee_bias.py` does that per official and writes `referee_bias.csv`.

Early output (8 days, minimum 2 games): crews cluster at a +3 yard home differential and a 100 % over rate in
this short window — both need a full season to be credible.

## Method

For every completed game: penalty yards per side from `boxscore.teams[].statistics` (`totalPenaltiesYards`),
the total from `pickcenter.overUnder`, and the official list from `gameInfo.officials`. Fields: games,
mean home-minus-away penalty yards, over rate, mean total.

## Confidence

Low at this sample. The known failure mode is confounding — good crews get good games — so a referee signal
should be read against the matchup, never alone.
