# Deep Research: Legal NFL Tracking, Apache-2.0 Broadcast Vision & Zero-Cost Weather Automation
*Generated: 2026-12-02 07:04 CST | Sources: RF-DETR (2026), SkeleTrack v2 Local TrackEval, Live Open-Meteo & nflreadpy 2026 | Confidence: High*

## Executive Summary
Converting broadcast football footage and public schedule/meteorological streams into calibrated game-day signals without proprietary cost burn or IP risk relies on two clean-room pillars: (1) pairing permissive `Apache-2.0` detection transformers (`RF-DETR`, 333 citations) with pure-math ByteTrack + AdaptiveKalman + Hartley DLT homography (`SkeleTrack v2`, currently achieving `HOTA 0.9664-0.9673`, `idsw=0` on canonical BDB/NGS sample plays), while strictly quarantining unauthorized replay domains (`QUARANTINED_COMPLIANCE`); and (2) replacing manual pregame weather lookups with automated `$0` Open-Meteo 7-day kickoff-window ensembles across all 32 NFL stadium coordinates, driving deterministic `weathernext-physics-bridge` wind/gust/precipitation adjustments ahead of live Stage 5 pricing.

## 1. Permissive Vision Detection (`RF-DETR`) & SkeleTrack v2 Shadow Path
- **Apache-2.0 Real-Time Detector:** `RF-DETR` applies neural architecture search to detection transformers for low-latency multi-object localization under an Apache-2.0 license ([Robinson et al. 2026](https://doi.org/10.48550/arxiv.2511.09554), cited 333 times), directly solving GPL contamination risk compared to GPL-licensed detectors in commercial pipelines.
- **Canonical Tracking Verification:** Existing local benchmarks (`trackeval_benchmark.py` and `skeletrack_bdb_validation.py`) establish strong baseline kinematics (`0.0242 m` landmark reprojection error, `0.0753 m` player Kalman RMSE on play `2022091113/1766`, `0.0893 m` RMSE on `2026101200/4579`, `22/22` roster join accuracy).
- **Honest Promotion Lock:** Blend weight stays `0.0` and `validation_spec_met` remains `false` until >= 200 manually labeled broadcast plays clear market-half conformal gates ([REPLAY_VERIFICATION_REPORT.md](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/docs/engine/research/2026-12-02/REPLAY_VERIFICATION_REPORT.md)).

## 2. Pre-Snap Motion, Coverage Shell & Free Public Feeds
- Official NFL Big Data Bowl tracking schemas (pre-snap motion trajectories, defender closing angles, spatial separation at snap/throw) and `nflreadpy` 2026 schedules + `nflverse` play-by-play supply reproducible, clean-room structural priors without paid scraping.
- Live Week 13 verification via `nflreadpy.load_schedules([2026])` confirms `14` scheduled games (`2026_13_KC_LA` TNF indoors at SoFi Stadium through `2026_13_DAL_SEA` MNF outdoors at Lumen Field), enabling full 14-game automated preflight before markets settle.

## 3. Zero-Cost Live Open-Meteo Kickoff-Window Ensemble Integration
- Probing `https://api.open-meteo.com/v1/forecast` locally returned `HTTP 200` (`120` hourly forecast steps with `temperature_2m`, `wind_speed_10m`, `wind_gusts_10m`, and `precipitation_probability` at zero API key cost).
- Feeding kickoff +/- 2 hour quantiles (`p10/p50/p90`) into the nonlinear wind/gust threshold law (`wind > 12 mph`, `gust > 20 mph`) inside `open_meteo_stadium_ensemble.py` produces deterministic `passEpaDelta`, `expectedTotalPointsDelta`, `fgMakeProbDeltaOver45Yd`, and `rushProeShift` strictly with `bookmaker_features_count == 0`, keeping indoor/dome venues (e.g., SoFi Stadium, Caesars Superdome, U.S. Bank Stadium) identically at `0.0`.

## Key Takeaways
- Build `app/weather/open_meteo_stadium_ensemble.py` in `Beexly/gse-ml-service` covering all 32 NFL stadiums with unit-tested offline fixtures + live Open-Meteo client.
- Automate `WT\scripts\ops\week13_slate_preflight_automation.py` to generate live fail-closed preflight sheets for all 14 Week 13 NFL games (`PASS` / `UNPRICED_PENDING_LIVE_PREGAME_ODDS` until official injuries + consensus lines arrive).
- Retain `RF-DETR` (Apache-2.0) as the target clean-room detector upgrade path while keeping unauthorized replay hosts quarantined.

## Sources
1. [RF-DETR: Neural Architecture Search for Real-Time Detection Transformers](https://doi.org/10.48550/arxiv.2511.09554) -- Robinson, Robicheaux, Popov, Ramanan (2026, cited 333).
2. Local Verification Reports: [REPLAY_VERIFICATION_REPORT.md](file:///C:/Users/Garrett/Sports-worktrees/antigravity-full-rollout-2026-12-01/docs/engine/research/2026-12-02/REPLAY_VERIFICATION_REPORT.md) and live `Open-Meteo` / `nflreadpy` API probes (`2026-12-02`).

## Methodology & Gaps
- Verified Open-Meteo HTTP 200 endpoint, `nflreadpy` 2026 Week 13 schedule (`14` games), and RF-DETR bibliographic record via OpenAlex.
- Gap: `RF-DETR` weights remain uninstalled locally (`installed: false` in `trackeval_benchmark.py`); retractable-roof stadium roof status defaults conservatively to venue climatology until game-day roof rulings publish ~90 minutes pre-kickoff.
