# Vendored skills (installed 2026-12-01, unmodified copies)

| Pack | Upstream | Commit | License | Skills |
|---|---|---|---|---|
| sports-analytic-skills | github.com/WalrusQuant/sports-analytic-skills | 7cb8627595d4 | MIT | 20 (anti-slop-analytics, baseline-models, calibration-check, data-sources, eda-sports, environment-setup, experiment-log, feature-rules, leakage-audit, model-card, model-interpretation, predictive-modeling, ...) |
| demolab | github.com/google-gemini/demolab | 6a5e364114af | Apache-2.0 | deep-research, gemini-frontend-design |

Reviewed before install: no pipe-to-shell, eval, credential, exfil-host, or instruction-override patterns found (grep sweep).
Policy: `data-sources` skill content describes odds feeds; per Zero-Bookmaker-Anchoring those are /ev and grading only, never features.
Hermes and Claude pick these up from `.agents/skills`; nothing was installed into the global Hermes skills directory.
