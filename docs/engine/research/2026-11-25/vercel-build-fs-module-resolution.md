# Vercel production builds: eight hours of `Can't resolve 'fs'`

Date: 2026-11-25 (afternoon cycle, takeover-build-loop)
Scope: `packages/prediction-engine`, `apps/web` build config untouched
Live impact at start: `deployment.sha = 4a945274cf` (V54) on every public page.
Eight consecutive production deployments (`● Error`) between roughly 03:00Z and
18:00Z, then the build loop stalled at the same SHA.

## What the logs said

`vercel inspect <dpl> --logs` on the most recent failed production deployment:

```
Failed to compile.
../../packages/prediction-engine/src/expected-metrics/defensive-target-share.ts
Module not found: Can't resolve 'fs'
Import trace:
  ../../packages/prediction-engine/src/nfl/zero-orphan-expected-metrics-bridge.ts
  ../../packages/prediction-engine/src/index.ts
  ./lib/fantasy/props.ts
  ./components/fantasy/props-edge.tsx
```

`props-edge.tsx` is a `"use client"` component. It reaches the
`@sports/prediction-engine` barrel through `lib/fantasy/props.ts`, so whatever
the barrel pulls in is in a browser bundle.

## Why it worked yesterday and not today

At V54 (`4a945274c`) the zero-orphan bridge listed
`"expected-metrics/defensive-target-share.ts"` as a **string** in its manifest.
V56 ("wire MaxEnt IRL + TS 9-family bridge") turned that manifest into real
namespace bindings: 145 `import * as ns_x from "./x.js"` lines plus a
`MODULE_NAMESPACE_REGISTRY` map. Ten of those 145 modules read `fs`, `path`, or
`crypto` at module scope, so the whole Node-only set entered every client graph
that touches the barrel.

`apps/web/next.config.mjs` shims Node builtins on client/edge builds, but only
for specifiers that start with `node:`:

```js
if (data.request === "node:path") data.request = pathShim;
else if (data.request.startsWith("node:")) data.request = fsShim;
```

Bare `fs` / `path` / `crypto` fall straight through to webpack, which has no
client polyfill for them, so the build dies.

## Fix

1. **Split the registry by runtime.**
   - `packages/prediction-engine/src/nfl/zero-orphan-expected-metrics-bridge.ts`
     keeps the pure modules (client-safe).
   - `packages/prediction-engine/src/bridge/zero-orphan-node-only-module-registry.ts`
     holds the ten Node-only modules:
     `expected-metrics/defensive-target-share`,
     `nfl/gse_belichick_omni_causal_world_model`,
     `nfl/master-situational-reasoning-aggregator`,
     `nfl/preflight-roster-gate`, `nfl/public-boards`, `nfl/route-shell`,
     `nfl/site-rebuild`, `nfl/situational-reality`, `nfl/snap-state`,
     `nfl/week7-live`.
   `REGISTERED_NFL_AND_EXPECTED_METRIC_MODULES` still lists all 145 ids, so the
   zero-orphan audit surface is unchanged; the test merges both maps.
2. **Route remaining bare `crypto` imports through the existing shim.**
   `engine/universal-adapter.ts` and `public-baseline/conformal-diagnostic.ts`
   now import `node:crypto` instead of `crypto`. Behaviour on the server is
   identical; on the client they hit `lib/shims/empty-fs.js` like every other
   `node:*` import already does.
3. **New guard test** `src/__tests__/client-safe-barrel-imports.test.ts`
   walks every static import of the bridge, reads the target, and fails if it
   finds a bare Node builtin. This is the regression that cost eight hours;
   the test fails in one second instead of one deploy.

## Verification

- `packages/prediction-engine` `zero-orphan-engine-audit.test.ts` 4/4,
  `client-safe-barrel-imports.test.ts` 2/2.
- Clean `apps/web` production build from an empty `.next`: **exit 0**,
  290/290 static pages, zero `Module not found`.
- `scripts/trust-gate.mjs` OK (4,905 files), mobile lint-rules 0 violations,
  dossier-guard PASS.
- Deploy verification is on the deployment that carries this commit; the
  numbers are recorded in the cycle report, not here.

## Lesson

A manifest that lists module paths is data. A manifest that imports them is a
dependency edge. Turning one into the other silently moved `fs` into the
browser bundle, and the only signal was a deploy that failed four minutes in.