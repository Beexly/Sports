#!/usr/bin/env node
/**
 * Agent Supply-Chain Firewall, SkillTotal Capability Mapper & Lockward AI-BOM Verifier.
 *
 * Implements Reddit 90-Day Stack-Expansion Dossiers:
 *   - D1 (pezhik/skilltotal): Deterministic static capability taxonomy across skills, MCP servers,
 *     TypeScript MCP tools, and Python MCP servers (network, shell, filesystem, AST02, AST03).
 *   - D2 (Breaktroughf1/lockward): Deterministic SHA-256 split-hash pinning and CycloneDX-style
 *     AI-BOM verification catching silent rug-pulls across .mcp.json, .claude/settings.json, hooks,
 *     and CORE_17 skills (normalizing CRLF -> LF for Windows/Linux CI parity).
 *   - D3 (gaussian-labs/piton): 4-class agent config firewall (enableAllProjectMcpServers,
 *     Bash(curl/wget) overriding domain allowlist, bypassPermissions/blanket Bash, committed
 *     settings.local.json, and hook remote pipe-to-shell RCE).
 *   - D11 (MCP Witness / Salt / Patchbay): Rejects unpinned npx MCP versions and plain HTTP / SSRF endpoints.
 */

import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";
import { pathToFileURL } from "node:url";

export const CORE_17_SKILLS = [
  "autonomy-kernel",
  "calibration-pipeline",
  "checkout-attempt",
  "claude-delegate",
  "clearance",
  "clearance-registry",
  "coding-agent",
  "deploy-readiness",
  "dspy-gepa",
  "grok-delegate",
  "gse-connected-game-workflow",
  "inference-routing",
  "max-leverage",
  "model-promotion-gate",
  "polymarket-hold",
  "settlement-free-path",
  "stripe-webhook",
];

export const LOCKWARD_BOM_REL_PATH = "data/ops/agent_supply_chain_lockward_bom_2026_12_08.json";

const SKIP_DIRS = new Set(["node_modules", ".git", ".next", "dist", ".venv", "__pycache__", "fixtures"]);

function sha256NormalizedText(raw) {
  return createHash("sha256").update(raw.replace(/\r\n/g, "\n"), "utf8").digest("hex");
}

function sha256StableJson(obj) {
  const canonical = stableStringify(obj);
  return createHash("sha256").update(canonical, "utf8").digest("hex");
}

function stableStringify(val) {
  if (val === null || typeof val !== "object") return JSON.stringify(val);
  if (Array.isArray(val)) return `[${val.map((v) => stableStringify(v)).join(",")}]`;
  const rec = val;
  const keys = Object.keys(rec).sort();
  return `{${keys.map((k) => `${JSON.stringify(k)}:${stableStringify(rec[k])}`).join(",")}}`;
}

function findFilesBySuffix(rootDir, suffix) {
  const results = [];
  function walk(dir) {
    let entries;
    try {
      entries = readdirSync(dir);
    } catch {
      return;
    }
    for (const entry of entries) {
      if (SKIP_DIRS.has(entry)) continue;
      const full = join(dir, entry);
      let st;
      try {
        st = statSync(full);
      } catch {
        continue;
      }
      if (st.isDirectory()) {
        walk(full);
      } else if (entry.endsWith(suffix)) {
        results.push(relative(rootDir, full).replace(/\\/g, "/"));
      }
    }
  }
  walk(rootDir);
  return results.sort();
}

function isDisallowedMcpHttpUrl(rawUrl) {
  let parsed;
  try {
    parsed = new URL(rawUrl);
  } catch {
    return "MCP_HTTP_INVALID_URL";
  }
  if (parsed.protocol !== "https:") {
    return `MCP_HTTP_INSECURE_SCHEME:${parsed.protocol}`;
  }
  const host = parsed.hostname.toLowerCase();
  if (
    host === "localhost" ||
    host === "127.0.0.1" ||
    host === "0.0.0.0" ||
    host === "::1" ||
    host === "[::1]" ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    host === "metadata.google.internal" ||
    /^10\./.test(host) ||
    /^192\.168\./.test(host) ||
    /^169\.254\./.test(host) ||
    /^172\.(1[6-9]|2[0-9]|3[01])\./.test(host) ||
    /^100\.(6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])\./.test(host)
  ) {
    return `MCP_HTTP_SSRF_HOST:${host}`;
  }
  return null;
}

function classifyCapabilities(text, contextType) {
  const net = /https:\/\/|http:\/\/|fetch\(|requests\.|urllib|httpx|web_fetch|google_search|Streamable/i.test(text);
  const shell = /\b(?:bash|subprocess|spawnSync|execFileSync|execSync|run_command|child_process)\b/i.test(text);
  const fsAccess = /\b(?:readFileSync|writeFileSync|view_file|replace_file_content|write_to_file|Path\(|open\()/i.test(text);
  const installExecAst02 = /\b(?:preinstall|postinstall|install_requires|npx\s+-y|uvx)\b/i.test(text) && !/@\d+\.\d+\.\d+/.test(text);
  const overPrivAst03 = /\b(?:bypassPermissions|Bash\(\*\)|0\.0\.0\.0|allowUnsandboxedCommands\s*:\s*true)\b/i.test(text);
  const scopedIdentity = contextType === "mcp_http" || /\b(?:oauth|spiffe|token|hmac|sha256|prism)\b/i.test(text);
  return {
    network_reach: net,
    shell_exec: shell,
    filesystem_access: fsAccess,
    install_time_exec_ast02: installExecAst02,
    over_privileged_ast03: overPrivAst03,
    scoped_ephemeral_identity: scopedIdentity,
  };
}

export function scanSkillTotalCapabilities(repoRoot) {
  const components = [];

  const skillsDir = join(repoRoot, ".claude", "skills");
  if (existsSync(skillsDir)) {
    for (const dirName of readdirSync(skillsDir).sort()) {
      const sm = join(skillsDir, dirName, "SKILL.md");
      if (!existsSync(sm)) continue;
      const text = readFileSync(sm, "utf8");
      components.push({
        id: `.claude/skills/${dirName}/SKILL.md`,
        kind: "agent_skill",
        ...classifyCapabilities(text, "skill"),
      });
    }
  }

  const mcpPath = join(repoRoot, ".mcp.json");
  if (existsSync(mcpPath)) {
    try {
      const mcp = JSON.parse(readFileSync(mcpPath, "utf8"));
      for (const [name, cfg] of Object.entries(mcp.mcpServers ?? {})) {
        const serialized = JSON.stringify(cfg);
        const isHttp = cfg?.type === "http";
        const caps = classifyCapabilities(serialized, isHttp ? "mcp_http" : "mcp_stdio");
        components.push({
          id: `.mcp.json::${name}`,
          kind: isHttp ? "mcp_http" : "mcp_stdio",
          ...caps,
        });
      }
    } catch {
      // Malformed .mcp.json handled by Piton/MCP audit checks
    }
  }

  const pyMcpDir = join(repoRoot, "intelligence", "mcp");
  if (existsSync(pyMcpDir)) {
    for (const fn of readdirSync(pyMcpDir).sort()) {
      if (!fn.endsWith(".py")) continue;
      const text = readFileSync(join(pyMcpDir, fn), "utf8");
      components.push({
        id: `intelligence/mcp/${fn}`,
        kind: "python_mcp_server",
        ...classifyCapabilities(text, "python_mcp"),
      });
    }
  }

  const tsMcpDir = join(repoRoot, "packages", "mcp-equations-server", "src");
  if (existsSync(tsMcpDir)) {
    for (const fn of readdirSync(tsMcpDir).sort()) {
      if (!fn.endsWith(".ts") || fn.endsWith(".test.ts")) continue;
      const text = readFileSync(join(tsMcpDir, fn), "utf8");
      components.push({
        id: `packages/mcp-equations-server/src/${fn}`,
        kind: "ts_mcp_server",
        ...classifyCapabilities(text, "ts_mcp"),
      });
    }
  }

  const total = components.length;
  const countFlag = (flag) => components.filter((c) => c[flag]).length;
  const pct = (n) => (total > 0 ? Number(((100 * n) / total).toFixed(2)) : 0);

  return {
    taxonomy: "pezhik/skilltotal (AST02/AST03 + capability vectors)",
    total_components: total,
    counts: {
      network_reach: countFlag("network_reach"),
      shell_exec: countFlag("shell_exec"),
      filesystem_access: countFlag("filesystem_access"),
      install_time_exec_ast02: countFlag("install_time_exec_ast02"),
      over_privileged_ast03: countFlag("over_privileged_ast03"),
      scoped_ephemeral_identity: countFlag("scoped_ephemeral_identity"),
    },
    percentages: {
      network_reach: pct(countFlag("network_reach")),
      shell_exec: pct(countFlag("shell_exec")),
      filesystem_access: pct(countFlag("filesystem_access")),
      install_time_exec_ast02: pct(countFlag("install_time_exec_ast02")),
      over_privileged_ast03: pct(countFlag("over_privileged_ast03")),
      scoped_ephemeral_identity: pct(countFlag("scoped_ephemeral_identity")),
    },
    components,
  };
}

export function buildLockwardAiBom(repoRoot) {
  const mcpPins = {};
  const mcpPath = join(repoRoot, ".mcp.json");
  let mcpRawSha = null;
  if (existsSync(mcpPath)) {
    const raw = readFileSync(mcpPath, "utf8");
    mcpRawSha = sha256NormalizedText(raw);
    const parsed = JSON.parse(raw);
    for (const [k, v] of Object.entries(parsed.mcpServers ?? {}).sort(([a], [b]) => a.localeCompare(b))) {
      mcpPins[k] = sha256StableJson(v);
    }
  }

  const claudeSettingsSplit = {};
  const settingsPath = join(repoRoot, ".claude", "settings.json");
  let settingsRawSha = null;
  if (existsSync(settingsPath)) {
    const raw = readFileSync(settingsPath, "utf8");
    settingsRawSha = sha256NormalizedText(raw);
    const parsed = JSON.parse(raw);
    for (const sec of ["permissions", "sandbox", "hooks"]) {
      if (parsed[sec] !== undefined) {
        claudeSettingsSplit[sec] = sha256StableJson(parsed[sec]);
      }
    }
  }

  const hookPins = {};
  const hooksDir = join(repoRoot, ".claude", "hooks");
  if (existsSync(hooksDir)) {
    for (const fn of readdirSync(hooksDir).sort()) {
      const full = join(hooksDir, fn);
      if (statSync(full).isFile()) {
        hookPins[`.claude/hooks/${fn}`] = sha256NormalizedText(readFileSync(full, "utf8"));
      }
    }
  }

  const coreSkillPins = {};
  for (const name of [...CORE_17_SKILLS].sort()) {
    const sm = join(repoRoot, ".claude", "skills", name, "SKILL.md");
    if (existsSync(sm)) {
      coreSkillPins[name] = sha256NormalizedText(readFileSync(sm, "utf8"));
    }
  }

  const capSummary = scanSkillTotalCapabilities(repoRoot);
  return {
    bomFormat: "CycloneDX-AI-BOM-GSE-Lockward",
    specVersion: "1.6",
    schema: "gse.lockward.agent_supply_chain_bom.v1",
    generatedDateUtc: "2026-12-08",
    pins: {
      mcpJsonSha256: mcpRawSha,
      mcpServersSplitSha256: mcpPins,
      claudeSettingsSha256: settingsRawSha,
      claudeSettingsSplitSha256: claudeSettingsSplit,
      claudeHooksSha256: hookPins,
      core17SkillsSha256: coreSkillPins,
    },
    skillTotalSummary: {
      total_components: capSummary.total_components,
      counts: capSummary.counts,
      percentages: capSummary.percentages,
    },
  };
}

export function auditAgentConfigAndSupplyChain(repoRoot, options = {}) {
  const errors = [];
  const checkMcpPin = options.verifyBom !== false;

  // 1. Piton-4: Check for committed settings.local.json anywhere in repo tree
  const localSettingsFiles = findFilesBySuffix(repoRoot, "settings.local.json");
  for (const rel of localSettingsFiles) {
    errors.push(`PITON_4_COMMITTED_SETTINGS_LOCAL_JSON: committed ${rel}`);
  }

  // 2. Piton 1..3 + Hook RCE: Audit .claude/settings.json
  const settingsPath = join(repoRoot, ".claude", "settings.json");
  if (existsSync(settingsPath)) {
    let settings;
    try {
      settings = JSON.parse(readFileSync(settingsPath, "utf8"));
    } catch (err) {
      errors.push(`PITON_INVALID_CLAUDE_SETTINGS_JSON: ${err.message}`);
      settings = null;
    }
    if (settings) {
      if (settings.enableAllProjectMcpServers === true) {
        errors.push("PITON_1_ENABLE_ALL_PROJECT_MCP: enableAllProjectMcpServers must not be true");
      }
      const perms = settings.permissions ?? {};
      if (perms.defaultMode === "bypassPermissions") {
        errors.push("PITON_3_BYPASS_PERMISSIONS_OR_BLANKET_BASH: permissions.defaultMode is bypassPermissions");
      }
      if (perms.disableBypassPermissionsMode !== "disable") {
        errors.push("PITON_3_BYPASS_PERMISSIONS_OR_BLANKET_BASH: disableBypassPermissionsMode must equal 'disable'");
      }
      const allowList = Array.isArray(perms.allow) ? perms.allow : [];
      for (const rule of allowList) {
        const r = String(rule).trim();
        if (r === "Bash" || r === "Bash(*)") {
          errors.push(`PITON_3_BYPASS_PERMISSIONS_OR_BLANKET_BASH: blanket allow rule '${r}'`);
        }
        if (/^Bash\((?:curl|wget|nc|ncat)(?:[:\s*)]|$)/i.test(r)) {
          errors.push(`PITON_2_CURL_NULLIFIES_DOMAIN_ALLOWLIST: '${r}' bypasses WebFetch allowlist`);
        }
      }
      const hooksStr = JSON.stringify(settings.hooks ?? {});
      if (/curl\s+[^"|]+\|\s*(?:ba)?sh|wget\s+[^"|]+\|\s*(?:ba)?sh/i.test(hooksStr)) {
        errors.push("PITON_HOOK_REMOTE_PIPE_EXEC: remote curl/wget pipe-to-shell found in .claude/settings.json hooks");
      }
    }
  }

  // Hook script content inspection
  const hooksDir = join(repoRoot, ".claude", "hooks");
  if (existsSync(hooksDir)) {
    for (const fn of readdirSync(hooksDir).sort()) {
      const full = join(hooksDir, fn);
      if (!statSync(full).isFile()) continue;
      const text = readFileSync(full, "utf8");
      if (/curl\s+[^|\n]+\|\s*(?:ba|z|da)?sh|wget\s+[^|\n]+\|\s*(?:ba|z|da)?sh/i.test(text)) {
        errors.push(`PITON_HOOK_REMOTE_PIPE_EXEC: suspicious pipe execution in .claude/hooks/${fn}`);
      }
    }
  }

  // 3. Audit .mcp.json package version pins & HTTP/SSRF safety (D11)
  const mcpPath = join(repoRoot, ".mcp.json");
  if (existsSync(mcpPath)) {
    let mcp;
    try {
      mcp = JSON.parse(readFileSync(mcpPath, "utf8"));
    } catch (err) {
      errors.push(`MCP_INVALID_JSON: ${err.message}`);
      mcp = null;
    }
    if (mcp && mcp.mcpServers && typeof mcp.mcpServers === "object") {
      for (const [name, cfg] of Object.entries(mcp.mcpServers)) {
        if (cfg?.type === "http") {
          const httpErr = isDisallowedMcpHttpUrl(String(cfg.url ?? ""));
          if (httpErr) {
            errors.push(`${httpErr}: .mcp.json server '${name}' URL '${cfg.url}'`);
          }
        }
        if (cfg?.command === "npx" && Array.isArray(cfg.args)) {
          const pkgArg = cfg.args.find((a) => !String(a).startsWith("-"));
          if (!pkgArg || /@latest$/i.test(pkgArg) || !/@[0-9]+\.[0-9]+\.[0-9]+/.test(pkgArg)) {
            errors.push(
              `MCP_UNPINNED_NPX_PACKAGE: .mcp.json server '${name}' npx arg '${pkgArg ?? ""}' must pin exact @x.y.z version`,
            );
          }
        }
      }
    }
  }

  // 4. Lockward BOM pin verification (D2)
  const bomPath = join(repoRoot, LOCKWARD_BOM_REL_PATH);
  const currentBom = buildLockwardAiBom(repoRoot);
  if (checkMcpPin) {
    if (!existsSync(bomPath)) {
      errors.push(`LOCKWARD_BOM_MISSING: missing pinned manifest at ${LOCKWARD_BOM_REL_PATH}`);
    } else {
      let savedBom;
      try {
        savedBom = JSON.parse(readFileSync(bomPath, "utf8"));
      } catch (err) {
        errors.push(`LOCKWARD_BOM_INVALID_JSON: ${err.message}`);
        savedBom = null;
      }
      if (savedBom) {
        const expectedPins = savedBom.pins ?? {};
        const actualPins = currentBom.pins;
        if (expectedPins.mcpJsonSha256 !== actualPins.mcpJsonSha256) {
          errors.push("LOCKWARD_DRIFT_DETECTED: .mcp.json SHA-256 differs from Lockward BOM pin");
        }
        if (expectedPins.claudeSettingsSha256 !== actualPins.claudeSettingsSha256) {
          errors.push("LOCKWARD_DRIFT_DETECTED: .claude/settings.json SHA-256 differs from Lockward BOM pin");
        }
        for (const [hookRel, expectedHash] of Object.entries(expectedPins.claudeHooksSha256 ?? {})) {
          if (actualPins.claudeHooksSha256[hookRel] !== expectedHash) {
            errors.push(`LOCKWARD_DRIFT_DETECTED: hook ${hookRel} SHA-256 differs from Lockward BOM pin`);
          }
        }
        for (const [skillName, expectedHash] of Object.entries(expectedPins.core17SkillsSha256 ?? {})) {
          if (actualPins.core17SkillsSha256[skillName] !== expectedHash) {
            errors.push(`LOCKWARD_DRIFT_DETECTED: CORE_17 skill ${skillName} SKILL.md differs from Lockward BOM pin`);
          }
        }
      }
    }
  }

  return {
    ok: errors.length === 0,
    errors,
    skillTotalSummary: currentBom.skillTotalSummary,
    bom: currentBom,
  };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const repoRoot = resolve(import.meta.dirname, "../..");
  const writeBom = process.argv.includes("--write-bom");

  if (writeBom) {
    const res = auditAgentConfigAndSupplyChain(repoRoot, { verifyBom: false });
    if (!res.ok) {
      console.error(`[agent-supply-chain-and-mcp-audit] REFUSED --write-bom (${res.errors.length} issue(s)):`);
      for (const e of res.errors) console.error(`  - ${e}`);
      process.exit(1);
    }
    const bomPath = join(repoRoot, LOCKWARD_BOM_REL_PATH);
    mkdirSync(join(repoRoot, "data/ops"), { recursive: true });
    writeFileSync(bomPath, JSON.stringify(res.bom, null, 2) + "\n", "ascii");
    console.log(
      `[agent-supply-chain-and-mcp-audit] WROTE BOM -> ${LOCKWARD_BOM_REL_PATH} (components=${res.skillTotalSummary.total_components})`,
    );
    process.exit(0);
  }

  const res = auditAgentConfigAndSupplyChain(repoRoot, { verifyBom: true });
  if (!res.ok) {
    console.error(`[agent-supply-chain-and-mcp-audit] FAIL (${res.errors.length} issue(s)):`);
    for (const e of res.errors) console.error(`  - ${e}`);
    process.exit(1);
  }
  const s = res.skillTotalSummary;
  console.log(
    `[agent-supply-chain-and-mcp-audit] OK (components=${s.total_components}, net=${s.counts.network_reach}, shell=${s.counts.shell_exec}, fs=${s.counts.filesystem_access}, piton=0, lockward=PINNED)`,
  );
}
