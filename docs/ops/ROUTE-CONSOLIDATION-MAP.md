# Galaxy Sports Edge - Route Consolidation & Six-Door IA Map

Updated: 2026-12-06
Scope: `apps/web` top navigation (`Nav`, `MobileNav`, `RedlineWorld`), compact footer directory (`MatchupAndToolDirectory`), founder auth (`whoami`, `middleware.ts`, `/props`), and route consolidation posture.

---

## 1. Six Primary Public Doors (Single Header Row - Desktop, Mobile & Homepage HUD)

| Door | Route | Primary Role | Secondary Sub-Surfaces (via in-page tabs/links) |
| --- | --- | --- | --- |
| Price Gaps | `/ev` | Live PrizePicks & Underdog edge scanner vs sharp two-sided consensus | `/props`, `/tools/line-movement` |
| Picks | `/picks` | Ultra-selective Sniper 5 official card (3-8 plays/week) + transparent PASS reasons | `/board`, `/matchups`, `/preview/nfl/*` |
| DFS | `/fantasy/dfs` | DraftKings Sunday Classic & Showdown optimizer + injury-audited player pool | `/fantasy/showdown`, `/fantasy/nba` |
| Weather | `/weather` | Live NFL stadium wind, precipitation, temperature, and dome conditions | `/matchups` |
| Record | `/record` | Tamper-proof public settled ledger, CLV audits, and PASS archives | `/calibration`, `/accountability`, `/methodology` |
| Pricing | `/pricing` | Unified Whop Two-Door Storefront ($39/mo Pro, $79/mo Elite, $149 ROS, Slate Packs) | `/packages`, `/packages/success` |

---

## 2. Founder & Authenticated Member Surface Map

- **`/api/auth/whoami`** (dynamic, `Cache-Control: no-store, private`): resolves authenticated session, founder/owner status (`role === "ADMIN"` or `isAdminEmail`), and server-computed tier without pulling `auth()` into static CDN pages.
- **`NavAuthClient`** (`components/ui/nav-auth-client.tsx`): hydrates the right rail of `Nav` and `RedlineWorld` on mount; displays `FOUNDER · COCKPIT` -> `/cockpit` for verified owner accounts (`baxley.garrett@gmail.com`, `garrett@beexly.com`, `hq@galaxysportsedge.com`, `dbax66@icloud.com`, `jd.baxley.66@gmail.com`) and tier status for signed-in members.
- **`middleware.ts` Chunked Cookie Reassembly**: concatenates NextAuth v5 numbered cookie chunks (`*.session-token.0`, `.1`, ...) so large Google OAuth JWE sessions are recognized on `/cockpit`, `/dashboard`, `/admin`, and `/account` instead of bouncing to `/auth/signin`.
- **`/props` Entitlement Parity**: reads `getViewerEntitlements()` server-side (`force-dynamic`) and removes the `freeLimit={3}` cap and NBA payload redaction for authenticated founders and active Pro/Elite members.

---

## 3. Footer & Legacy Route Discipline

- `MatchupAndToolDirectory.tsx` renders 12 core surface links + the current Week 13 NFL matchup previews inside a collapsed `<details>` toggle, replacing the previous 95-link tool/fantasy/academy sprawl.
- Internal surfaces (`/cockpit/*`, `/admin/*`, `/fantasy/studio`, `/academy`) stay excluded from primary public nav and `robots` indexing.
