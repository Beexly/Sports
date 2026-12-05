---
name: pickpilot-design
description: Brand & UI visual guidelines for Galaxy Sports Edge deferring to apps/web/DESIGN.md (FIELD dark palette, ember/Signal Teal accents, flat surfaces, no hype).
---

# Galaxy Sports Edge Design Skill

**Single Design Authority:** [`apps/web/DESIGN.md`](../../../apps/web/DESIGN.md)

Galaxy Sports Edge (`apps/web/`, Next.js 14 + Tailwind CSS) runs on the **FIELD** dark instrument palette defined canonically in `apps/web/DESIGN.md` and `apps/web/tailwind.config.ts`.

## Palette, Typography & Surface Rules
- Defer to `apps/web/DESIGN.md` for all canonical tokens, contrast pairs, spacing, component rules, and Stitch prompts.
- **Surfaces:** Flat Obsidian Canvas (`#08090C`), Eclipse Panel (`#12141A`), Titanium Lift (`#191C23`), and `1px` Mineral borders (`#23262E` / `#31353F`). Zero neon box-shadow halos, zero purple, and zero ambient gradients competing with data.
- **Ink & Accents:** Warm Bone (`#EDE8E0`), Fog (`#C4BFB6`), Mist (`#A8A39B`); Molten Ember (`#FF4D2E`) primary CTA with dark ink (`#1A0703`, never white text directly on `#FF4D2E`); Signal Teal (`#2DD4BF`) for active tool tabs and filter pills paired with `#041A18` dark ink. Reserve Verify (`#5FD9A3`), Alert (`#FF6470`), and Caution (`#FFB454`) strictly for semantic states.
- **Retired Pre-FIELD Tokens (never author):** Do not use `#FF2DD6` cosmic magenta, `#00E5FF` orbital cyan, `#7A5CFF` ultraviolet, or gold/amber/casino palettes.
- **Typography & Controls:** `Big Shoulders Display` for condensed display headings (`-0.02em` tracking); `IBM Plex Sans` with `tabular-nums` for body, controls, probabilities, records, and pricing (never load a 3rd monospace family). Maintain `>= 13px` UI control type and `>= 44px` (`48px` primary CTA) interactive targets.
- Use Lucide icons (`1.5px` stroke, `currentColor`) and clean compositor-safe transitions (`180ms cubic-bezier(0.22, 1, 0.36, 1)`, never `transition: all`).

## Public Copy & Brand Safety Rules
- Never emit emojis in product UI (use clean Unicode glyphs `·`, `->` only where appropriate).
- Never emit em-dashes (`\u2014`) or en-dashes (`\u2013`) in public-facing `.tsx` UI copy (guarded by `em-dash-public-copy.test.ts` and `scripts/guardrails/em-dash-scan.mjs`).
- Never use tout/hype phrasing ("lock of the day", "guaranteed", "hammer", "smash") or raw percentage confidence (`XX/100` integer only).

## Verification & Done
```bash
npm run lint:brand
npx vitest run --minWorkers=1 --maxWorkers=2 --root apps/web __tests__/brand-safety-v2.test.ts __tests__/em-dash-public-copy.test.ts
```
Done when `npm run lint:brand`, public brand-safety Vitest checks, and `chrome-devtools-mcp` / `a11y-debugging` verification exit `0`.
