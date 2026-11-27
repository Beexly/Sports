# Patches — naming convention

Patches in this tree target **other repositories**. They ship alongside the dossier that found the bug;
they are not applied to `beexly/sports`.

## Layout

```
patches/
  README.md                     this file
  <target-repo>/                one directory per target, named owner/repo
    README.md                   target, branch, base commit, how to apply, test evidence
    000N-<slug>.patch           the patch itself
```

Numbering restarts inside each target directory. The slug describes the fix, not the finding, so a patch
can be found by what it does rather than by which dossier mentioned it.

## Rules

- The base commit hash goes in the target README. A patch without a base is a diff, not a patch.
- `git am` is the only supported application path; the README states the tests that pass after it.
- If a patch stops applying, fix forward against the new base rather than deleting it — the history of a
  break is evidence about the target.
- Nothing here is auto-applied. Merging `beexly/sports` never changes another repo.

## Index

| target | patch | status |
|---|---|---|
| `gse-public-nfl-feed` | `0001-hardening.patch` | applies clean, 16/50 tests green after |
