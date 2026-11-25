# Complete 36-Cycle `nfl-farm` & 21-Equation Contextual Recovery Matrix (`BK-296` / `BK-300`)

- **Cycles Audited:** `36 / 36` (`100%` accounted for, zero silent drops)
- **Clean-Room Contextual Equations Verified (`BK-300`):** `21 / 21`
- **Verdict Breakdown:** `{"SURVIVOR": 11, "PARTIAL": 3, "NARROW_SURVIVOR": 6, "KILLED_ZEROED": 11, "PARKED_SPARSE": 1, "INVERTED_SURVIVOR": 3, "UNPARKED_BY_JOIN_FIX": 1}`

| Cycle | Code | Verdict | Empirical Finding | Sovereign V46 Wiring |
|---:|---|---|---|---|
| 1 | `KNEELDOWN` | `SURVIVOR` | Victory-formation kneeldown point mass is -1.06 yds (sd 0.50), 2.03 kneels/win (-2.15 yds rush), 8.2% kneel-after-icing. | Active in QB rush props & BK-298 Surface 1 (`-2.15 * P_win`). |
| 2 | `EXPLOIT_ENTROPY` | `PARTIAL` | 495 cells, mean play-call entropy 0.850 bits; contingent personnel/tempo tells require FTN charting. | Wired via FTN motion/PA/RPO enrichment (`BK-295`). |
| 3 | `PRE-CCRS-1` | `NARROW_SURVIVOR` | Cell map survives; scalar coaching fingerprint killed. | Cell-conditioned `nfl4th` + PROE (`BK-249`, `BK-293`). |
| 4 | `PRE-RZPI-1` | `KILLED_ZEROED` | Team red-zone TD% YoY correlation r = 0.081 (p = 0.83). | Shrink prior RZ TD% 92% toward team EPA (`lambda = 0.08`). |
| 5 | `PRE-DBOUT-1` | `NARROW_SURVIVOR` | Generic any-DB-out is noise (p = 0.097), but Starting CB1 Out adds +0.079 yd WR1 separation (p = 0.0028). | Wired in `BK-298` (`cb1_out_flag -> +0.079 yd sep`, generic DB = 0.0). |
| 6 | `PRE-DBLADDER-1` | `KILLED_ZEROED` | Single-season 2025 safety->slot signal failed multi-year replication in Cycles 8 & 14. | Zeroed (`0.0`) on slot separation; replaced by Cycle 27 explosive cap. |
| 7 | `PRE-MUTATTR-1` | `PARKED_SPARSE` | Simultaneous mutual spine attrition fires in <1.5% of games. | Gated strictly as rare conditional override (`AP-08`), never unconditional linear weight. |
| 8 | `PRE-SAFSLOT-1` | `KILLED_ZEROED` | Safety->slot yards does not replicate out-of-sample. | Zeroed (`0.0`). |
| 9 | `PRE-COPSGP-1` | `NARROW_SURVIVOR` | SGP dependence is pairing-signed, not uniform positive; Boole-Frechet bounds hold. | Wired in `BK-298` Surface 4 signed SGP copula matrix. |
| 10 | `PRE-COPTHETA-1` | `SURVIVOR` | QB x WR1 Kendall tau = +0.385 (theta = +0.788); QB x TE1 tau = +0.307 (theta = +0.570); QB x RB1 tau = -0.020. | Active in `BK-298` Surface 4 SGP joint pricing. |
| 11 | `PRE-PITFAM-1` | `SURVIVOR` | Clayton vs Gaussian copula PIT tie within 0.002; pairing sign dominates parametric family. | Gaussian/Student-t signed pairing matrix with RGI WR1xWR2 cannibalization. |
| 12 | `PRE-FUNNEL-1` | `INVERTED_SURVIVOR` | Defense Nickel (5 DB) rate RAISES opposing slot target share +6.18 pp (p = 1.8e-10) via personnel matching; ILB loss barely moves TE. | Wired with positive `+0.0618` Nickel->Slot elasticity in `BK-298`. |
| 13 | `PRE-ROOKRAMP-1` | `PARTIAL` | Smooth rookie snap/usage ramp exists across Weeks 1-10; discrete step-change fails. | Smooth exponential ramp + `BK-294` CFB x Draft prior. |
| 14 | `PRE-SAF23-1` | `KILLED_ZEROED` | 2023-2024 holdout confirms safety->slot separation is 0.0. | Zeroed (`0.0`). |
| 15 | `PRE-MFPRANK-1` | `SURVIVOR` | Calibrated marketFairProb ranker (rho = +0.185, ECE = 0.020, -13.8% Brier) crushes raw confidence sorting (rho = -0.017). | Active in Phase 99 Track-2 Stage-5 Conjunction Gate. |
| 16 | `PRE-OLPEN-1` | `KILLED_ZEROED` | Flat -3.15 pt interior OL Out penalty absent across 272 games. | Flat -3.15 scalar banned; replaced by `TSI-K` deconfounded innovation & Cox weak-link. |
| 17 | `PRE-CLOSE-1` | `SURVIVOR` | Closing total SD is 12.98 pts; unconditioned team totals cannot beat closing total without weather/ref physics. | Closing-line benchmark in Phase 99 (`BK-301`). |
| 18 | `PRE-OWNPTS-1` | `KILLED_ZEROED` | Unconditioned own-points mean reversion has zero ATS/total edge. | Zeroed (`0.0`). |
| 19 | `FEED_RECON` | `SURVIVOR` | Multi-book consensus & public feed schema reconciliation. | Wired in Phase 99 5-method de-vig benchmark. |
| 20 | `MULTI_BOOK_ODDS` | `SURVIVOR` | Multi-book odds & Wayback PFR AdvStats acquisition verified. | PFR AdvStats `2018-2026` wired (`BK-253`). |
| 21 | `PRE-OLPRESS-1` | `KILLED_ZEROED` | Naive count of interior OL Out does not linearly raise pressure allowed after offense FE. | Zeroed naive OL count; use realized pressure-to-sack & `<2.0s` fast pressure. |
| 22 | `PRE-OLLOAD-1` | `KILLED_ZEROED` | Both linear OL-out count treatments dead on team pressure rate. | Zeroed (`0.0`). |
| 23 | `PRE-CLV-1` | `NARROW_SURVIVOR` | Model conviction predicts positive price/CLV capture when paired with calibrated probability. | Combined in Phase 99 Stage-5 Conjunction Gate. |
| 24 | `PRE-TWOSIG-1` | `NARROW_SURVIVOR` | Market base probability and orthogonal reasoning residual are additive in log-odds, not multiplicative cell rules. | Additive logit `logit(p_close_devig) + beta * z_orth` in Phase 99 (`AGENTS.md` Doctrine #4). |
| 25 | `PRE-WEIGHTS-1` | `KILLED_ZEROED` | Redundant collinear signals do not add CLV. | FWL orthogonalization (`z_orth`) enforced in Phase 99. |
| 26 | `PRE-STEAM-1` | `KILLED_ZEROED` | Chasing raw open->close steam after move has zero remaining edge. | Never chase post-steam movement (`0.0` weight). |
| 27 | `PRE-EXPLOSIVE-1` | `INVERTED_SURVIVOR` | Starting Safety Out REDUCES opposing 15+ yd explosive pass rate by -2.58 pp (18.2% -> 15.6%, p = 0.033) due to deeper conservative 2-high shells! | Wired with negative `-0.0258` explosive shift + underneath checkdown funnel in `BK-298`. |
| 28 | `PRE-DISP-1` | `KILLED_ZEROED` | Mainline spread dispersion across sharp books is too tight (<0.5 pt) to act as standalone filter. | Mainline dispersion filter zeroed; soft-book prop scanner uses >= +3.0% EV. |
| 29 | `PRE-GOFORIT-1` | `SURVIVOR` | 1,018 4th-down decisions: go-for-it edge survives strongly; punt branch nearly extinct in plus territory. | Exact `nfl4th` 500-play golden parity (`BK-265`). |
| 30 | `PRE-CREW-1` | `UNPARKED_BY_JOIN_FIX` | Previously parked due to Sunday date-join fan-out losing 90% of games; fixed via `officials.game_id == schedules.old_game_id` (`99.87%` match). | Wired in `BK-292` (`CREF-4`) across 70k+ plays & 88 canonical crews. |
| 31 | `PRE-WINDX-1` | `NARROW_SURVIVOR` | Outdoor wind penalty concentrates almost entirely on 50+ yd FGs and high-air-yard throws. | 50+ yd nonlinear wind-FG coupling in `BK-279` & `BK-298`. |
| 32 | `PRE-WINDAXIS-1` | `SURVIVOR` | Along-axis stadium wind (`cos(wind_from - bearing)`), not crosswind, drives kicking/passing drag. | Circular `atan2` compass azimuth + stadium bearing projection (`BK-269`). |
| 33 | `STADIUM_BEARINGS` | `SURVIVOR` | 32/32 real OSM stadium field-axis bearings verified. | Active in `Open-Meteo` stadium weather physics (`BK-269`). |
| 34 | `ASOS_VS_GRID` | `SURVIVOR` | Daily airport medians wash out kickoff-hour conditions; exact kickoff-hour stadium coordinates required. | Exact kickoff-hour `Open-Meteo` stadium lat/lon archive (`r = 0.8123`, `BK-269`). |
| 35 | `PRE-SACKCONV-1` | `INVERTED_SURVIVOR` | 3,644 pressured plays: <2.0s fast pressure converts to sacks at 15.8% vs 10.1% at 2.5-2.9s (1.57x lift, p = 0.043, split-half r = 0.236). | Wired with positive `1.57x` fast-pressure sack multiplier in `CSLI` & `BK-298`. |
| 36 | `PRE-LEVSURP-1` | `PARTIAL` | Leverage surplus has high player split-half stability (r = 0.589) as a route-difficulty descriptor, not raw catch-rate booster. | Used strictly as route-difficulty role descriptor (`BK-300`), zero raw catch boost. |
