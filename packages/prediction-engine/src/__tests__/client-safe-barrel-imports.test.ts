import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve, dirname } from "node:path";

/**
 * Client-bundle safety guard for the zero-orphan bridge.
 *
 * The bridge holds one namespace per recovered module. Those namespaces are
 * imported statically, so anything the bridge imports lands in every client
 * graph that touches the `@sports/prediction-engine` barrel
 * (e.g. apps/web/lib/fantasy/props.ts -> components/fantasy/props-edge.tsx).
 *
 * Regression this test exists for: on 2026-11-25 the bridge started importing
 * ten modules that read fs/path/crypto at module scope. Vercel's production
 * build then failed on every push for eight hours with
 * `Module not found: Can't resolve 'fs'`, and live traffic stayed on a
 * pre-V56 deploy. apps/web/next.config.mjs only shims `node:*` specifiers on
 * client builds, so a bare `fs`/`path`/`crypto` import is fatal there.
 *
 * Rule: modules that import Node builtins at module scope belong in
 * src/bridge/zero-orphan-node-only-module-registry.ts, never in the bridge.
 */

// Bare specifiers only. `node:`-prefixed imports are shimmed on client builds by
// apps/web/next.config.mjs, so they are safe; a bare builtin is the fatal case.
const NODE_ONLY_IMPORT =
  /(?:from|require\()\s*["'](fs|fs\/promises|path|os|child_process|crypto|url|http|https|net|tls|zlib|stream|worker_threads|perf_hooks|readline|module|vm|dns|dgram|cluster|v8|inspector|async_hooks)["']/;

const STATIC_IMPORT = /^\s*import\s+(?:\*\s+as\s+\w+|\{[^}]*\}|\w+)\s+from\s+["']([^"']+)["']/gm;

function resolveModule(fromFile: string, spec: string): string | null {
  if (!spec.startsWith(".")) return null;
  const base = resolve(dirname(fromFile), spec);
  const candidates = base.endsWith(".js") ? [base, base.slice(0, -3) + ".ts"] : [base, base + ".ts"];
  for (const candidate of candidates) {
    try {
      readFileSync(candidate);
      return candidate;
    } catch {
      // try next candidate
    }
  }
  return null;
}

describe("zero-orphan bridge client-bundle safety", () => {
  it("imports no module that touches a Node builtin at module scope", () => {
    const bridgePath = resolve(__dirname, "../nfl/zero-orphan-expected-metrics-bridge.ts");
    const source = readFileSync(bridgePath, "utf-8");

    const offenders: string[] = [];
    for (const match of source.matchAll(STATIC_IMPORT)) {
      const spec = match[1]!;
      const target = resolveModule(bridgePath, spec);
      if (!target) continue;
      const body = readFileSync(target, "utf-8");
      const hit = body.match(NODE_ONLY_IMPORT);
      if (hit) offenders.push(`${spec} imports "${hit[1]}"`);
    }

    expect(offenders).toEqual([]);
  });

  it("keeps every Node-only module registered in the node-only registry", () => {
    const registryPath = resolve(__dirname, "../bridge/zero-orphan-node-only-module-registry.ts");
    const source = readFileSync(registryPath, "utf-8");
    // 10 known Node-only modules as of the split; the count guard catches a
    // silent import deletion that would drop a module from the audit surface.
    const imports = source.match(/^import \* as \w+ from "[^"]+";/gm) ?? [];
    expect(imports.length).toBeGreaterThanOrEqual(10);
  });
});