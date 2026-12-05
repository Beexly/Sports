# Higgsfield Skills - Unapproved Seedream & Older Model Defaults Flag (2026-12-05)

**Status:** Flag only (advisory). Per Motif/Garrett directive (2026-12-05), zero edits were made to `.agents/skills/higgsfield-*`, `skills-lock.json`, or any generation defaults.

---

## 1. Unapproved Model Hardcoded: Seedream (`seedream_v5_pro` / `seedream_v4_5` / Seedream 5.0 Lite)

Seedream is **not** on the 2026-12-05 Consolidated Creative Tools Approval List (Tier 1 or Tier 2), yet multiple upstream-synced Higgsfield skill files require or recommend it as a default mockup or scene-swap generator:

- `apps/web` / repo root skill `.agents/skills/higgsfield-brandkit/SKILL.md`:
  - `L36`: preflight check `higgsfield model get seedream_v5_pro --json`
  - `L144`: rule directing Seedream as the primary photoreal mockup generator
- `.agents/skills/higgsfield-brandkit/references/mockups.md`:
  - `L35`, `L37`, `L39`, `L47`, `L58`, `L60`, `L101`, `L113-L116`, `L123`, `L131`, `L143`, `L151`, `L163`: `Required Seedream route` invoking `higgsfield generate create seedream_v5_pro`
- `.agents/skills/higgsfield-brandkit/references/qa-and-iteration.md`:
  - `L95`, `L97`: QA comparison steps against Seedream base outputs
- `.agents/skills/higgsfield-youtube-thumbnail/SKILL.md`:
  - `L155`, `L163`: iterative thumbnail editing hardcoded to `seedream_v5_pro` with fallback to `seedream_v4_5`
- `.agents/skills/higgsfield-generate/SKILL.md`:
  - `L70`: routes face edit + complex scene swap to `Seedream 4.5`
- `.agents/skills/higgsfield-generate/references/model-catalog.md`:
  - `L27-L28`, `L111`: lists `Seedream 4.5` and `Seedream 5.0 Lite` as recommended scene-swap routes
- `.agents/skills/higgsfield-generate/references/media-inputs.md`:
  - `L36`: references `seedream_v4_5` in image input table
- `.agents/skills/higgsfield-websites/references/fnf-sdk.md`:
  - `L720`: exposes `seedreamV4_5` in SDK image model inventory

**Conflict with 2026-12-05 Approval List:** Until approved or explicitly cleared for a specific job, mockup/edit tasks should route through Tier 1 (**FLUX 3.1 Image**, **Nano Banana 2.1 / Pro**, **GPT Image 2.6**) rather than Seedream.

---

## 2. Older Default Model IDs vs Approved 2026-12-05 Stack

Several Higgsfield skill files also hardcode older model IDs where newer approved versions now hold Tier 1 or Tier 2 slots:

- **`gpt_image_2` (vs Tier 1 `GPT Image 2.6`):**
  - `.agents/skills/higgsfield-generate/SKILL.md` (`L3`, `L132`)
  - `.agents/skills/higgsfield-generate/references/model-catalog.md` (`L6`)
  - `.agents/skills/higgsfield-brandkit/SKILL.md` (`L37`)
  - `.agents/skills/higgsfield-brandkit/references/mockups.md` (`L122`)
  - `.agents/skills/higgsfield-brandkit/references/social-templates.md` (`L54`)
  - `.agents/skills/higgsfield-product-photoshoot/SKILL.md` (`L3`, `L12`, `L30`, `L123`, `L189-L190`, `L198`)
  - `.agents/skills/higgsfield-youtube-thumbnail/SKILL.md` (`L26`, `L112`)
  - `.agents/skills/higgsfield-websites/references/app-quickstart.md` (`L95`, `L114`)
  - `.agents/skills/higgsfield-websites/references/fnf-sdk.md` (`L720`)
- **`seedance_2_0` / `Seedance 1.5 Pro` (vs Tier 2 `Seedance 2.5` via Higgsfield/Dreamina):**
  - `.agents/skills/higgsfield-generate/SKILL.md` (`L3`, `L54`, `L80`, `L82`, `L87-L88`, `L117-L121`, `L134`, `L224`)
  - `.agents/skills/higgsfield-generate/references/model-catalog.md` (`L7`, `L156`, `L159-L160`, `L176`, `L204`)
  - `.agents/skills/higgsfield-websites/references/fnf-sdk.md` (`L541`, `L722`)
  - `.agents/skills/higgsfield-websites/references/app-quickstart.md` (`L96`)
  - `.agents/skills/higgsfield-websites/references/app-flow.md` (`L169`, `L396`)
- **`kling3_0` / `kling3_0_turbo` / `kling2_6` (vs Tier 2 `Kling 4.0`):**
  - `.agents/skills/higgsfield-generate/SKILL.md` (`L81`, `L118-L119`)
  - `.agents/skills/higgsfield-generate/references/model-catalog.md` (`L177-L178`, `L205-L206`)
  - `.agents/skills/higgsfield-websites/references/fnf-sdk.md` (`L722`)
  - `.agents/skills/higgsfield-websites/references/app-quickstart.md` (`L96`)
- **`nano_banana_2` / `flux_2` / `veo3` (vs Tier 1 `Nano Banana 2.1 / Pro`, `FLUX 3.1 Image`, `Veo 3.1 API`):**
  - `.agents/skills/higgsfield-generate/SKILL.md` (`L3`, `L72`, `L117`, `L133`)
  - `.agents/skills/higgsfield-generate/references/media-inputs.md` (`L36`)
  - `.agents/skills/higgsfield-marketplace-cards/SKILL.md` (`L13`)
  - `.agents/skills/higgsfield-video-explainer/SKILL.md` (`L22`, `L29`, `L43`, `L103`, `L139`)
  - `.agents/skills/higgsfield-websites/references/fnf-sdk.md` (`L592`, `L746`)
  - `.agents/skills/higgsfield-websites/references/game-stylization.md` (`L151-L156`)

## 3. Recommended Owner Action

1. Keep `.agents/skills/higgsfield-*` unmodified in repo until Motif/Garrett decide whether to patch locally or pull updated upstream definitions (note `skills-lock.json` tracks computed hashes for these upstream-synced files).
2. In GSE agent workflows, override Seedream routes with Tier 1 **FLUX 3.1** (caution: hosted-API output-ownership terms remain UNVERIFIED for sponsor-facing deliverables), **Nano Banana 2.1 / Pro**, or **GPT Image 2.6**, and check live `higgsfield model list` before running video/image jobs inside Higgsfield.
