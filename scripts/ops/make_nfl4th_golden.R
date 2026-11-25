# Generates data/eval/nfl4th_golden_2024.json : reference 4th-down decisions
for (cand_lib in c(Sys.getenv("NFL4TH_R_LIB", unset = ""), file.path(Sys.getenv("HOME"), "R", "library"))) {
  if (nzchar(cand_lib) && dir.exists(cand_lib)) {
    .libPaths(c(cand_lib, .libPaths()))
  }
}

suppressPackageStartupMessages({
  library(dplyr)
  library(jsonlite)
  library(nflreadr)
  library(nfl4th)
})

set.seed(20261124)
N_PLAYS <- 500

pbp <- nflreadr::load_pbp(2024) |>
  filter(
    !is.na(yardline_100),
    !is.na(ydstogo),
    !is.na(score_differential),
    !is.na(game_seconds_remaining),
    !is.na(quarter_seconds_remaining),
    !is.na(qtr),
    qtr <= 4,
    !is.na(posteam),
    !is.na(home_team),
    !is.na(away_team),
    !is.na(home_opening_kickoff),
    !is.na(spread_line),
    !is.na(total_line),
    !is.na(posteam_timeouts_remaining),
    !is.na(defteam_timeouts_remaining),
    down == 4,
    play_type %in% c("pass", "run", "punt", "field_goal"),
    game_seconds_remaining > 30
  ) |>
  mutate(roof = ifelse(is.na(roof), "outdoors", roof))

stopifnot(nrow(pbp) >= N_PLAYS)

sample_rows <- pbp |>
  slice_sample(n = N_PLAYS) |>
  mutate(.row_id = row_number())

with_probs <- nfl4th::add_4th_probs(as.data.frame(sample_rows))
stopifnot(nrow(with_probs) == N_PLAYS)

# Take every probability-like column emitted by add_4th_probs (exclude raw pbp fg_prob/wp).
nfl4th_out_cols <- c(
  "go_boost",
  "first_down_prob",
  "wp_fail",
  "wp_succeed",
  "go_wp",
  "fg_make_prob",
  "miss_fg_wp",
  "make_fg_wp",
  "fg_wp",
  "punt_wp"
)
prob_cols <- intersect(nfl4th_out_cols, names(with_probs))
cat("Captured columns:\n")
print(prob_cols)

# Convert nfl4th's percentage-point go_boost (100 * (go_wp - max_kick)) to [0, 1] WP units
# so all fields share probability scale [0, 1] / [-1, 1].
if ("go_boost" %in% names(with_probs)) {
  with_probs$go_boost <- as.numeric(with_probs$go_boost) / 100.0
}

payload <- list(
  meta = list(
    generated_utc = format(Sys.time(), "%Y-%m-%dT%H:%M:%SZ", tz = "UTC"),
    nfl4th_version = as.character(utils::packageVersion("nfl4th")),
    nflreadr_version = as.character(utils::packageVersion("nflreadr")),
    season = 2024,
    seed = 20261124,
    n_plays = nrow(with_probs),
    go_boost_scale = "probability_units_0_to_1",
    captured_columns = as.list(prob_cols)
  ),
  plays = lapply(seq_len(nrow(with_probs)), function(i) {
    row <- with_probs[i, , drop = FALSE]
    is_home <- identical(as.character(row$posteam), as.character(row$home_team))
    pos_spread <- if (is_home) as.numeric(row$spread_line) else -as.numeric(row$spread_line)
    hok <- as.integer(row$home_opening_kickoff)
    qtr_v <- as.integer(row$qtr)
    r2h <- (qtr_v <= 2L) && ((hok == 1L && !is_home) || (hok == 0L && is_home))
    # In nfl4th::get_games_file(), fg_roof == 1 iff roof == "outdoors", else 0 (indoor/dome/retractable).
    roof_val <- as.character(row$roof)
    is_indoor <- !identical(roof_val, "outdoors")
    inputs <- list(
      yardline_100 = as.numeric(row$yardline_100),
      ydstogo = as.numeric(row$ydstogo),
      score_diff = as.numeric(row$score_differential),
      seconds_remaining = as.numeric(row$game_seconds_remaining),
      posteam_timeouts_remaining = as.integer(row$posteam_timeouts_remaining),
      defteam_timeouts_remaining = as.integer(row$defteam_timeouts_remaining),
      posteam_spread = round(pos_spread, 4),
      total_line = as.numeric(row$total_line),
      is_dome = is_indoor,
      is_home = is_home,
      receive_2h_ko = r2h
    )
    outputs <- as.list(row[, prob_cols, drop = FALSE])
    outputs <- lapply(outputs, function(x) if (is.numeric(x)) round(as.numeric(x), 8) else x)
    outputs$go_conv_prob <- outputs$first_down_prob
    list(inputs = inputs, outputs = outputs)
  })
)

dir.create("data/eval", recursive = TRUE, showWarnings = FALSE)
jsonlite::write_json(
  payload,
  "data/eval/nfl4th_golden_2024.json",
  auto_unbox = TRUE,
  pretty = TRUE,
  digits = 8,
  na = "null"
)
cat("Wrote", nrow(with_probs), "golden plays.\n")
