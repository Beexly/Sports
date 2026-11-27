# `0001-hardening.patch` — target `beexly/gse-public-nfl-feed`

**Target repo:** `beexly/gse-public-nfl-feed` (private)
**Target branch:** `main`
**Base:** `main` as of 2026-11-27. Generated from a working tree at that date; re-verify before applying
**Touches:** 5 files (R2 sync path, Neon write ordering, connect timeout / sslmode, season-week validation,
CI pinning)
**Not applied to `beexly/sports`** — different repository, different runtime.

## Apply

```sh
git clone git@github.com:beexly/gse-public-nfl-feed.git && cd gse-public-nfl-feed
git checkout -b hardening/0001 main
git am < /path/to/0001-hardening.patch
```

## Evidence

- Applies clean against the base above; `git am` reports no conflicts.
- After applying, `pytest` goes from 0 to **16 passed / 50 collected** — the suite was previously
  erroring at import because of a venv path assumption the patch fixes.
- The other 34 tests need live Neon and R2 credentials and are skipped without them.

## Why it is here and not merged there

The dossier that found these bugs is `intel/2026-11-27/docs/FINDINGS.md` (S1–S7). The patch is shipped as
the fix for those findings. Merging it is a separate decision in the target repo, with its own deploy.
