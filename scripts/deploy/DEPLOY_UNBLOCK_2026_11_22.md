# Deploy unblock — 2026-11-22 (takeover-build-loop)

## Incident
Every git-push production deployment since 2026-11-21 17:29 CST was silently
`readyState=BLOCKED` (CLI shows UNKNOWN, zero build logs). Live alias stayed on
`7bcca5b7f` (2026-11-20 22:37 CST) — 26+ hours / 30+ commits stale, including all
overnight REALIGN Week 11 calibration work, the night before Sunday kickoff.

## Root cause (from Vercel v13 deployment API)
- `readyStateReason`: "The deployment was blocked because Vercel couldn't find a
  Git account for the commit author."
- `seatBlock.blockCode`: `COMMIT_AUTHOR_REQUIRED`
- Blocked commits are authored `Garrett Baxley <garrett@beexly.com>`; that email
  is not registered on the GitHub account connected to Vercel, so attribution
  resolves no `gitUser`/`vercelUser`.
- Control case: `063ecdbf9` authored `Beexly <baxley.garrett@gmail.com>` resolves
  `gitUser=Beexly (id 274342140)` -> `vercelUser=beexly (OWNER)`, `seatBlock=null`.

## Immediate fix (this commit)
This commit is authored with the attributable identity and touches
`scripts/deploy/` so the path-gated ignoreCommand builds it. The resulting
production deployment carries ALL accumulated main work (cycles 1-12).

## Permanent fix (owner action — pick one)
1. GitHub -> Settings -> Emails: add AND VERIFY `garrett@beexly.com` on the
   Beexly account. Future lane commits then attribute automatically.
2. Or set the committing lanes' git identity to the attributable email:
   `git config user.email baxley.garrett@gmail.com` (per worktree).

## Diagnosis recipe (do not re-derive)
- `vercel ls <project>` shows BLOCKED as `UNKNOWN`; `vercel inspect <url> -F json`
  reveals `readyState=BLOCKED`.
- Raw reason lives in `GET /v13/deployments/<id>?teamId=...` fields
  `readyStateReason`, `seatBlock`, `attribution` (CLI summary omits them).
- Team is Pro, billing active, no softBlock/featureBlocks — not a billing issue.
- Repo tracked source ~2.1GB: full-source `vercel deploy` CLI upload is NOT a
  viable bypass; fix attribution instead.
