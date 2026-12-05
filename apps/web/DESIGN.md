---
name: Galaxy Sports Edge (FIELD)
colors:
  background: '#08090C'
  surface: '#12141A'
  surface-container-lowest: '#08090C'
  surface-container: '#12141A'
  surface-container-high: '#191C23'
  on-background: '#EDE8E0'
  on-surface: '#EDE8E0'
  on-surface-variant: '#C4BFB6'
  on-surface-muted: '#A8A39B'
  outline: '#31353F'
  outline-variant: '#23262E'
  primary: '#FF4D2E'
  on-primary: '#1A0703'
  primary-hover: '#FF7A5C'
  primary-deep: '#C22E1A'
  primary-text: '#FF9A7A'
  secondary: '#2DD4BF'
  on-secondary: '#041A18'
  secondary-soft: '#5EEAD4'
  secondary-deep: '#0F766E'
  verify: '#5FD9A3'
  alert: '#FF6470'
  caution: '#FFB454'
  paper: '#F7F8FB'
  on-paper: '#0E1320'
typography:
  display-2xl:
    fontFamily: Big Shoulders Display
    fontSize: 96px
    fontWeight: '700'
    lineHeight: 92px
    letterSpacing: -0.02em
  display-lg:
    fontFamily: Big Shoulders Display
    fontSize: 48px
    fontWeight: '700'
    lineHeight: 50px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Big Shoulders Display
    fontSize: 32px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.02em
  body-lg:
    fontFamily: IBM Plex Sans
    fontSize: 17px
    fontWeight: '400'
    lineHeight: 26px
    letterSpacing: 0px
  body-base:
    fontFamily: IBM Plex Sans
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 24px
    letterSpacing: 0px
  body-sm:
    fontFamily: IBM Plex Sans
    fontSize: 13px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: 0px
  stat-lg:
    fontFamily: IBM Plex Sans
    fontSize: 32px
    fontWeight: '700'
    lineHeight: 36px
    letterSpacing: -0.01em
rounded:
  xs: 0.1875rem
  sm: 0.375rem
  DEFAULT: 0.375rem
  md: 0.625rem
  lg: 0.875rem
  xl: 1rem
  full: 9999px
spacing:
  unit: 4px
  xs: 4px
  sm: 8px
  md: 16px
  lg: 24px
  xl: 32px
  2xl: 48px
components:
  primary-cta:
    backgroundColor: '#FF4D2E'
    textColor: '#1A0703'
    rounded: 0.375rem
    height: 48px
  secondary-cta:
    backgroundColor: '#12141A'
    textColor: '#EDE8E0'
    rounded: 0.375rem
    height: 48px
  signal-tab-active:
    backgroundColor: '#2DD4BF'
    textColor: '#041A18'
    rounded: 0.75rem
    height: 44px
  surface-panel:
    backgroundColor: '#12141A'
    textColor: '#EDE8E0'
    rounded: 0.875rem
---

# Design System: Galaxy Sports Edge (FIELD)

## 1. Visual Theme & Atmosphere

Galaxy Sports Edge runs on the **FIELD** dark instrument palette: a near-black obsidian canvas (`#08090C`) paired with deep eclipse panels (`#12141A`), sharp `1px` mineral borders (`#23262E` / `#31353F`), warm bone ink (`#EDE8E0`), molten ember primary actions (`#FF4D2E`), and Signal Teal active tool states (`#2DD4BF`). Surfaces stay flat and high-contrast with zero neon box-shadow halos, zero purple, and no ambient gradients competing with the data.

The atmosphere is a serious football analytics desk and stadium command center: generous spacing around numbers, architectural condensed headlines in `Big Shoulders Display`, crisp tabular figures (`font-variant-numeric: tabular-nums`) in `IBM Plex Sans`, and calm restraint so every pick, price gap, and graded receipt is legible in one glance.

## 2. Color Palette & Roles

### Primary Foundation
- **Obsidian Canvas (`#08090C`)**: Root page background (`--void`, `--obsidian`, `--carbon`).
- **Eclipse Panel (`#12141A`)**: Card, modal, table header, and toolbar container fill (`--eclipse`).
- **Titanium Lift (`#191C23`)**: Hover state and subtle nested well fill (`--titanium`, `--slate`).
- **Mineral Hairline (`#23262E` / `#31353F`)**: `1px` structural borders and section rules (`--mineral`, `--mineral-hi`).

### Accent & Interactive
- **Ember Signal (`#FF4D2E`)**: Single primary CTA fill (`--plasma`). Hover shifts to `#FF7A5C`; pressed/deep uses `#C22E1A`.
- **Ember Dark Ink (`#1A0703`)**: Text color on `#FF4D2E` primary buttons (`--plasma-ink`), maintaining WCAG AA contrast (`>= 4.5:1`). White text is never placed directly on `#FF4D2E`.
- **Signal Teal (`#2DD4BF`)**: Active tool tabs, active filter pills, and secondary telemetry highlights (`signal.DEFAULT`) paired with `#041A18` dark ink (`signal-ink`).

### Typography & Text Hierarchy
- **Bone (`#EDE8E0`)**: Headings and primary body/table text (`15.9:1` on canvas).
- **Fog (`#C4BFB6`)**: Secondary descriptions, sub-navigation links, and supporting labels (`10.6:1` on canvas).
- **Mist (`#A8A39B`)**: Muted metadata and captions (`7.9:1` on canvas).

### Functional States
- **Verify (`#5FD9A3`)**: Settled win / positive confirm indicator (never used as brand decoration).
- **Alert (`#FF6470`)**: Critical error or settlement loss marker.
- **Caution (`#FFB454`)**: Promo code highlights, warnings, and incomplete/gated data states.

### Motion Tokens
- Interactive transitions animate explicit compositor-safe properties (`transform`, `opacity`, `background-color`, `border-color`, `color`) -- never `transition: all`.
- Standard UI easing & duration: `180ms cubic-bezier(0.22, 1, 0.36, 1)` (fast hover/focus `150ms`, panel reveals `220ms`).
- All non-essential transitions and ambient keyframe pulses collapse cleanly under `@media (prefers-reduced-motion: reduce)`.

## 3. Typography Rules

### Hierarchy & Weights
- **Display (`Big Shoulders Display`)**: Weights `600`-`800`, `-0.02em` tracking, uppercase/tight display line-height (`0.92`-`1.05`) for `h1`/`h2` and the brand wordmark.
- **Body & Data (`IBM Plex Sans`)**: Weights `400`-`700` across `17px` lead, `15px` body, and `13px` UI control floor (`font-feature-settings: "tnum" 1`). Never load a 3rd monospace font family; CSS `--f-mono` and `--f-numerals` resolve to `IBM Plex Sans` with `tabular-nums`.

### Spacing & Readability Floors
- Keep readable UI controls, filter labels, and above-the-fold text at `>= 13px` (`0.8125rem`).
- Apply `text-wrap: balance` to display headings and `text-wrap: pretty` to body paragraphs.

## 4. Component Stylings

### Buttons & Controls
- **Primary CTA**: `#FF4D2E` fill, `#1A0703` dark ink text, `48px` minimum height, `6px` border radius, `13px`-`14px` semibold/bold label, subtle `#FF7A5C` hover transition (`180ms cubic-bezier(0.22, 1, 0.36, 1)`).
- **Secondary / Ghost CTA**: `#12141A` or transparent fill, `1px` `#31353F` / `#4A4F5C` border, `#EDE8E0` bone text, `48px` height, `6px` radius.
- **Filter Tabs & Toolbar Pills**: `44px` minimum tap target height, `13px` semibold label, `#2DD4BF` active state with `#041A18` ink.

### Navigation
- Single sticky `<header>` (`64px` primary row + compact `44px` weekly doors bar on subpages) with visible `:focus-visible` `2px` ember outline and matching `scroll-padding-top` so focused elements stay unobscured.
- Desktop keyboard shortcut launcher (`⌘K`, bottom-right) is hidden on narrow mobile (`< 768px`) so phones remain completely unobstructed and rely on the native top menu drawer.

### Cards & Tables
- Flat `#12141A` panels with `1px` `#23262E` hairline border and `10px`-`14px` radius. Avoid nested bordered cages inside cards; group secondary notes with whitespace or subtle top/left rules.
- Wide comparison tables (`min-w-[760px]`) sit inside `overflow-x-auto` containers so narrow screens scroll cleanly without crushing columns.

## 5. Layout Principles

### Grid & Responsive Behavior
- Centered `1152px`-`1240px` (`max-w-6xl` / `.container`) content grid with `16px` mobile / `24px`-`32px` desktop horizontal gutters and `0` horizontal page overflow at `390x844` and `1440x900`.
- Action button rows stack cleanly full-width below `640px` (`w-full sm:w-auto`) and every touch control meets `>= 44px` minimum height.

## 6. Design System Notes for Stitch Generation

### Language to Use
- High-contrast dark sportsboard, flat obsidian `#08090C` ground, crisp hairline borders `#23262E`, bone typography `#EDE8E0`, condensed athletic uppercase headings (`Big Shoulders Display`), tabular sans numbers (`IBM Plex Sans`), molten ember `#FF4D2E` action buttons with dark ink `#1A0703`, and Signal Teal `#2DD4BF` active analytics tabs.

### Verification Rules
- Preserve 100% of existing FIELD color contrast, public pick paywall locks, and non-percentage `XX/100` scoring display.
