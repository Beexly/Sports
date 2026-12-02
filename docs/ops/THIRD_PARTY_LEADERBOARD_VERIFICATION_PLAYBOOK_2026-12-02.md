# Third-Party Verified Leaderboard & Funnel Playbook (2026-12-02)

Goal: Get Galaxy Sports Edge (`GalaxySportsEdge`) independently timestamped, tracked, and ranked on trusted external leaderboards without selling picks on third-party marketplaces or leaking paid member plays before kickoff.

## Two-Lane Paywall Law (Non-Negotiable)

| Lane | Platforms | Pre-Kickoff Visibility | Allowed Submissions |
| :--- | :--- | :--- | :--- |
| `SEALED_PREKICKOFF_MODEL_BOARD` | The Prediction Tracker, NFL Pickwatch, Cappers Monitor, Covers King of Covers | Hidden / locked before kickoff | Weekly pre-kickoff model ratings, totals, and contest selections only. Never export member-only props or paid tickets. |
| `PUBLIC_FREE_SHOWCASE_ONLY` | Betstamp, Action Network | Public immediately to followers | Strictly 1-2 explicitly flagged `tier="free"` + `publish_allowed=True` plays per week. Zero paid, pro, member, VIP, or PASS rows ever leave GSE. |

---

## Email #1: The Prediction Tracker (Todd Beck)

**Target:** `https://www.thepredictiontracker.com/` (look up Todd Beck submission email / contact form on `prednfl.html` or `nflresults.php`)
**Subject:** `NFL Computer Model Addition Request: Galaxy Sports Edge`

```text
Hi Todd,

I run the NFL prediction model at Galaxy Sports Edge (https://www.galaxysportsedge.com) and would love to submit our weekly pre-kickoff computer model ratings and projections to The Prediction Tracker for independent grading against the Vegas line.

- Model Name: Galaxy Sports Edge
- Website / Funnel Link: https://www.galaxysportsedge.com/record?utm_source=prediction_tracker&utm_medium=leaderboard&utm_campaign=verified_record
- Delivery Format: Weekly plain-text or CSV table delivered by email or static HTTPS endpoint prior to Thursday Night Football and updated ahead of Sunday early kickoffs.
- Team Codes: Standard NFL abbreviations (KC, LA, DAL, SEA, BUF, NE, HOU, PIT, etc.) paired with predicted margins, composite team strength ratings, and straight-up/ATS leans.

Please let me know your preferred weekly submission deadline and exact column formatting, and I will have our automated weekly packet sent ahead of Week 13 Thursday kickoff.

Best,
Garrett
Galaxy Sports Edge
https://www.galaxysportsedge.com/record?utm_source=prediction_tracker&utm_medium=leaderboard&utm_campaign=verified_record
```

---

## Email #2: NFL Pickwatch (Expert / Model Column Listing)

**Target:** `https://nflpickwatch.com/` (create public handle `GalaxySportsEdge` immediately, then contact support/editorial to register an official computer model row)
**Subject:** `Official Computer Model Column Application: Galaxy Sports Edge`

```text
Hello Pickwatch Team,

We operate the quantitative NFL projection system at Galaxy Sports Edge (https://www.galaxysportsedge.com) and publish cryptographically pre-committed game records at /record and /proof.

We would like to register Galaxy Sports Edge in Pickwatch's tracked expert/model table for Straight Up, ATS, and Over/Under scoring with an attribution link back to:
https://www.galaxysportsedge.com/record?utm_source=nfl_pickwatch&utm_medium=leaderboard&utm_campaign=verified_record

We can submit picks on your standard schedule each week before kickoff. Let us know what onboarding steps or verification feed you prefer.

Thank you,
Garrett
Galaxy Sports Edge
```

---

## 5-Minute Platform Claim Checklist

Use exact handle `GalaxySportsEdge` everywhere so leaderboard searches map directly to your brand. Do NOT enable rev-share pick selling.

1. **Cappers Monitor (`https://www.cappersmonitor.com`)**
   - Register free monitoring profile (`GalaxySportsEdge`), choose monitoring-only (skip tout sales packages).
   - Submit weekly pre-kickoff plays from `sealed_monitors_week13.md` / `prediction_tracker_week13.csv` prior to kickoff so they stay masked until game start.
   - Profile Bio Link: `https://www.galaxysportsedge.com/record?utm_source=cappers_monitor&utm_medium=leaderboard&utm_campaign=verified_record`

2. **Covers King of Covers (`https://www.covers.com`)**
   - Claim handle `GalaxySportsEdge` and enter weekly NFL contest picks before kickoff lock.
   - Profile Bio Link: `https://www.galaxysportsedge.com/record?utm_source=covers_king&utm_medium=leaderboard&utm_campaign=verified_record`

3. **Betstamp (`https://www.betstamp.com`) -- FREE SHOWCASE PLAYS ONLY**
   - Claim public profile `GalaxySportsEdge` (leave profile public ONLY for verified CLV proof on free plays; never enter member/pro tickets).
   - Copy eligible plays exclusively from `free_showcase_social_week13.md` (when `eligible_count > 0`; if zero, wait for explicit free-play staging).
   - Profile Bio Link: `https://www.galaxysportsedge.com/record?utm_source=betstamp&utm_medium=leaderboard&utm_campaign=verified_record`

4. **Action Network (`https://myaction.app/GalaxySportsEdge`) -- FREE SHOWCASE PLAYS ONLY**
   - Claim username `GalaxySportsEdge`, keep free showcase plays synced with `free_showcase_social_week13.md`.
   - Profile Bio Link: `https://www.galaxysportsedge.com/record?utm_source=action_network&utm_medium=leaderboard&utm_campaign=verified_record`

---

## Activating Badges on `galaxysportsedge.com/record` & `/proof`

Once you claim any profile URL above, add its `https://` URL to Vercel (`pick-pilot-s-projects/sports-web`) environment variables and redeploy. `<ExternalVerifiersPanel />` stays hidden (`null`) until valid `https://` allowlisted URLs are present:

| Platform | Vercel Env Variable | Allowed Hosts |
| :--- | :--- | :--- |
| The Prediction Tracker | `NEXT_PUBLIC_VERIFIER_PREDICTION_TRACKER_URL` | `thepredictiontracker.com`, `www.thepredictiontracker.com` |
| NFL Pickwatch | `NEXT_PUBLIC_VERIFIER_PICKWATCH_URL` | `nflpickwatch.com`, `www.nflpickwatch.com` |
| Cappers Monitor | `NEXT_PUBLIC_VERIFIER_CAPPERS_MONITOR_URL` | `cappersmonitor.com`, `www.cappersmonitor.com` |
| Covers King of Covers | `NEXT_PUBLIC_VERIFIER_COVERS_URL` | `covers.com`, `www.covers.com` |
| Betstamp | `NEXT_PUBLIC_VERIFIER_BETSTAMP_URL` | `betstamp.com`, `www.betstamp.com`, `app.betstamp.com` |
| Action Network | `NEXT_PUBLIC_VERIFIER_ACTION_NETWORK_URL` | `actionnetwork.com`, `www.actionnetwork.com`, `myaction.app` |
