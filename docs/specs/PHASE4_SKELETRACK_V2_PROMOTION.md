---
doc_role: audit
owner: gse-vision
last_verified: 2026-12-01
---

# Phase 4 Vision Promotion Audit: `SkeleTrack v2`

## Current State (`intelligence/vision/skeletrack_v2.py`, on `origin/main`; verified 2026-12-01)
Correction: an earlier draft of this section described a 37-line pass-through stub with a `SkeleTrackConfig`
and a commit `8a1b2c3d4`. None of those exist (the SHA is not a git object; `SkeleTrackConfig` appears in no ref). Do not cite them.
- **Implementation (1,852 lines, last change `a70213beb`, 2026-10-14):** per-keypoint 2D/3D adaptive Kalman filters, ball Kalman,
  `supervision` ByteTrack plus an in-file two-pass ByteTrack (IoU + `scipy` Hungarian), jersey-OCR + nflverse roster join,
  broadcast-to-field homography calibrator.
- **Absent:** BoT-SORT, appearance ReID embeddings, HOTA/IDF1 measurement.
- **Validation on record** (`artifacts/gse_brain/skeletrack_v2_validation_latest.json`): 2 proof plays, 22 players, NGS/BDB 10 Hz
  tracking input (not broadcast video). Identity join completeness 1.0 / accuracy 1.0 on one play (targets 0.95 / 0.98); Kalman RMSE
  0.0753 m vs raw 0.0755 m (0.26 percent variance reduction); CI90 coverage 0.91; homography reprojection 0.024 m.
- **Gap to promotion:** n=2 plays; no multi-game real-footage set; no tracking-quality metric (HOTA/IDF1); no BoT-SORT/ReID comparison.

## Promotion Criteria into Phase 4 Film-Room / BDB 2027 Pipeline
1. **Real-Footage Compliance:** Trained/evaluated exclusively on real All-22 / broadcast NFL footage (zero synthetic `Wava.ai` clips).
2. **Tracker Implementation:** Wire real `BoT-SORT` (camera motion compensation + ReID) and `ByteTrack` (two-stage high/low-confidence box association) with persistent cross-snap ID handoff.
3. **Quantitative Gates (on BDB / All-22 validation clip set):**
   - `HOTA >= 0.65` and `IDF1 >= 0.72` across 59.94 fps All-22 sequences.
   - `< 2.0` ID switches per play (`max_age=30` occlusion recovery).
   - Pose keypoint confidence >= `0.70` for route-stem / separation geometry extraction (`yards_of_separation`, `break_angle`).
4. **Telemetry & Artifacts:** Deterministic JSONL track export matching `(game_id, play_id, frame_idx, nfl_gsis_id?, track_id, x_field_yd, y_field_yd)` with runtime <= `2x` real-time on GPU.
