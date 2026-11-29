import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

/**
 * Contract for the founder-run duplicate-game merge CLI.
 *
 * Two regressions this pins, both measured on this machine 2026-11-29:
 *
 * 1. `npm run ops:merge-games` was written with a POSIX-only env prefix
 *    (`TSX_TSCONFIG_PATH=apps/web/tsconfig.json tsx ...`). On Windows npm runs
 *    scripts through cmd.exe, which answered
 *    `'TSX_TSCONFIG_PATH' is not recognized as an internal or external command`
 *    - the owner's only path to the merge plan simply did not run here. The
 *    variable was also unnecessary: the script and everything it imports
 *    resolve through workspace packages, not tsconfig `paths`.
 *
 * 2. With no DATABASE_URL, `@sports/db` serves a stub client and every read
 *    returns []. The script then printed `groups=0` and wrote a dry-run plan
 *    file - indistinguishable from "there are no duplicates" for a tool that
 *    never reached the database. Production still held the
 *    St. Louis CITY SC @ Los Angeles FC twin at that moment.
 */

const repoRoot = resolve(__dirname, "../../..");
const scriptSource = readFileSync(resolve(repoRoot, "scripts/ops/merge-duplicate-games.ts"), "utf8");
const packageJson = JSON.parse(readFileSync(resolve(repoRoot, "package.json"), "utf8")) as {
  scripts: Record<string, string>;
};

describe("ops:merge-games CLI contract", () => {
  it("is runnable on Windows - no POSIX VAR=value prefix in the npm script", () => {
    const script = packageJson.scripts["ops:merge-games"];
    expect(script).toBeDefined();
    expect(script).not.toMatch(/^[A-Z][A-Z0-9_]*=/);
    expect(script).toContain("scripts/ops/merge-duplicate-games.ts");
  });

  it("refuses a stubbed client instead of reporting zero duplicates", () => {
    expect(scriptSource).toContain("isStubDbUrl(process.env[\"DATABASE_URL\"])");
    // The refusal cannot be a comment above a load that still runs.
    const guardAt = scriptSource.indexOf("isStubDbUrl(process.env[\"DATABASE_URL\"])");
    const loadAt = scriptSource.indexOf("await loadGames(");
    expect(guardAt).toBeGreaterThan(-1);
    expect(loadAt).toBeGreaterThan(guardAt);
    expect(scriptSource).toContain("Refusing to print a merge plan");
  });

  it("stays a dry run unless --execute is passed", () => {
    expect(scriptSource).toContain("DRY RUN BY DEFAULT");
    expect(packageJson.scripts["ops:merge-games"]).not.toContain("--execute");
  });
});