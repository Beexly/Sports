/**
 * Constants parity: one model version, one writer.
 *
 * F7 (2026-11-30): `packages/types` exported CANONICAL_MODEL_VERSION = "v5.3.0"
 * while `packages/prediction-engine` exported MODEL_VERSION = "v5.3.1". The
 * ingestion pipeline stamps every gate_decision with the former and the
 * prediction engine stamps with the latter, so production received simultaneous
 * writes from a retired version and the live one (2,114 NO_CONVICTION_EDGE rows
 * at 02:02Z on 2026-11-30).
 *
 * This test reads both sources and fails on drift rather than importing across
 * package boundaries, so it cannot pass by resolving a stale build artifact.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const REPO_ROOT = resolve(__dirname, "../../../..");

function readVersion(relPath: string, exportName: string): string {
  const src = readFileSync(resolve(REPO_ROOT, relPath), "utf8");
  const re = new RegExp(
    `export\\s+const\\s+${exportName}\\s*(?::\\s*string\\s*)?=\\s*["'\`]([^"'\`]+)["'\`]`,
  );
  const m = src.match(re);
  if (!m || m[1] === undefined) {
    throw new Error(`${exportName} not found as a string literal in ${relPath}`);
  }
  return m[1];
}

describe("model version constants", () => {
  it("CANONICAL_MODEL_VERSION matches prediction-engine MODEL_VERSION", () => {
    const canonical = readVersion("packages/types/src/index.ts", "CANONICAL_MODEL_VERSION");
    const engine = readVersion("packages/prediction-engine/src/constants.ts", "MODEL_VERSION");
    expect(canonical).toBe(engine);
  });

  it("the version is a v5.3.x release", () => {
    const canonical = readVersion("packages/types/src/index.ts", "CANONICAL_MODEL_VERSION");
    expect(canonical).toMatch(/^v5\.3\.\d+$/);
  });
});
