#!/usr/bin/env node
/**
 * Vercel "Ignored Build Step" gate — stops the deploy-churn cost bleed.
 *
 * Vercel runs this as the `ignoreCommand`. Exit-code contract (Vercel):
 *   exit 1 → PROCEED with the build
 *   exit 0 → SKIP (cancel) the build
 *
 * We BUILD when the commit touches deploy-relevant paths, or when the ref is an
 * active development trunk. Production `main` is path-gated: a docs-only main
 * commit skips. Force-building every main commit queued a deploy per overnight
 * log and those builds died at "Deploying outputs" after 46 minutes, which kept
 * the card off the live alias. Inactive agent branches stay skipped.
 *
 * The pure `shouldBuild()` is exported + unit-tested; the script wires env + git to it.
 */
import { spawnSync } from "node:child_process";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

/**
 * Refs we always build. Production `main` is always a trunk; the active development
 * trunk is supplied via env (`ACTIVE_TRUNK`, comma-separated) rather than hardcoded —
 * a baked-in branch literal goes stale the moment work moves and silently skips deploys
 * on the new branch. Only `main` is permanent.
 * @param {Record<string,string|undefined>} env
 * @returns {string[]}
 */
export function resolveTrunks(env = process.env) {
  const extra = (env.ACTIVE_TRUNK ?? "")
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
  return ["main", ...extra];
}

/** Refs we always build, resolved from the environment at load time. */
export const TRUNK_BRANCHES = resolveTrunks();

/** A push touching any of these should build. */
const BUILD_PATH_PREFIXES = [
  "apps/web/",
  "packages/",
  "workers/",
  "scripts/deploy/",
  "data/published/",
  "data/engine/",
];
const BUILD_PATH_EXACT = [
  "package.json",
  "package-lock.json",
  "vercel.json",
  "scripts/vercel-skip-build.mjs",
];

/**
 * Pure decision: should Vercel build this commit?
 * @param {{ branch?: string, changedFiles?: string[], trunkBranches?: string[] }} input
 * @returns {boolean}
 */
export function shouldBuild({ branch, changedFiles, trunkBranches = TRUNK_BRANCHES }) {
  const relevant = (changedFiles ?? []).some(
    (f) => BUILD_PATH_PREFIXES.some((p) => f.startsWith(p)) || BUILD_PATH_EXACT.includes(f),
  );
  if (relevant) return true;
  // main is path-gated. Other trunks still force-build.
  if (branch === "main") return false;
  if (branch && trunkBranches.includes(branch)) return true;
  return false;
}

/**
 * Is HEAD a merge commit? Parsed from `git rev-list --parents -n 1 HEAD`, whose first
 * token is the commit sha and the rest are its parents — 2+ parents means a merge.
 * Merges must force-build: `HEAD^ HEAD` only diffs the FIRST parent, so changes brought
 * in from the merged-in side are invisible and could wrongly skip a needed deploy.
 * @param {string|null} revListParentsLine
 * @returns {boolean}
 */
export function isMergeCommit(revListParentsLine) {
  const parts = (revListParentsLine ?? "").trim().split(/\s+/).filter(Boolean);
  return parts.length > 2; // sha + 2+ parents
}

/** Changed files vs the parent commit. Returns null when it can't be determined. */
export function resolveDiffBases(env = process.env) {
  const previousSha = (env.VERCEL_GIT_PREVIOUS_SHA ?? "").trim();
  if (previousSha.length === 0) return ["HEAD^"];
  return /^[0-9a-f]{7,40}$/i.test(previousSha) ? [previousSha] : [];
}

export function changedFilesFromGit(env = process.env, runner = spawnSync) {
  for (const base of resolveDiffBases(env)) {
    const result = runner("git", ["diff", "--name-only", base, "HEAD"], {
      encoding: "utf8",
      maxBuffer: 8_000_000,
    });
    if (result.status === 0) {
      return result.stdout
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean);
    }
  }
  return null;
}

/** True when Vercel is manually redeploying the exact same commit SHA (e.g. after env rotation). */
export function isSameShaRedeploy(env = process.env) {
  const prev = (env.VERCEL_GIT_PREVIOUS_SHA ?? "").trim().toLowerCase();
  const curr = (env.VERCEL_GIT_COMMIT_SHA ?? "").trim().toLowerCase();
  return (
    /^[0-9a-f]{7,40}$/.test(prev) &&
    /^[0-9a-f]{7,40}$/.test(curr) &&
    (prev === curr || prev.startsWith(curr) || curr.startsWith(prev))
  );
}

/** True when HEAD is a merge commit (force-build). Safe-fails to false. */
export function headIsMerge(runner = spawnSync) {
  const result = runner("git", ["rev-list", "--parents", "-n", "1", "HEAD"], {
    encoding: "utf8",
  });
  return result.status !== 0 || isMergeCommit(result.stdout);
}

// Run as a script (not when imported by the test).
const invokedPath = process.argv[1] ? pathToFileURL(resolve(process.argv[1])).href : "";
if (import.meta.url === invokedPath) {
  const branch = process.env.VERCEL_GIT_COMMIT_REF ?? "";
  const changedFiles = changedFilesFromGit(process.env);
  // Force-build on same-SHA manual redeploys, merge commits, and when the diff can't be determined (fail safe).
  const build = isSameShaRedeploy() || headIsMerge() || changedFiles === null ? true : shouldBuild({ branch, changedFiles });
  if (build) {
    console.log(`[vercel-skip-build] BUILD (ref=${branch || "?"})`);
    process.exit(1); // proceed
  } else {
    console.log(`[vercel-skip-build] SKIP (ref=${branch || "?"} — no deploy-relevant changes)`);
    process.exit(0); // skip
  }
}
