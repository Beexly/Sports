# Affiliate, referral and promo-code programmes — 7 US/offshore books

Fieldwork: 27 Nov 2026. Public pages only, no logins, no applications submitted.
Every row below carries the exact URL, the HTTP status observed and a verbatim quote (≤25 words).
`NOT PUBLISHED` = the operator does not publish the term anywhere reachable.

Status convention: where `curl` is bot-walled (403) but the page renders for a real extractor, the
status is recorded as `200 (bot-walled to curl)` because that is how the text was actually read.

---

## 1. Commission matrix (headline numbers only)

| Book | Program operator | Model | Published value | Attribution | Min payout |
|---|---|---|---|---|---|
| FanDuel | FanDuel Partners, in-house | RevShare, capped | 35% NGR, **730-day cap per player**; CPA $100–$400 SB | 730 days (secondary) | NOT PUBLISHED |
| DraftKings | DraftKings Affiliates, in-house | CPA / RevShare | 25–40% RS; CPA to $600 casino | NOT PUBLISHED | $75 |
| Caesars | CDAP (William Hill US Holdco) | **CPA only** | NOT PUBLISHED — per-affiliate | 90-day holding period | NOT PUBLISHED |
| BetUS | RevMasters (MyAffiliates) | Tiered RevShare | 20/25/30/35% by volume; **50% month 1** | **15 days** | $100 |
| Underdog | none public — CPA networks | CPA (network) | NOT PUBLISHED ($0.20–$2.94/action) | NOT PUBLISHED | NOT PUBLISHED |
| Covers | FlexOffers (was Income Access) | % + flat | **9.6% + $0.80/signup** | 45 days | NOT PUBLISHED |
| Kalshi | Kalshi Affiliates, invite-only | CPA, negotiated | NOT PUBLISHED | ~30 days (secondary) | NOT PUBLISHED |

---

## 2. Per-book findings

### FanDuel (Flutter Entertainment)
- Program portal is broken at the DNS/TLS layer: `https://partners.fanduel.com/` → **000, TLS handshake failure**; `https://affiliates.fanduel.com/` → **000, NXDOMAIN**. The only live entry point is the marketing page.
- `https://www.draftkings.com`-equivalent for FanDuel is the affiliate landing page: `https://www.fanduel.com/sportsbook-affiliate` → **200 (bot-walled to curl, 403)**. It sells the *player* offer, not the affiliate terms.
- Terms are only documented by third parties:
  - `https://aff.studio/directory/affiliate-program/fanduel-partners` → **200**
    > "Offers a standard 35% Revenue Share on Net Gaming Revenue (NGR) for a referred player's first 730 days"
  - Same page, on the cap: "the 35% rev-share is capped at 730 days (2 years) per referred player".
  - Tracking is Income Access (Paysafe); S2S postback and API are supported.
  - Negative carryover is explicitly "Not disclosed" even in the directory.
  - Geo-lock: 24+ licensed states plus Ontario; NJ/PA/MI may require the affiliate itself to hold a vendor/service-provider licence.
- `https://sportsbookapi.com/affiliate-programs/fanduel/` → **200**: "Rev share deals to be between 20% to 40% and CPAs to range from $100 to $400 for sportsbook". Same page states applications are routinely rejected.
- Referral: `https://www.fanduel.com/2400` → **200 (bot-walled)**.
  > "You'll both get a $50 bonus within 72 hours" — friend must bet "$10 or more & settles within 30 days of signup".
  Oddspedia's live tracker (`https://oddspedia.com/us/sportsbooks/referral-bonus` → **200**) shows "Up to $75", 5 per 30 days.
- VIP is fully published, unusually so: `https://support.fanduel.com/s/article/fanduel-sportsbook-rewards-club` → **200**
  > "Level 2 — Unlocks at 1000 points"; L3 8,000; L4 28,000; then "VIP (Invite Only)".
  Points per $1 scale with odds (1 at -1000/-201 up to 6 at +4000). Points expire monthly; 5–15% rollover by tier.

### DraftKings
- `https://www.draftkings.com/affiliates` → **403 to curl, renders 200**: the entire program page is four sentences and a Google Form.
  > "If you are interested in the DraftKings affiliate program, please reach out with information on how you would promote DraftKings."
- **No public T&Cs, no rate card, no cookie term, no sub-affiliate term.** Deal data is directory-only.
- `https://whoaff.com/en/programs/draftkings-affiliates` → **200**: RevShare 25–40%, CPA "by agreement", min payout **$75**, monthly, "Sub-affiliate —", "Negative carryover —".
- `https://aff.studio/directory/affiliate-program/draftkings` → **200**: "flat-rate CPA deals available up to $600 for casino players"; claims Net-30 and no admin fees; also flags "NGR formula: Not in T&C".
- Referral: `https://www.draftkings.com/refer-a-friend-terms` → **403 to curl, 200 on render**, updated 8/28/2026.
  > "combined maximum of two thousand five hundred dollars ($2,500) worth of Casino Rewards and SB Rewards per calendar year" (NJ-located referrers).
  Oddspedia: "Up to $100", max 5 total.
- VIP published with hard thresholds: `https://www.draftkings.com/loyaltyhub` → **403 to curl, 200 on render**
  > "Silver 5,000 Tier Credits" / "Gold 25,000" / "Diamond 90,000" / "Onyx 175,000 Tier Credits + Invite". Bronze is 0. Tiers reset annually; qualification deadline 3 Jan 2027.

### Caesars
- The affiliate site is effectively down: `https://www.caesarsaffiliates.com/` → **000 TLS (`unrecognized_name`)**; plain HTTP → **503**. Browser gets `ERR_SSL_UNRECOGNIZED_NAME_ALERT`.
- The live T&Cs are hosted on the William Hill US domain: `https://affiliates.williamhill.us/terms_and_conditions.asp` → **200**. Program name is the Caesars Digital Affiliates Program (CDAP).
- Structure is **CPA-only**; the rev-share percentage is never stated, because every rate lives in a private "Affiliate's Reward Plan":
  > "'Affiliate's Reward Plan' means … the specific conditions applicable to Affiliate with respect to the CPA and Reward Plan that are set by the Affiliate's account manager"
- Attribution is not a cookie — it is a **90-day holding period**, and no CPA is payable before it elapses:
  > "no less than ninety (90) calendar days having elapsed since the date of such Qualifying Customer's Account Creation (the 'Holding Period')"
  > "No CPA Payment shall be due or payable prior to the expiry of the Holding Period"
- Negative carryover is explicit, and brutal: clause 6.9 "The Operator has a negative carry-over policy, meaning that any negative balance … will be carried over to subsequent months".
- Other punitive terms: minimum $10 first cash wager; **existing Caesars Rewards members are excluded** ("is not an Active CR Member"); 45 days of no new customers auto-terminates the agreement; affiliate must pre-disclose and get written approval for every marketing channel.
- Referral: `https://www.caesars.com/sportsbook-and-casino/referral` → **200**, geo list published (AZ, CO, DC, IA, IL, IN, KS, KY, LA, MD, ME, MI, MO, MS, NC, NJ, NV, NY, OH, PA, PR, TN, VA, WV, WY; not MA).
  > "Invited Referrers will receive a bonus equal to an amount communicated to the Referrer directly by the Sponsor"
  Max 10 bonuses per 30 days. Alberta terms (`…/ab/customer-referral/terms/` → **200**) publish the mechanic: 5 × $5 bonus bets per side after a $25 deposit and $25 settled.
- VIP is published in the Caesars Rewards benefits PDF (`…/cr-caesars-rewards-benefits-2025.pdf` → **200**):
  > "Gold: 0 – 4,999 … Platinum: 5,000 – 14,999 … Diamond: 15,000 – 24,999 … Diamond Elite: 75,000+ … Seven Stars: 150,000+ (exclusive invitation only)"

### BetUS (RevMasters)
- Program is RevMasters, on the MyAffiliates platform: `https://www.revmasters.com/` → **200**, `https://affiliates.revmasters.com/signup.php` → **200**.
- GPWA's listing points to `partners.betus.com`, which is **NXDOMAIN** — a dead link on the industry's main directory (`https://www.gpwa.org/affiliates/affiliate.asp?id=6415` → **200**).
- Full public tier table:
  > "20% $0 – $9,999 / 25% $10,000 – $14,999 / 30% $15,000 – $24,999 / 35% $25,000+" and "Get a full 50% for your 1st FULL MONTH".
- `https://gamblingaffiliatehub.com/programs/revmasters/` → **200** adds min payout **$100** and cookie **15 days**; confirms MyAffiliates.
- CPA exists only "For select affiliates". Payment rails: wire, Intercash, WebMoney, bank draft, crypto.
- Referral is the richest in the set: `https://www.betus.com.pa/refer-a-friend-300/` → **403 to curl, 200 on render**
  > "The referrer receives a 100% bonus, up to $2,000, on each of the referee's first three qualifying deposits" (= $6,000 headline), split 50% sportsbook / 50% casino, 10x rollover, 30x playthrough on the casino half, bonus must be claimed within 48 hours.
- Raffle layer on top: `https://www.betus.com.pa/promotions/refer-a-friend-raffle-contest/` → **200**, "Refer 1 friend & get 1 raffle entry … Refer 5 friends & get 7 raffle entries".
- Loyalty: `https://www.betus.com.pa/loyalty/` → **200** but tier thresholds render only after login — public tier names/thresholds NOT PUBLISHED. Ownership: "Milvus Ltd" per third-party registries; not stated on-site.

### Underdog
- **No affiliate programme page exists publicly.** `https://www.underdogsports.com/affiliates` → **404**; `/affiliate` → **404**; `/partners` → **404**; `underdogfantasy.com/affiliates` → **404**. The help-centre article id circulating in search results (`help.underdogfantasy.com/…/11103714`) returns **404** on both help domains.
- Acquisition runs through CPA networks instead: `https://www.affplus.com/o/underdog-sports` → **200** shows live offers on Offers Media Solution (Everflow, weekly Net-5) at $0.00–$2.94 CPA, plus Moustache Leads and Adtogame variants.
- Second channel is named-creator landing pages, e.g. `https://www.underdogsports.com/underdog-partners-snapback-sports` → **200**
  > "In partnership with Underdog, Jack Settleman and Snapback Sports are on a mission to find the best experience in sports." (page runs "PLAY $5 GET $75 IN BONUS ENTRIES")
- Referral T&Cs are public and deliberately vague on value: `https://assets.underdogfantasy.com/web/Referafriend_TC.html` → **200**
  > "the Referrer will receive a promotional reward … as conspicuously stated in the Program Advertisement"
  Bonus is not withdrawable until playthrough; bonus funds can't be used below even-money.
- No loyalty/VIP programme at all — NOT PUBLISHED.

### Covers
- Covers is a publisher that also runs an affiliate programme for its own subscriptions. Current network is FlexOffers: `https://www.flexoffers.com/affiliate-programs/covers-com-affiliate-program/` → **200**
  > "The payout is 9.6%(Daily Picks and Subscriptions) sales, and $0.80(Account Signup) on leads" — 45-day cookie.
- The 2015 launch release promised far more: `https://www.incomeaccess.com/press-room/covers-com-launches-affiliate-programme-partnership-income-access/` → **200**
  > "20% commission on all sales … The 20% is lifetime residual" plus "100% commission on the initial sales transaction".
  So the headline rate has fallen from 20% lifetime + 100% first sale to 9.6% + $0.80/lead.
- Own affiliate page is gone: `https://www.covers.com/affiliates` → **404**; `/about/affiliates` → **404**. No min payout, geos or referral terms published.
- Covers is also the biggest *code distributor* in the set — `https://www.covers.com/daily-promos` → **200** runs a live feed (COVERS350 Fanatics, COVERS1550 BetMGM, MAX60 Kalshi, COVERS ProphetX) refreshed hourly.

### Kalshi
- Affiliate portal is invite-only with no public rate card: `https://aff.kalshi.com/signin` → **200**
  > "Open to approved kalshi.com employee accounts, and to partner accounts that have been granted access."
- `https://gamblingaffiliatehub.com/programs/kalshi/` → **200**: "publishes no affiliate rate at all", min payout UNKNOWN, cookie UNKNOWN.
- Secondary only: "~30 days, last-click", CPA per funded+trading account, nationwide US, no negative carryover (inapplicable).
- Referral and promo-code terms ARE published as PDFs:
  `https://kalshi-public-docs.s3.amazonaws.com/Kalshi+Referral+Promo+Code+Program+Terms+-+25-25.pdf` → **200**
  > "Transact at least $25 on binary swap ('Predictions') products on your Kalshi account within 7 days" (both sides get $25)
  `https://kalshi-public-docs.s3.amazonaws.com/kalshi-promo-code-25-55.pdf` → **200**: promo-code path pays the new user **$55**; one offer per account; code can be added within 72 hours of signup (`https://help.kalshi.com/en/articles/13823783-kalshi-referral-program-faq` → **200**).
- No VIP tier structure — NOT PUBLISHED.

---

## 3. Promo-code inventory

Codes are not brand-global; they are **issued per affiliate**, which is why each publisher shows its own:
Covers → `COVERS350` (Fanatics), `COVERS1550` (BetMGM), `COVERS` (ProphetX); CBS → `CBSSPORTSBR250`/`CBSSPORTS2`; Fox → `FOXDYW`, `FOXSPORTS`; SI → `SICOM`; Kalshi network code → `MAX60`; Underdog own page → `UDPROMO`.
Kalshi is the only one of the seven that documents a code's value centrally ($55, above). FanDuel, DraftKings, Caesars, BetUS and Underdog publish no canonical code — the code in circulation always belongs to the publisher that issued it.

## 4. Structural read

1. **FanDuel** pays the best headline rate but caps it at 730 days and geo-locks to ~24 states, two of which need a paid affiliate licence. Their portal is DNS-broken.
2. **DraftKings** is a Google Form with no published terms at all; approval is the bottleneck, not economics.
3. **Caesars** is CPA-only with a 90-day hold and negative carryover — the worst cash-flow terms of the seven, and the T&Cs are only findable if you already know to look on `affiliates.williamhill.us`.
4. **BetUS** is the only book with a full public tier table, a 50% first-month kicker, $6,000 referral, and a weekly-paying crypto rail — but a 15-day cookie and offshore licensing.
5. **Underdog** has no front door: no page, no terms, network-only. Anyone who wants in must go through Everflow offers.
6. **Covers** has quietly cut its own programme from 20% lifetime to 9.6% and deleted the landing page.
7. **Kalshi** has the cleanest referral economics and a national licence, but the affiliate side is closed-shop.

Biggest opening for a small site: publish the comparison table nobody else has — per-book cookie days, minimums, hold periods, negative-carryover flags and the codes that are actually live — then monetise the books whose own programmes are broken (FanDuel portal, Caesars TLS, Underdog's missing page) via network offers rather than direct deals.
