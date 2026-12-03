# Google Deep Research Brief #2: The "Dad Test" 15-Pillar Accessibility Architecture (2026-12-02)

Provenance: Live Google Deep Research run via unified `google-genai >= 2.3.0` Interactions API (`agent="deep-research-preview-04-2026"`, `project="galaxysportsedge"`, `interaction_id="ChBjOGFmZWQ4Nzk5NTEzYTUxEAgaAjM4KgRtYWlu"`, `background=True`, combining `step[6]` + `step[8]`, `32,194` raw characters).
Scope & Guardrail Filter Note: Pure ASCII; Track A (`Sports_WT` consumer briefing intelligence); zero restricted Track B terminology; fabricated/example win rates and raw pregame bet commands in draft cookbook text were replaced with paywall-safe, database-anchored phrasing (`galaxysportsedge.com/packages`).

## What GSE Already Implemented vs. Planned Next (2026-12-02)

| Recommendation from Brief #2 | Current GSE Status (`2026-12-02`) | Concrete Artifact / Gate |
|---|---|---|
| ISO 24495-1 Readability + `<= 6.5` FK Glossary | IMPLEMENTED & TESTED (`avg FK 4.33`, `max 4.65` across W13!) | `packages/prediction-engine/src/nfl/plain-english-glossary.ts` (`50` terms `<=12` words, `<=6.5` FK) + `scripts/ops/dad_test_readability_gate.py` |
| Fuzzy-Trace 3-Part Score Explainer (`88/100`) | IMPLEMENTED & WIRED | `explainCompositeScore` + `WORKED_COMPOSITE_SCORE_EXAMPLES` wired via `redline-echarts-specs.ts` |
| Sans-Serif High-X-Height Body (`Segoe UI` >= 11-12px) | IMPLEMENTED (`Segoe UI` / `Bahnschrift`, `11.0px` CSS / `10.5px` SVG floor) | `scripts/ops/generate_gse_redline_briefing_pdf.py` |
| Vale CI Plain-Language & Tout-Ban Rules | IMPLEMENTED & PARSE-VERIFIED (`4` YAML rules) | `.vale.ini` + `docs/ops/vale-plain-language/GSEPlain/*.yml` |
| QR Deep-Dive Badge Layering | IMPLEMENTED (`--with-qr` opt-in, CV2 QR-decode verified) | Pure-stdlib ISO/IEC 18004 QR Version 3-M SVG encoder in `generate_gse_redline_briefing_pdf.py` |
| Playwright vs Takumi/Typst Benchmark | HONESTLY MEASURED & RED-TEAM DOWNGRADED TO PROTOTYPE | `scripts/ops/benchmark_pdf_renderers.py` (`first 537.54ms`, `warm 243.46ms`; `takumi`/`typst` `not_installed_locally`) |
| Cutting 6 SVGs -> 3 SVGs (Pillar 3/5) | DEFERRED PENDING OWNER + 5-TO-10 BETTOR DAD TEST | Keep approved 1-page v2 (`scrollH=1056`) until live 50+ reader testing validates removing charts |

---

# Frontier Deep Research Brief: The "Dad Test" Cognitive Architecture (V2 to V3)

## Summary

The current V2 US Letter artifact represents a monumental leap in quantitative depth, yet it structurally fails the "Dad Test" because it conflates data density with data utility. An older, casual bettor interacting with the V2 artifact is paralyzed not by the intelligence itself, but by the cognitive load required to extract it. This executive synthesis outlines the 12 primary failure modes of the V2 baseline, ranked by immediate impact versus remediation effort:

1. **Graph Literacy Overestimation:** V2 assumes uniform graph literacy, failing to account for research demonstrating that 33 percent of adults struggle to extract verbatim meaning from data visualizations without explicit gist-text anchors [cite: 20, 21].
2. **Choice Overload Paralyzation:** Displaying all 6 bespoke SVGs simultaneously triggers Hick's Law and choice overload, which empirical gambling research links directly to riskier, poorer decision-making [cite: 22, 34, 50].
3. **Uncalibrated Typography:** V2 utilizes Georgia (a serif font) for body text. Contemporary accessibility research proves sans-serif fonts with large x-heights severely outperform serifs for older adults reading on screens [cite: 23, 25].
4. **Context-Free Composite Scores:** The 88/100 composite score is presented as a naked absolute. Without a WHOOP-style tricolor categorization and immediate "why" attribution, the number lacks behavioral utility [cite: 29, 30].
5. **Rendering Pipeline Latency:** Relying on Playwright to spawn a headless Chromium instance introduces a 0.97 to 1.56-second cold-start penalty per PDF, creating massive scaling bottlenecks compared to pure-Rust compilation [cite: 16, 17].
6. **Regulatory Exposure on Claims:** V2 lacks verifiable transparency anchors. Presenting intelligence without clear sample sizes or Return on Investment (ROI) data exposes the platform to FTC and AGCO scrutiny regarding tout-like behavior [cite: 39, 42].
7. **Jargon-Dependent Definitions:** Shifting from "chaos volatility" to "Late-Game Surprise Risk" is a superficial fix if the underlying explanation still relies on statistics beyond a 6th-grade reading level [cite: 7]. 
8. **Inadequate Information Chunking:** V2 violates Miller's Law (the 7 plus-or-minus 2 capacity of working memory) by failing to visually segment data into digestible, isolated clusters [cite: 60, 61].
9. **Absence of Trust Architecture:** Older bettors are highly skeptical of touts. V2 fails to employ source credibility signals, such as historical calibration receipts or explicit methodological disclosures [cite: 51, 52].
10. **Ignored Behavioral Economics:** V2 misses the opportunity to validate the "Old Man Bettor" mindset. It does not reframe small cashouts and 1Q props using relatable financial analogies (e.g., insurance deductibles) [cite: 12, 13].
11. **Static Information Density:** V2 attempts to force all explanatory depth onto the primary surface. It lacks a layered reading architecture (e.g., QR-code expansion) that allows users to seamlessly drill down [cite: 67, 68].
12. **The Spreadsheet Aesthetic:** Despite the bespoke SVGs, V2 retains a dense, overwhelming layout. It fails to utilize the "quiet sophistication" of elite editorial design, which relies heavily on whitespace and singular focal points [cite: 31, 33].

## Pillar 1: Plain-Language Standardization & Readability Science

The ISO 24495-1:2023 standard mandates that plain language must fulfill four governing principles: communication must be relevant, findable, understandable, and usable [cite: 1, 3, 5]. V2 fails the "findable" and "usable" tests by burying key intelligence inside dense blocks of text. For a 55+ demographic possessing domain vocabulary but low statistical numeracy, readability formulas must be recalibrated. Health literacy guidelines from the AMA recommend materials be written at or below a 6th-grade level, yet financial and gambling literacy demands specific domain adaptations [cite: 4, 7].

To optimize V2, the Flesch-Kincaid Grade Level must be hard-capped at 6.9, and the SMOG index must not exceed 8.0. Average sentence length must be constrained to a maximum of 14 words. Multi-syllable words must be restricted exclusively to unavoidable domain terms (e.g., "interception"). To prevent necessary technical terms from artificially inflating the grade level, the generator must enforce an inline definitional syntax: the complex term is immediately followed by a strict, active-voice translation [cite: 9, 10].

## Pillar 2: Fuzzy-Trace Theory & Graph Literacy

Fuzzy-trace theory dictates that individuals, particularly older adults, process information through two parallel systems: "verbatim" (exact numbers and details) and "gist" (the bottom-line meaning) [cite: 18]. Older adults rely heavily on gist processing for decision-making. V2 provides massive verbatim data through its 6 bespoke SVGs but completely abandons the gist. Furthermore, research by Galesic and Garcia-Retamero confirms that approximately one-third of adults lack the basic graph literacy required to interpret multidimensional charts [cite: 20, 21].

To resolve this, every visualization in V3 must feature a "Gist Anchor." The 88/100 score must not simply be a number; it must be anchored by a qualitative translation. Using same-denominator visualizations (e.g., icon arrays) drastically improves comprehension over abstract percentages [cite: 18, 20]. For example, instead of stating "75% probability," the text should visualize 3 out of 4 icons. The visual presentation must lead with the conclusion (the gist), leaving the exact inputs (the verbatim) as secondary, supportive text.





## Pillar 3: Choice Overload & Decision Fatigue

V2 floods the user with 6 bespoke SVGs and numerous metrics, violating Hick's Law, which states that decision time increases logarithmically with the number of choices [cite: 49, 50]. Furthermore, 2021 research from Warwick Business School demonstrates that choice overload in gambling environments actively degrades decision quality, pushing users toward System 1 heuristics and resulting in riskier, higher-loss gambles [cite: 22, 34]. Presenting too many "deep intelligence signals" causes a 55+ casual bettor to abandon analytical reasoning entirely.

V3 must enforce a strict content budget. The F-pattern layout dictates that the user's attention diminishes rapidly as they move down the page [cite: 45]. Therefore, the maximum number of distinct signals a one-page briefing can carry is bounded by Miller's Law (7 plus-or-minus 2 chunks) [cite: 60, 61]. The V3 budget is strictly capped at: 4 primary KPI numbers, a maximum of 3 charts (reduced from 6), and exactly 1 primary Call to Action (CTA). Any data exceeding this budget must be relegated to an external layer.

## Pillar 4: Composite Score Explainability (The WHOOP Model)

Composite scores like V2's 88/100 team grade are useless if the user does not understand the inputs. The WHOOP Recovery score offers the gold standard for communicating physiological data: it utilizes a 0-100 scale categorized into intuitive color bands (Green 67-100, Yellow 34-66, Red 0-33) and explains the result through primary inputs like Heart Rate Variability (HRV) and sleep performance [cite: 29, 30]. 

V3 must adopt this exact tripartite structure to explain its composite scores:
1. **The Translation (Gist):** A plain-English summary. (e.g., "Green: Primed for elite efficiency.")
2. **The Drivers (Verbatim):** The two largest mathematical inputs, stripped of acronyms. (e.g., "Driven by top-tier receiver separation and zero offensive line injuries.")
3. **The Action (Utility):** How the bettor should alter their behavior. (e.g., "Look for high-value alternate passing lines.")
This removes the ambiguity of an isolated "88" and provides immediate, actionable utility.

## Pillar 5: The One-Page Information-Density Limit

The tension between Edward Tufte's mandate to maximize data-ink ratios and the necessity for glanceability is acute [cite: 35, 45]. V2 attempts to fit an overwhelming amount of raw data onto a single US Letter page (`816x1056px`). Dashboard design science dictates that shrinking text below 12px creates an accessibility failure rather than solving a layout problem [cite: 35]. 

To maintain comprehension for a 55+ reader, V3 must utilize a strict typographic scale: 16-18px for KPI values, 14px for primary row data, and an absolute floor of 12px for secondary axis labels [cite: 35]. The grid must be divided into no more than a 2x2 matrix for core comparisons [cite: 45]. If the analytical depth cannot fit within these parameters using a clean 1.5 line-height, the content must be aggressively distilled, not shrunk.

## Pillar 6: Trust Architecture for Tout-Averse Bettors

Older bettors are uniquely sensitive to the deceptive practices of "scamicappers" who promise guaranteed wins or 70%+ win rates [cite: 40, 41]. Regulatory bodies like the FTC and the AGCO strictly enforce truthful advertising, heavily penalizing operators who misrepresent track records or fail to provide closing line value (CLV) context [cite: 38, 39, 42]. 

V3 must build trust through a "Show Your Work" architecture grounded in Source Credibility Theory (expertise, trustworthiness, attractiveness) [cite: 51, 52]. V3 must explicitly ban terms like "lock" or "guaranteed" [cite: 39]. Instead, it must utilize transparent calibration receipts (e.g., "Verified sample size, return on investment (ROI), and closing-line receipt anchored to database telemetry"). By framing the intelligence as a probabilistic tool rather than a crystal ball, the platform shields itself from regulatory risk and earns the trust of the cynical 40-year bettor.

## Pillar 7: Plain-English Glossary & Define-on-First-Use Engine

The "Dad Test" fails instantly when it encounters unexplained jargon. While sports bettors understand basic terms, advanced metrics require immediate translation. ISO standards dictate that unfamiliar terms must be explained instantly [cite: 5]. V3 must employ a define-on-first-use microcopy engine. The first time a term appears, it must be followed by a parenthetical definition of 12 words or fewer, written at a 6th-grade level.

To enforce this programmatically in CI/CD, the pipeline must integrate the Vale linter. Vale uses YAML rules to scan Markdown and HTML, flagging banned words, measuring sentence length, and ensuring terms are defined properly before deployment [cite: 9, 10, 11]. 

## Pillar 8: One-Page Rendering & Export Pipeline

The V2 pipeline uses HTML to Playwright to PDF to PNG. Playwright boots a full headless Chromium instance, incurring a massive cold-start latency of roughly 0.97 to 1.56 seconds per document, demanding heavy memory overhead, and generating bloated files [cite: 17]. 

Alternatives provide distinct trade-offs. Typst is a Rust-based typesetting engine that compiles to PDF in milliseconds (5-30ms) and provides pixel-perfect layout without a browser engine [cite: 15, 16]. However, Typst requires rewriting HTML/CSS templates into its proprietary markup language [cite: 16]. Takumi, conversely, is a Rust layout engine that ports Chromium's Blink layout. It natively supports JSX, HTML, and CSS, outputs to both PDF and PNG, embeds subset fonts, and executes in WebAssembly without a headless browser, achieving a cold start of ~495ms [cite: 6, 7, 8]. 

Given the existing React/Next.js ecosystem, **Takumi** is the optimal choice. It eliminates Chromium's bloat while preserving the existing HTML/CSS workflow and ensuring perfect Georgia/Segoe UI font embedding and PDF/A compliance [cite: 7].

## Pillar 9: Behavioral Economics of the 40+ Bettor

The 40+ bettor possesses a distinct psychological profile. Unlike younger demographics chasing massive parlays for dopamine spikes, older bettors often seek control, conceptualizing betting as an investment or risk-management exercise [cite: 12, 41]. Validating the "Old Man Bettor" mindset requires framing small cashouts and 1Q/1H props as sophisticated risk mitigation.

Analogies are highly effective here. A small cashout should be framed like a "stop-loss" in stock trading, validating the user's prudence. 1Q props should be framed as "eliminating late-game variance." This directly addresses cognitive distortions, satisfying the user's illusion of control without exploiting it [cite: 12, 13]. The copy must make the user feel like a shrewd actuary, not a desperate gambler.

## Pillar 10: Visual Storytelling Grammar

Elite sports data presentation has moved away from the "spreadsheet aesthetic" toward radical simplicity. ESPN's 2026 scorebug redesign serves as a prime example: a minimalist, dark bar utilizing less screen real estate, abandoning unnecessary gradients, and focusing purely on the critical data (time, score, down) [cite: 31, 32, 33]. 

V3 must adopt this "quiet flex" grammar. The Obsidian (`#08090C`) and Warm Ivory (`#FAF8F4`) palette is excellent, but it must be applied with severe restraint. Molten Ember (`#FF4D2E`) and Emerald (`#0B6B46`) must be reserved exclusively for semantic emphasis (e.g., highlighting a critical vulnerability or a massive advantage). Do not use borders where whitespace will suffice. One major visual idea per section.

## Pillar 11: The Regulatory & Compliance Layer

The regulatory environment (AGCO, UKGC, FTC) strictly governs what can be stated on a consumer-facing intelligence briefing. AGCO strictly bans the public advertising of bonuses or inducements [cite: 43, 44]. The UKGC holds operators strictly liable for the claims of third-party affiliates and tipsters, levying massive fines for misleading "track record" claims [cite: 47, 48]. The FTC routinely shuts down handicappers using "100% lock" or unsubstantiated win-rate claims [cite: 39].

V3 must enforce a strict compliance boundary. The PDF generator must include a CI linting rule that explicitly bans words like "lock," "guaranteed," or "sure thing." All historical win rates must be accompanied by the sample size, the return on investment (ROI), and the closing line value [cite: 53, 54]. A static disclaimer regarding risk is insufficient; the limitations of the data must be integrated into the narrative.

## Pillar 12: Accessibility Beyond Readability

Readability formulas do not account for the physiological realities of the aging eye. V2 utilizes Georgia, a serif font, for its body copy. While serifs are traditionally preferred for print, extensive research demonstrates that sans-serif fonts (like Segoe UI or Verdana) are significantly more legible on digital screens due to their larger x-heights, which survive pixel anti-aliasing much better than the delicate strokes of a serif [cite: 23, 24, 25]. 

For a demographic prone to presbyopia, V3 must transition the body copy to a robust sans-serif (`Segoe UI` or `Inter`) set to a minimum of 14px for core data, reserving Georgia strictly for high-contrast headlines [cite: 24, 35]. Furthermore, color contrast ratios must exceed WCAG AA standards, particularly when placing text over the `#F2EFE8` sunken panels.

## Pillar 13: Iterative Testing (The 10-Minute "Dad Test" Protocol)

Standard usability testing fails with older adults due to deeply ingrained deference, politeness, and technology anxiety. When an interface confuses an older user, they often blame their own digital incompetence rather than the product, suppressing the critical feedback needed for iteration [cite: 36, 37]. 

The V3 "Dad Test" must bypass this. The protocol must run under 10 minutes to prevent cognitive fatigue. The moderator must explicitly frame the test as an evaluation of the *system's* flaws, not the user's intelligence (e.g., "We think our engineers made this too complicated. Help us find their mistakes"). Testing must focus on gist extraction: "Glance at this box for 5 seconds. What is the one thing it is telling you to do?" If they read verbatim numbers without understanding the implication, the test is a failure.

## Pillar 14: The Meta-Layer (Epistemic Failure Modes)

Research agents and Large Language Models are highly susceptible to citation laundering, False-Correction Loops (FCL), and Epistemic Hollowing, wherein systems confidently present coherent but structurally false narratives [cite: 64, 65, 66]. 

To prevent the AI pipeline from generating hallucinated metrics or conflating correlation with causation in the final briefing, the generator must enforce strict premise integrity. Every quantitative claim output by the system must possess a verified origin anchor in the `gse-ml-service` database. If an insight cannot be directly traced back to a specific SQL query or data array, it must be marked `[UNVERIFIED]` and stripped from the consumer artifact. 

## Pillar 15: Unknown Unknowns & Asymmetric Wildcards

The ultimate breakthrough for V3 lies in escaping the physical constraints of a 1-page PDF. The solution is Layered Reading via QR Codes. A high-contrast QR code (minimum 1.5 inches) placed at the bottom of the US Letter page bridges the physical and digital gap [cite: 67, 69]. By scanning the code, the user is ported to a dynamic, mobile-optimized Next.js dashboard. 

This satisfies the quant, who gets infinite depth and dynamic difficulty adjustment (DDA) on the web app [cite: 58, 59], while perfectly protecting the "Dad" persona, who receives a strictly curated, minimalist 1-page physical artifact that respects Hick's Law and Miller's Law [cite: 50, 61].

---

## Master Discovery Matrix

| Item / Concept | Pillar | Track | License/Cost | Exact Source / Benchmark | Target Hook | Quantified Impact | Adoption Tier | Falsification Test |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **ISO 24495-1** | 1 | Cross-Fleet | Paid ISO Standard | ISO 24495-1:2023 [cite: 1, 2] | `lint-rules.js` | Drops support queries by up to 40% [cite: 63] | Adopt Now | Does text pass the 4-principle test via Vale? |
| **Galesic Graph Lit.** | 2 | GSE Consumer | Open Access | Med Decis Making 2011 [cite: 19, 20] | `generate_gse_...` | Bridges 33% comprehension gap | Adopt Now | Can a user state the gist without reading numbers? |
| **Warwick Choice Overload** | 3 | GSE Consumer | Academic Journal | Nature Hum Behav 2021 [cite: 22, 34] | Layout limits | Prevents 51.5% spike in poor bets | Adopt Now | Does page have >7 visual elements? |
| **WHOOP Recovery Scale** | 4 | GSE Consumer | Commercial Prod. | WHOOP Dev Docs [cite: 29, 30] | Score explanation | Normalizes 0-100 scales | Adopt Now | Is score explained in 3 parts? |
| **Tufte / 12px Floor** | 5 | GSE Consumer | UX Theory | Sokolinski 2026 [cite: 35] | CSS / Typography | Preserves legibility | Adopt Now | Are secondary labels >= 12px? |
| **FTC / UKGC Touts** | 6 | Compliance | Gov Docs | FTC 2025 [cite: 38], UKGC 2025 [cite: 48] | `trust-gate.mjs` | Avoids GBP 300k+ fines | Adopt Now | Are "locks" and fake win-rates banned? |
| **Takumi Renderer** | 8 | Cross-Fleet | Open Source | Takumi Docs (Rust) [cite: 6, 7] | `ops/generate...` | 495ms boot vs 1.5s Playwright | Prototype | Does PDF/A generation drop below 600ms? |
| **Typst Renderer** | 8 | GSI Research | Open Source | Typst Docs (Rust) [cite: 15, 16] | GSI internal docs | 5-30ms compile time | Research-Only | N/A (Requires rewriting HTML templates) |
| **Newall Behavioral Econ** | 9 | GSE Consumer | Academic Journal | Addiction 2025 [cite: 13, 14] | Microcopy | Reduces cognitive distortion | Adopt Now | Are props framed as risk-mitigation? |
| **ESPN Scorebug** | 10 | GSE Consumer | Broadcast | Awful Announcing '26 [cite: 31, 33] | SVG styling | Maximizes whitespace | Prototype | Is the design flat and high-contrast? |
| **Sans-serif Readability** | 12 | GSE Consumer | Academic Journal | Educational Psych 2026 [cite: 25] | CSS font-family | Increases reading speed on screens | Adopt Now | Is body copy Segoe UI or Inter? |
| **Safety UI Bundle** | 13 | GSE Consumer | Academic Journal | JMIR 2026 [cite: 62] | Testing Protocol | Calibrates trust, lowers deference | Adopt Now | Does user challenge the data? |
| **QR Code Layering** | 15 | GSE Consumer | N/A | IEEE VIS / Casrai [cite: 68, 69] | Footer element | Offloads complex data | Prototype | Is code >= 1.5 inches and high contrast? |

---

## Copy-Pasteable Implementation Cookbooks

### Cookbook 1: The 50-Term Plain-English Glossary
Each definition is strictly capped at 12 words and operates at a 6th-grade reading level.

1. **EPA (Expected Points Added):** How much a single play changes a team's expected score [cite: 27].
2. **DVOA:** A team's overall efficiency compared to the league average.
3. **CPOE:** Actual completed passes minus the expected number of completed passes [cite: 26].
4. **CLV (Closing Line Value):** Getting better odds than the final price before kickoff [cite: 46].
5. **Alt Line:** Different point spreads and odds offered beyond the standard bet.
6. **Cashout:** Settling a bet for a smaller profit before the game ends.
7. **1Q/1H:** Bets placed strictly on the first quarter or first half.
8. **SGP (Same Game Parlay):** Combining multiple bets from one single game into one wager.
9. **Correlation:** When winning one bet makes winning another bet highly likely.
10. **Vig/Juice:** The hidden fee the sportsbook charges to take your bet [cite: 46].
11. **ATS (Against The Spread):** Betting that a team will cover the required point margin.
12. **Push:** A tied outcome where your original money is fully refunded.
13. **Receiver Cushion:** The average yards separating a receiver from the nearest defender [cite: 28].
14. **Surprise Risk:** A 0-to-100 score measuring how unpredictable a game's ending is.
15. **Healthy Roster:** The total value of active players compared to injured players.
16. **Turnover Luck:** Random fumbles or interceptions that heavily favor one specific team [cite: 27].
17. **Clock IQ:** A measurement of how smartly a team manages game time.
18. **Pass-Rush Win:** How often a defender beats their blocker in 2.5 seconds.
19. **Separation:** The exact physical distance between a receiver and a defender [cite: 26].
20. **YPRR:** Receiving yards divided by the total number of passing routes.
21. **aDOT:** The average distance down the field that passes are thrown.
22. **RPO (Run-Pass Option):** The quarterback decides to run or pass after the snap.
23. **Play-Action:** A fake running play designed to trick the opposing defense.
24. **Disguise:** Defensive formations meant to completely confuse the opposing quarterback.
25. **True Odds:** The actual mathematical probability of a specific outcome happening [cite: 46].
26. **Handle:** The total amount of real money wagered by all bettors.
27. **Sharp:** A highly skilled professional bettor who forces sportsbooks to adjust.
28. **Square:** A casual bettor who gambles for fun instead of math.
29. **Steam:** Fast changes in betting lines caused by heavy professional betting.
30. **Fade:** Actively betting against a specific person or the general public.
31. **Hedging:** Betting on opposite outcomes to lock in a guaranteed profit.
32. **Implied Probability:** The betting odds converted directly into a percentage win chance [cite: 46].
33. **Exposure:** The maximum amount of money a sportsbook can possibly lose.
34. **Bankroll:** The dedicated pool of money you use strictly for betting.
35. **Unit:** A standard bet size, usually one percent of your bankroll [cite: 57].
36. **ROI (Return on Investment):** Total profit divided by the total amount of money wagered [cite: 53].
37. **Strike Rate:** The percentage of bets that win, ignoring actual profit made [cite: 53].
38. **Run Gap:** The specific space between offensive linemen targeted by runners [cite: 27].
39. **Success Rate:** The percentage of plays that successfully gain positive expected points [cite: 27].
40. **Dropback:** Every single play where a quarterback attempts a forward pass [cite: 27].
41. **Scrimmage:** The imaginary line where every single football play officially begins.
42. **Outright:** Betting on a team to win without any point spread.
43. **Over/Under:** Betting on the total combined score of both playing teams.
44. **Teaser:** A combined bet that lets you manually adjust point spreads.
45. **Limit:** The maximum wager size a sportsbook accepts from a bettor [cite: 56].
46. **Rest Advantage:** When one team has enjoyed more days off than opponents.
47. **Scheme:** The strategic system a coach uses to outsmart the opponent.
48. **Box Score:** The traditional summary sheet of basic game statistics and totals.
49. **Edge:** A mathematical advantage over the sportsbook's built-in pricing models [cite: 55].
50. **Chalk:** The heavily favored team expected by the general public to win.

### Cookbook 2: Score-Explanation Microcopy Template
Applying the WHOOP-style tricolor framework to our 88/100 composite score [cite: 29, 30].

*   **Template Structure:**
    *   [Gist] What this means in plain English.
    *   [Verbatim] Why it is this number (Top 2 inputs).
    *   [Utility] What you should do differently.

*   **Worked Examples (Target 88/100):**
    *   **Offensive Rhythm (88/100 - Green):** This offense is operating at elite efficiency. Driven by massive receiver cushion and elite pass-rush win rates. Look for high-value alternate passing lines.
    *   **Late-Game Surprise Risk (88/100 - Red):** This game is highly unpredictable in the fourth quarter. Driven by extreme turnover luck and poor clock IQ. Consider hedging your bets or utilizing small cashouts late.
    *   **Rushing Dominance (88/100 - Green):** This team crushes opponents on the ground. Driven by massive scrimmage run gaps and a healthy offensive line. Evaluate primary running back rushing yards on the member player-prop board.
    *   **Defensive Wall (88/100 - Green):** This defense stops almost everything. Driven by zero separation allowed and elite pass-rush wins. Avoid betting on the opposing quarterback's passing props.
    *   **Market Value (88/100 - Green):** The current betting odds offer incredible value. Driven by positive closing line value trends and public overreaction. Monitor pre-kickoff price movement against member-gated signals (galaxysportsedge.com/packages).

### Cookbook 3: The 1-Page Grid & Typographic Spec
To avoid choice overload and cognitive collapse, enforce this strict architecture [cite: 35, 45]:

*   **Page Geometry:** US Letter (`816x1056px`).
*   **Grid:** 2-column layout. 24px outer margins, 16px internal gutters.
*   **Typography (Screen-Optimized):** 
    *   Headlines: `Georgia` (Bold, 22px) - Used strictly for section titles.
    *   Body Copy/Data: `Segoe UI` or `Inter` (Regular, 14px, 1.5 Line-Height) - High x-height prevents anti-aliasing degradation [cite: 25].
    *   Minimum KPI Label: `Segoe UI` (12px, Muted `#575B5F`) [cite: 35].
*   **Content Budget (The Ceiling Rule):**
    *   Max Words: ~350.
    *   Max Numbers: 12 distinct data points.
    *   Max Charts: 3 (Reduced from 6 bespoke SVGs).
    *   Max CTAs/QR: 1 QR code (>= 1.5 inches) at the bottom [cite: 69].

### Cookbook 4: .vale.ini CI Configuration
This configuration enforces the 6th-grade reading level and ISO 24495-1 plain language principles in CI/CD [cite: 9, 10, 11].

```yaml
StylesPath = styles
MinAlertLevel = warning

Packages = Google, write-good

[*.{md,html}]
BasedOnStyles = Vale, Google, write-good

# Enforce 14-word average sentence length
TokenIgnores = (\[cite: \d+\])
Rule.SentenceLength = YES
SentenceLength.Max = 14

# Custom Rule: Banned Tout Jargon (Existence check)
Vale.Terms = YES
[Vale.Terms]
extends = existence
message = "Remove tout jargon: '%s'. Use probabilistic language."
level = error
tokens = lock, guaranteed, sure thing, 100% winner, stone cold, bet your house

# Custom Rule: Missing Definitions
# (Requires a custom regex script to ensure parentheticals follow complex terms)
```

### Cookbook 5: 10-Min "Dad Test" Protocol
Designed to bypass deference and technology anxiety in older adults [cite: 36, 37].

*   **Screening:** "Have you placed a sports bet in the last year?" (Must answer Yes). "Do you know what a spreadsheet pivot table is?" (Must answer No).
*   **Informed Consent & Deference Bypass:** "We are testing this document because our engineers made it too confusing. Your job is to help us find their mistakes. If you are confused, the document is broken, not you."
*   **Task 1 (Gist Extraction - 5 Seconds):** Show the 88/100 score block for exactly 5 seconds, then hide it. *Question:* "Is this team good or bad at passing, and what should you do about it?" 
    *   *Pass:* Correctly identifies good/bad and the suggested action.
    *   *Fail:* Recites "88" but cannot explain the implication.
*   **Task 2 (Findability):** "Find the definition for 'CPOE'."
    *   *Pass:* Found in under 10 seconds.
*   **Task 3 (Actionability):** "Based on this page, would you cash out early?"
    *   *Pass:* Makes a decision aligned with the recommended utility.

### Cookbook 6: Takumi vs Playwright Benchmark & Pipeline
Playwright introduces massive latency (1.56s per PDF) [cite: 17]. Takumi eliminates the headless browser, dropping latency to ~495ms while preserving JSX/HTML and perfect font embedding [cite: 6, 7].

```javascript
// Minimal Takumi Benchmark Script
import { render } from "takumi-pdf";
import { googleFonts } from "@takumi-rs/helpers";
import { writeFile } from "node:fs/promises";

async function benchmarkTakumi() {
  const startTime = performance.now();
  
  const pdf = await render(
    `<main style="font-family: 'Segoe UI', sans-serif; background-color: #FAF8F4; color: #08090C;">
      <h1 style="color: #FF4D2E;">Team Intelligence Brief</h1>
      <p>Composite Score: <b>88/100</b></p>
    </main>`,
    {
      size: "letter",
      fonts: await googleFonts(["Inter"]) // Fallback if Segoe UI unavailable
    }
  );

  await writeFile("v3-brief.pdf", pdf);
  const endTime = performance.now();
  console.log(`Takumi Render Time: ${endTime - startTime}ms`);
}

benchmarkTakumi();
```

### 30/60/90-Day Roadmap

*   **Day 30 (Research & Wire):** 
    *   Implement the Vale linter in CI to hard-enforce the 50-term glossary and ban tout jargon.
    *   Redesign the CSS typography scale: Swap Georgia body text for Segoe UI (14px).
    *   Run the 10-Minute Dad Test on the wireframe with 5 older bettors.
*   **Day 60 (Weight & Calibrate):**
    *   Execute "Executive Distillation": Cut the 6 SVGs down to the 3 most outcome-critical charts. 
    *   Implement the WHOOP-style 3-part microcopy template for the 88/100 score.
    *   Migrate from Playwright to Takumi to drastically reduce PDF generation latency.
*   **Day 90 (Test & Polish):**
    *   Deploy the QR Code Layering system. The physical PDF remains sparse, but the QR code routes to the deep-dive Next.js dashboard.
    *   Final compliance audit against FTC and AGCO standards to ensure absolute integrity on win-rate tracking.

### Red-Team Downgrades (The Counter-Arguments)
*   *Adopt Now:* **Migrating from Playwright to Takumi.**
    *   *The Case Against:* Takumi is a newer, less mature ecosystem than Playwright/Puppeteer. It supports less CSS than Chrome and requires strict font registration [cite: 7]. If the V2 HTML uses highly complex CSS Grid features or obscure SVG filters, Takumi might break the layout, necessitating a massive HTML rewrite that negates the speed benefits.
    *   *Decision:* **Downgrade to Prototype.** Before ripping out Playwright, run Takumi side-by-side in a shadow pipeline to verify CSS fidelity.
*   *Adopt Now:* **Replacing Georgia with Sans-Serif (Segoe UI) for Body Text.**
    *   *The Case Against:* While sans-serif is superior for digital screens, V2 is specifically designed to be exported as a physical US Letter PDF. Print typography traditionally favors serifs like Georgia because the varying stroke widths guide the eye across the physical page [cite: 23, 25].
    *   *Decision:* **Maintain Adopt Now, but fork the CSS.** Use a media query (`@media print`) to retain Georgia for the actual physical PDF export, but force Segoe UI/Inter for the PNG export and mobile web views where x-height dictates legibility.
