/**
 * Node-only half of the zero-orphan module registry.
 *
 * The zero-orphan bridge promises "every recovered module has a live ES
 * binding" and proves it by holding a namespace object per module. That is
 * fine in Node and fatal in a browser bundle: the modules listed below read
 * files or open sockets at import time (`fs`, `path`, `crypto`), so a static
 * import from the bridge pulls `fs` into every client graph that touches the
 * `@sports/prediction-engine` barrel, and webpack then stops the production
 * build with `Module not found: Can't resolve 'fs'`.
 *
 * Every production Vercel build between 2026-11-25 03:00 UTC and 18:00 UTC
 * died that way; live traffic stayed on the pre-V56 deploy.
 *
 * So the registry is split by runtime:
 *   - pure modules -> ./zero-orphan-expected-metrics-bridge.ts (client-safe)
 *   - Node-only modules -> this file (server/test only, never in a client graph)
 *
 * Server callers and the zero-orphan audit test merge the two maps with
 * `fullModuleNamespaceRegistry()`. Adding a module here means: it imports
 * `fs`, `path`, `crypto`, or another Node builtin at module scope.
 */
import * as ns_em_defensive_target_share from "../expected-metrics/defensive-target-share.js";
import * as ns_nfl_gse_belichick_omni_causal_world_model from "../nfl/gse_belichick_omni_causal_world_model.js";
import * as ns_nfl_master_situational_reasoning_aggregator from "../nfl/master-situational-reasoning-aggregator.js";
import * as ns_nfl_preflight_roster_gate from "../nfl/preflight-roster-gate.js";
import * as ns_nfl_public_boards from "../nfl/public-boards.js";
import * as ns_nfl_route_shell from "../nfl/route-shell.js";
import * as ns_nfl_site_rebuild from "../nfl/site-rebuild.js";
import * as ns_nfl_situational_reality from "../nfl/situational-reality.js";
import * as ns_nfl_snap_state from "../nfl/snap-state.js";
import * as ns_nfl_week7_live from "../nfl/week7-live.js";

export const NODE_ONLY_MODULE_NAMESPACE_REGISTRY: Readonly<
  Record<string, Record<string, unknown>>
> = {
  "expected-metrics/defensive-target-share.ts": ns_em_defensive_target_share,
  "nfl/gse_belichick_omni_causal_world_model.ts": ns_nfl_gse_belichick_omni_causal_world_model,
  "nfl/master-situational-reasoning-aggregator.ts": ns_nfl_master_situational_reasoning_aggregator,
  "nfl/preflight-roster-gate.ts": ns_nfl_preflight_roster_gate,
  "nfl/public-boards.ts": ns_nfl_public_boards,
  "nfl/route-shell.ts": ns_nfl_route_shell,
  "nfl/site-rebuild.ts": ns_nfl_site_rebuild,
  "nfl/situational-reality.ts": ns_nfl_situational_reality,
  "nfl/snap-state.ts": ns_nfl_snap_state,
  "nfl/week7-live.ts": ns_nfl_week7_live,
};

export const NODE_ONLY_MODULE_IDS: readonly string[] = Object.keys(
  NODE_ONLY_MODULE_NAMESPACE_REGISTRY,
);