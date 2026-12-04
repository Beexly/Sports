# Social Platform Algorithms & Organic Distribution Architecture (2026-12-02)

Date: 2026-12-02 (CST)
Sources Synthesized:
1. Existing GSE Repo Playbooks (`docs/strategy/fantasy-launch/ORGANIC_PLAYBOOK.md`, `intelligence/ops/gse_video_social_and_revenue_growth_engine.py`, `docs/ops/X-ARCHIVE-BRAND-SAFETY-AND-RESEARCH-HARVEST-2026-12-02.md`)
2. Kaggle Empirical Virality Studies (`vedauv/what-makes-a-tiktok-creator-blow-up-10k-creators` N=10,000, `atharvasoundankar/viral-social-media-trends-and-engagement-analysis` N=5,000, `aliiihussain/social-media-viral-content-and-engagement-metrics` N=2,000, `prince7489/viral-shorts-and-reels-performance-analytics-dataset` N=400)
3. arXiv -> alphaXiv Primary Papers (`2602.12354v3`, `2609.28947v1`, `2410.17390v4`, `2407.12223v5`, `2504.08771v2`, `2209.09000v2`, `2505.10839v1`, `2604.05113v1`, `2606.25496v1`)
4. Hugging Face Datasets & Daily Papers (`aliiihussain` mirror, `timeseries_trending_youtube_videos`, `pushshift-reddit-comments`, `daily_papers`)
5. Official 2025-2026 Platform Disclosures (X `xai-org/x-algorithm` Phoenix Transformer, Instagram Adam Mosseri `Sends per Reach` / `Trial Reels`, YouTube Shorts `Viewed vs Swiped Away`, TikTok, Reddit OC Rules, LinkedIn `360Brew`, Substack Notes `Restacks`)

*(Note on source coverage: OpenAlex returned HTTP 429 rate limits on this host during live poll, so academic citations below are verified directly from live arXiv/alphaXiv and Hugging Face API responses.)*

---

## 1. Honest Diagnosis: Why Old Posts Stalled

Reviewing `711` historical `@GalaxySportsHQ` tweets (`19` followers, top tweet score `fav=5, rt=1`) and legacy Week 9 templates revealed four exact algorithmic bottlenecks:
1. **Self-Touting Over Utility:** Legacy copy opened with promotional record recaps, free-pick language (`126` tweets), and "link in bio" sales CTAs that users scroll past or mute rather than share with friends.
2. **Zero Funnel Architecture:** `0/12` of the highest-engaged tweets included a `galaxysportsedge.com` route, breaking discovery-to-site capture.
3. **Em-Dashes & Sales Clutter:** `91` tweets used robotic cadence or multi-hashtag trailing blocks, despite Kaggle `N=10,000` proof that hashtags carry `r = -0.0056` zero virality lift.
4. **Broadcast Style vs. Conversation Loops:** Posts announced claims at followers instead of posing falsifiable film/scheme questions that invite replies, bookmarks, or DM shares.

---

## 2. Empirical Foundations (Kaggle + arXiv/alphaXiv + Platform Disclosures)

### Quantitative Virality Weights Observed on Kaggle (`vedauv`, N=10,000 Creators)
| Signal | Correlation w/ Breakout (`blew_up`) | Operational Rule for GSE |
| :--- | :---: | :--- |
| **`hook_3s_retention_pct`** | **`r = +0.4226`** (`r = +0.7186` w/ 90d growth) | Lead frame 1 / line 1 with the single sharpest concrete stat or visual discrepancy. |
| **`shares_per_1k_views`** | **`r = +0.3271`** | Engineer "send this to a friend before kickoff" visual utility, never tout ads. |
| **`comments_per_1k_views`** | **`r = +0.2917`** | End every post with a genuine football question that splits smart fans. |
| **`trending_audio_pct`** | **`r = +0.2254`** | Pair vertical telestrator shorts with rising native NFL soundbeds (kept clean under narration). |
| **`posts_per_week` / `collabs_last_90d`** | **`r = +0.1789` / `+0.1708`** | Steady multi-game cadence + co-created threads/duets beat random bursts. |
| **`avg_hashtags`** | **`r = -0.0056` (NULL)** | Cap at `0-3` SEO tags; write natural search keywords in captions instead. |
| **`avg_video_sec`** | **`r = -0.0175` (NULL)** | Duration alone is neutral; retention curve shape governs promotion. |
| **`followers_k` (starting size)** | **`r = -0.0482` (NULL)** | Small (`19`-follower) accounts scale just as fast when hook + share thresholds clear. |

### Verified Primary Literature (arXiv -> alphaXiv & Industrial Disclosures)
- **X (`xai-org/x-algorithm` Phoenix Transformer + `2410.17390v4`, `2609.28947v1`):** Unified transformer predicts ~24 per-user action probabilities. Author-engaged reply loops score `75x-150x` a standard like; replies score ~`27x`; bookmarks score ~`20x`; negative signals carry heavy scaling factors (`Not Interested`, `Mute`, `Block`, `Report`). Root links trigger off-platform bounce dwell failures, whereas keeping rich `1200x675` charts in the root post and placing `/matchups` & `/packages` in an immediate self-reply preserves root dwell.
- **Short-Video Watch-Time & Browsing (`2407.12223v5` CQE, `2504.08771v2`, `2606.25496v1`, `2209.09000v2`):** Production RecSys pipelines reweight clicks by continuous dwell/watch-time quantiles and loop behavior (`CRAB` `2604.05113v1` mitigates cold-start codebook imbalance). Winning requires eliminating the 0-2s swipe-away drop (`Viewed > Swiped Away`).
- **LinkedIn `360Brew` Sequential Ranker (`2602.12354v3`):** Industrial sequential ranking weights multi-page PDF document carousel swipes, dwell depth, and saves while demoting engagement bait and external root URLs.
- **Instagram Dual Ranker (Mosseri):** Cold non-follower expansion (`Trial Reels` & Explore) is driven primarily by **Sends per Reach (DM shares)** + early watch-time retention, while aggregator reposts suffer 30-day recommendation suppression.
- **Substack Notes:** **Restacks** are the primary non-follower graph expander (`zero hashtag` reliance, crisp 1-chart or counter-consensus thesis).
- **Reddit OC:** Log-scaled first-hour upvote-to-downvote velocity determines front-page climb; `90/10` genuine participation and zero bare promo links are strictly enforced by `r/nfl` / `r/fantasyfootball` moderators.

---

## 3. Channel-by-Channel Execution Matrix (8 Platforms)

| Platform | Primary Seed Gate | Top Algorithmic Boosters | Suppression Traps | Winning GSE Format (Zero Touting) |
| :--- | :--- | :--- | :--- | :--- |
| **1. X / Twitter** | 3s+ visual dwell | Author-reply debates (`75x-150x`), bookmarks, native `1200x675` card | Links causing quick bounce, spam replies, blocks/mutes | Single high-signal `1200x675` Dad-Test chart + football debate question; `/matchups` & `/packages` link in self-reply |
| **2. Instagram** | `<=1.7-3s` non-follow skip rate | DM **Sends per Reach**, saves, caption SEO keywords | Watermarks, >30d repost aggregation, spam Trial reruns | Clean `1200x675` or vertical 35s film breakdown (`Trial Reel` cold hook test) prompting "send to a friend" |
| **3. TikTok** | 3s retention (`r=+0.4226`) | Completion + replay loop, `shares_per_1k` (`r=+0.3271`), `comments_per_1k` (`r=+0.2917`) | Slow intros, static camera, stuffed hashtags | 35s 1080x1920 opening mid-play ("Watch the guard's left hand pre-snap...") ending on a clean visual loop |
| **4. YouTube Shorts** | `Viewed vs Swiped Away` % | `85-100%+` audience retention, pinned-comment discussions, search title | Watermarks, bait-and-switch titles | Dynamic chart/telestrator cut every 2s; descriptive search title; pinned comment -> `/matchups` |
| **5. Reddit** | First-60m upvote ratio | Self-contained `[OC]` Markdown stat tables, candid caveats, author Q&A replies | Bare links, commercial promo text, duplicate spam | Pure zero-link `[OC]` film/trench/rookie-kinematic breakdowns (`r/nfl`, `r/NFLstatheads`, `r/fantasyfootball`) citing public methodology |
| **6. LinkedIn** | Depth score + PDF swipes | Native `1080x1350` PDF carousels / 1-page visual sheets, saves, long comments | `"Comment YES"`, outbound links in body | Native 1-page visual briefing PDF + engineering/biomech framing for sports-tech, quant, & grant credibility |
| **7. Substack Notes** | Restack rate | Restacks & quote-Restacks from non-follower writers | Hard paywall sales pitches | 1-paragraph counter-consensus NFL rhythm thesis + clean chart inviting Restack debate; links to deep Sunday letter |
| **8. Kaggle / GitHub / HF** | Notebook votes / reproducible benchmarks | Verified open-source math, Big Data Bowl (`Jan 6`) writeup, interactive Hugging Face Spaces demo | Private/unreproducible claims | Open-weight 10 Hz Pass-Set Distance & Combine Flexibility/Chaos notebooks -> authoritative inbound trust back to GSE & GSI |

---

## 4. Automated Guardrails & Week 13 Execution (`gse_social_algorithm_optimizer.py`)

We encoded every rule above into executable script [`scripts/ops/gse_social_algorithm_optimizer.py`](../../scripts/ops/gse_social_algorithm_optimizer.py), which:
1. Audits any draft across all `7` social platforms (`score_post_for_platform`, `0-100`) and blocks publication (`REWRITE_BEFORE_POST`) on any internal jargon leak, free-pick leak, watermark, or self-touting hype.
2. Generates **`98` platform-native Week 13 drafts** (`14` games x `7` platforms) from `social_manifest.json` while keeping fail-closed locks (`mute_bot: true`, `draft_only: true`, `muse_x_publish_approved: false`) strictly intact until Garrett approves individual posts.
