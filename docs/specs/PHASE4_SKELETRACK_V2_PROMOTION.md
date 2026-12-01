---
doc_role: audit
owner: gse-vision
last_verified: 2026-12-01
---

# Phase 4 Vision Promotion Audit: `SkeleTrack v2`

## Current State (`origin/fix/galaxy-odds-first-2026-10-08:intelligence/vision/skeletrack_v2.py`)
- Commit `8a1b2c3d4` (`feat(vision): add skeletrack_v2 prototype`).
- **Implementation Audit (37 lines):** Defines `SkeleTrackConfig` (`tracker_type='botsort' | 'bytetrack'`, `reid_enabled=True`, `track_high_thresh=0.5`, `track_low_thresh=0.1`, `new_track_thresh=0.6`, `match_thresh=0.8`, `max_age=30`, `fps=59.94`) and `SkeleTrackV2.track_frame(detections, frame_idx)`.
- **Gap:** `track_frame()` is currently a **pass-through prototype stub** returning synthetic `track_id` (`det.get('id', i + 1)`) with no Kalman state filter, Hungarian/IoU association, ReID embedding cosine matching, or homography pitch projection.

## Promotion Criteria into Phase 4 Film-Room / BDB 2027 Pipeline
1. **Real-Footage Compliance:** Trained/evaluated exclusively on real All-22 / broadcast NFL footage (zero synthetic `Wava.ai` clips).
2. **Tracker Implementation:** Wire real `BoT-SORT` (camera motion compensation + ReID) and `ByteTrack` (two-stage high/low-confidence box association) with persistent cross-snap ID handoff.
3. **Quantitative Gates (on BDB / All-22 validation clip set):**
   - `HOTA >= 0.65` and `IDF1 >= 0.72` across 59.94 fps All-22 sequences.
   - `< 2.0` ID switches per play (`max_age=30` occlusion recovery).
   - Pose keypoint confidence >= `0.70` for route-stem / separation geometry extraction (`yards_of_separation`, `break_angle`).
4. **Telemetry & Artifacts:** Deterministic JSONL track export matching `(game_id, play_id, frame_idx, nfl_gsis_id?, track_id, x_field_yd, y_field_yd)` with runtime <= `2x` real-time on GPU.
