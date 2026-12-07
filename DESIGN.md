---
authority: apps/web/DESIGN.md
design_system: Galaxy Sports Edge (FIELD)
status: deferral-pointer
brand:
  name: "Galaxy Sports Edge"
  short: "GSE"
  tagline: "Find the signal before the market moves."
  monogram: "GSE"
  domain: "galaxysportsedge.com"

# Single Design Authority Pointer
# Authoritative design system, tokens, typography, component specs, and Stitch rules
# live exclusively in apps/web/DESIGN.md (synced with apps/web/tailwind.config.ts
# and apps/web/styles/design-tokens.css). Do not fork tokens here.

active_field_summary:
  background: "#08090C"          # Obsidian Canvas
  surface: "#12141A"             # Eclipse Panel
  surface_elevated: "#191C23"    # Titanium Lift
  outline_variant: "#23262E"     # Mineral Hairline
  outline: "#31353F"             # Mineral Hi
  on_background: "#EDE8E0"       # Bone
  on_surface_variant: "#C4BFB6"  # Fog
  on_surface_muted: "#A8A39B"    # Mist
  primary: "#FF4D2E"             # Ember Signal (CTA fill)
  on_primary: "#1A0703"          # Ember Dark Ink (text on #FF4D2E)
  secondary: "#2DD4BF"           # Signal Teal (active tool/filter state)
  on_secondary: "#041A18"        # Signal Teal Dark Ink
  verify: "#5FD9A3"              # Settled win / confirm only
  alert: "#FF6470"               # Critical error / loss only
  caution: "#FFB454"             # Warnings / promo / gated states
  display_font: "Big Shoulders Display"
  body_and_numerals_font: "IBM Plex Sans (tabular-nums)"
  surface_rule: "Flat dark surfaces, 1px mineral borders, zero neon box-shadow halos, zero purple"
  min_ui_font_px: 13
  min_touch_target_px: 44

retired_pre_field_palette:
  do_not_author:
    - "#FF2DD6 (retired pre-FIELD cosmic magenta)"
    - "#00E5FF (retired orbital cyan)"
    - "#7A5CFF (retired soft ultraviolet)"
    - "Neon box-shadow halos (glows.plasma / glows.ion_blue / glows.uv)"
    - "3rd monospace font families or Exo 2 / Syne / Geist overrides"
---

# Galaxy Sports Edge - Design System Pointer

**Single Design Authority:** [`apps/web/DESIGN.md`](apps/web/DESIGN.md)

`apps/web/DESIGN.md` is the canonical, single authority for the **Galaxy Sports Edge (FIELD)** design system, token palette, typography scale, accessibility floors, component stylings, responsive layout rules, and Google Stitch generation contract.

This root `DESIGN.md` previously mirrored an older pre-FIELD cosmic palette (`#FF2DD6` magenta, `#00E5FF` orbital cyan, `#7A5CFF` ultraviolet, and neon box-shadow glows). That palette is **retired** and must never be authored in new UI, graphics, or Stitch prompts.

## Summary of Active FIELD Authority (`apps/web/DESIGN.md`)

- **Surfaces:** Flat Obsidian Canvas (`#08090C`), Eclipse Panel (`#12141A`), Titanium Lift (`#191C23`), and sharp `1px` Mineral borders (`#23262E` / `#31353F`). No neon box-shadow halos, no purple, and no ambient gradients competing with data.
- **Ink & Accents:** Warm Bone (`#EDE8E0`), Fog (`#C4BFB6`), and Mist (`#A8A39B`); Molten Ember primary CTA (`#FF4D2E`) paired strictly with dark ink (`#1A0703`, never white text on `#FF4D2E`); Signal Teal (`#2DD4BF`) for active tool tabs and filter pills paired with `#041A18` dark ink.
- **Typography & Controls:** Condensed athletic headings in `Big Shoulders Display` (`600`-`800`, `-0.02em` tracking); body copy, labels, and tabular numerals (`tabular-nums`) in `IBM Plex Sans`; `>= 13px` readable UI control floor; `>= 44px` minimum interactive touch targets (`48px` primary CTAs); explicit compositor-safe motion (`180ms cubic-bezier(0.22, 1, 0.36, 1)`) respecting `prefers-reduced-motion`.

Read [`apps/web/DESIGN.md`](apps/web/DESIGN.md) directly before modifying UI, generating layouts in Stitch, or producing visual assets.
