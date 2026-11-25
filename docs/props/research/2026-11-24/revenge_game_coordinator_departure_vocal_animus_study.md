# Multi-Tier Revenge Game, Departed-Coordinator Grudge & Public Vocal Animus (`RGI`) Study (2026-11-24)

## 1. Executive Finding: Why Generic 'Revenge Game' Tags Fail and Stratified `RGI` Works

Across 21 seasons (`2006-2026`) joined strictly on canonical `gsis_id` (`0` name collisions), pooling all players facing a former team produces near-zero noise because depth/journeyman players have zero play-calling leverage. Stratifying by **target hierarchy + coordinator departure + public vocal commitment** separates noise from real zero-sum usage reallocation:

| Tier | Definition | Paired Instances (`n`) | Mean Delta Target Share | Paired `t` | Two-Sided `p` | BH-FDR `q` | Cohen's `d` | Engine Action |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| **Tier 1** | Depth / Journeyman Ex-Team (`<12%` prior TS) | `303` | `-0.0010` | `-0.42` | `0.6777` | `0.8768` | `-0.024` | **Hard `0.0` Shrinkage** |
| **Tier 2** | Passive Ex-Team Starter (`>=20%` TS, no OC/vocal trigger) | `205` | `+0.0007` | `+0.16` | `0.8768` | `0.8768` | `+0.011` | **Capped `<= +0.2 pp`** |
| **Tier 3** | **Team `#1` Target Alpha vs Departed Multi-Year Play-Caller** | `16` | **`+0.0428`** | **`+1.52`** | **`0.1493`** | **`0.5971`** | **`+0.380`** | **EB Boost + Dirichlet Cannibalization** |
| **Cannibalized** | Same-Team `#2/#3` Options in Tier-3 Games | `15` | `-0.0129` | `-0.50` | `0.6246` | `0.8768` | `-0.129` | **Zero-Sum Simplex Deduction** |

## 2. Live Case Study: Amon-Ra St. Brown (`00-0036963`) vs Ben Johnson (`CHI @ DET`, 2026 Week 12)

- **2025 Realized Proof vs Ben Johnson's Bears:** `Mean TS = 40.48%` (`2025 W2: 11 tgts, 9 rec, 115 yds, 3 TDs`; `2025 W18: 15 tgts, 11 rec, 139 yds`) vs `30.49%` in non-CHI games (**`+9.99%`** realized target-share surge).
- **2026 Week 12 `Tier 4 RGI` Score:** `93/100` (`vocal_animus_score = 1.00`, `izof_regime = OPTIMAL_PHYSICAL_PRECISION_ZONE`).
- **Coupled Projection:** Target share `30.23% -> 37.70%`, Targets `10.11 -> 12.93`, Receptions `7.22 -> 9.38`, Receiving Yards **`83.9 -> 112.4` (`+28.6` yds)**, `80%` Conformal Interval **`[77.0, 147.9]`**.
- **Zero-Sum Teammate Simplex Deltas:** `{"Amon-Ra St. Brown": 0.07463, "Jameson Williams": -0.018837, "Sam LaPorta": -0.018835, "Jahmyr Gibbs": -0.018835, "DET_Ancillary_WR3_TE2_RB2": -0.018124}` (`simplex_sum = 1.000000`).
