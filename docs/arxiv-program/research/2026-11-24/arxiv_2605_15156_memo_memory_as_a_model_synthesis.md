# arXiv:2605.15156 Synthesis -- MeMo: Memory as a Model (V49 Fleet & Corpus Wiring)

- **Paper URL:** `https://arxiv.org/abs/2605.15156`
- **Authors & Provenance Correction:** Ryan Wei Heng Quek, Alfred Wei Lun Leong, Bryan Kian Hsiang Low (National University of Singapore, lead group), Sanghyuk Lee (University of Tokyo / Liquid AI / MIT CSAIL), Arun Verma, Alok Prakash, Daniela Rus, Armando Solar-Lezama, Nancy F. Chen (A*STAR).
- **Terms Notice:** Retrieved via governed read-only alphaXiv MCP (`https://info.arxiv.org/help/api/index.html`). Always verify individual paper license before redistribution.

## 1. Mathematical & Architectural Formulation (`BK-344`)

1. **5-Step Document-ID-Free Reflection Dataset (`Q_final = Q_ver U Q_ent U Q_cross`):**
   - Extracted `42` self-contained rewritten reflection QA pairs (`0` document-ID shortcuts), `42` reversal-curse entity-surfacing pairs, and `6` multi-dossier converging-clue syntheses across today's PM sweeps.
2. **Continual Integration via TIES Task-Vector Merging (`rho = 0.30`):**
   - Trims incremental sweep task vectors `tau_i = phi_i - phi_0` to top-30% magnitude coordinates, elects consensus signs, and averages agreeing parameters (`~33%` compute reduction vs full corpus retraining).
3. **3-Stage Frozen-Executive Multi-Turn Interview (`O(1)` Corpus-Size Lookup):**
   - Multi-hop synthesis accuracy under `50` injected distractors: **`75.0%`** (`MeMo` reflection interview) vs **`50.0%`** (flat chunk retrieval).
