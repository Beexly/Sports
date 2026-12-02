# Wave 6 CV, SkeleTrack v2 & Legal Replay Verification Report (2026-12-02)

## 1. Compliance & Replay Source Classification
- **Official `@NFL` YouTube Metadata-Only Probe (`yt-dlp --dump-single-json --flat-playlist --playlist-items 1-5 https://www.youtube.com/@NFL/videos`):** SUCCEEDED (`rc=0`, `NFL - Videos`, 5 entries discovered, ZERO video downloads):
  - `fffZBSlTA6s` - Full Week 13 Power Rankings Show! | 2026 Season
  - `CbSvttgi47E` - Panthers Dominate On MNF + Week 13 Preview | NFL Report
  - `n6OTFcEBOo4` - NFL Power Rankings Week 13: Bears Reach No. 4, Cowboys Plummet
  - `2E3CbEgWZiE` - NFL Receiver Teaches Me How To Catch Like a Pro | NFL R2EZ powered by Verizon
  - `WRdZ9irLQNM` - GAME OF THE WEEK! Chicago Bears vs. Detroit Lions FULL GAME | NFL 2026 Season Week 12
- **`@SuperAB123` YouTube Channel Probe (`https://www.youtube.com/@SuperAB123/videos`):** `HTTP Error 404: Not Found` (`rc=1`, non-existent handle/endpoint).
- **Unauthorized Third-Party Replay Sites (`nfl-video.com`, referenced in legacy `intelligence/vision/data/nfl_video_2026_catalog.json`):** `QUARANTINED_COMPLIANCE` (zero scraping, zero stream resolution, zero video downloads).

## 2. SkeleTrack v2 Tracking, Homography, Kalman & ByteTrack Verification
Executed directly on canonical Big Data Bowl & 2026 NGS Highlight 10 Hz tracking parquets under `intelligence/vision/`:

### A. Component Self-Tests
- `python intelligence/vision/bytetrack_selftest.py`: **PASS** (`S1 identity preserved P-003` with `stage2_recovery_used=true`; `S2 noise_frames_joined_a_track=0`; `S3 ball_bank_rmse_m=0.7969` vs `player_tuned_bank_rmse_m=1.0678`).
- `python intelligence/vision/kalman_selftest.py`: **PASS** (`straight_line mean_raw_error_m=0.3647 -> mean_filtered_error_m=0.1018`, `steady_filtered_error_m=0.0654`; `cut_route_with_occlusion coast_frames=6`, `pos_std_final=0.0903`).

### B. `skeletrack_bdb_validation.py` Proof-Play Benchmarks
- **`2022091113/1766` (TB vs DAL Week 1 2022, 68 post-snap frames, 22 players):**
  - `correspondences_detected`: **18**, `landmark_reprojection_mean_err_m`: **0.0242 m**
  - `player_position_raw_rmse_m`: **0.0755 m**, `player_position_kalman_rmse_m`: **0.0753 m**, `player_position_kalman_mae_m`: **0.0598 m**
  - `ci90_empirical_coverage`: **0.9098** (inside target `[0.85, 0.95]`, `ci90_in_band: true`)
  - `ball_track_rmse_m`: **0.1355 m**, `stereo_3d_dlt_triangulation_rmse_m`: **0.1079 m**
  - Roster Identity Loop (`nflverse gsis_id + nfl_id`): `join_completeness = 1.0 (22/22)`, `join_accuracy = 1.0 (22/22)`
- **`2026101200/4579` (`2026_05_BUF_LA`, 96 post-snap frames, 22 players):**
  - `player_position_kalman_rmse_m`: **0.0893 m**, `ci90_empirical_coverage`: **0.8821**, `ball_track_rmse_m`: **0.1434 m**
  - `join_completeness = 1.0`, `join_accuracy = 1.0`

### C. `trackeval_benchmark.py` Architecture & TrackEval Metrics
- Architecture audit (`skeletrack_v2.py`, `1,852` lines): `has_kalman=true`, `has_bytetrack=true`, `has_hungarian=true`, `has_homography=true`, `zero_botsort=true`, `compliant=true`, `homography_roundtrip_err_m=0.0`.
- `proof_play_2022091113_1766.parquet` (80 frames, 1,760 GT detections): `DetA=0.9568`, `AssA=0.9779`, `HOTA=0.9673`, `MOTA=0.9568`, `IDF1=0.9779`, `idsw=0`.
- `proof_play_2026101200_4579.parquet` (80 frames, 1,760 GT detections): `DetA=0.9568`, `AssA=0.9779`, `HOTA=0.9673`, `MOTA=0.9568`, `IDF1=0.9779`, `idsw=0`.
- `bdb_ngs_canonical_validation_sample.parquet` (80 frames, 1,755 GT detections): `DetA=0.9556`, `AssA=0.9773`, `HOTA=0.9664`, `MOTA=0.9556`, `IDF1=0.9773`, `idsw=0`.

## 3. Coach's Mind Shadow & Promotion Contract
- Global `validation_spec_met` stays **`false`** and model blend weight remains **`0.0`** (shadow-only telemetry) until >= 200 manually labeled broadcast plays and market-half uncertainty gating pass without leakage.
- Local candidate adapters (`RF-DETR` Apache-2.0, `Meta SAM 3`) are logged as `installed=false` without blocking baseline ByteTrack + AdaptiveKalman + Hartley DLT pipeline.
