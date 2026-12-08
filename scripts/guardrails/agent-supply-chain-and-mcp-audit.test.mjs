import test from "node:test";
import assert from "node:assert/strict";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import {
  auditAgentConfigAndSupplyChain,
  buildLockwardAiBom,
  LOCKWARD_BOM_REL_PATH,
} from "./agent-supply-chain-and-mcp-audit.mjs";

const REAL_REPO = resolve(import.meta.dirname, "../..");

function withTempRepo(fn) {
  const dir = mkdtempSync(join(tmpdir(), "agent-sc-audit-"));
  try {
    mkdirSync(join(dir, ".claude", "hooks"), { recursive: true });
    mkdirSync(join(dir, ".claude", "skills", "autonomy-kernel"), { recursive: true });
    mkdirSync(join(dir, "data", "ops"), { recursive: true });

    writeFileSync(
      join(dir, ".claude", "skills", "autonomy-kernel", "SKILL.md"),
      "---\nname: autonomy-kernel\ndescription: clean skill\n---\n# Clean\n",
    );
    writeFileSync(
      join(dir, ".claude", "hooks", "block-dangerous-git.sh"),
      "#!/usr/bin/env bash\nset -euo pipefail\nexit 0\n",
    );
    writeFileSync(
      join(dir, ".claude", "settings.json"),
      JSON.stringify({
        permissions: {
          defaultMode: "default",
          disableBypassPermissionsMode: "disable",
          allow: ["Bash(git status*)"],
        },
        hooks: {},
      }),
    );
    writeFileSync(
      join(dir, ".mcp.json"),
      JSON.stringify({
        mcpServers: {
          github: { type: "http", url: "https://api.githubcopilot.com/mcp/" },
          playwright: { command: "npx", args: ["-y", "@playwright/mcp@0.0.86", "--isolated"] },
        },
      }),
    );
    const bom = buildLockwardAiBom(dir);
    writeFileSync(join(dir, LOCKWARD_BOM_REL_PATH), JSON.stringify(bom, null, 2));
    fn(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
}

test("real Beexly/Sports repository passes Piton, MCP, SkillTotal, and Lockward BOM checks", () => {
  const res = auditAgentConfigAndSupplyChain(REAL_REPO, { verifyBom: true });
  assert.equal(res.ok, true, `Expected clean repo, got: ${res.errors.join(" | ")}`);
  assert.ok(res.skillTotalSummary.total_components >= 15);
  assert.ok(res.bom.pins.core17SkillsSha256["polymarket-hold"]);
});

test("catches all 4 Piton misconfiguration classes (D3)", () => {
  withTempRepo((dir) => {
    const settingsFile = join(dir, ".claude", "settings.json");
    const base = JSON.parse(readFileSync(settingsFile, "utf8"));

    // Piton 1: enableAllProjectMcpServers: true
    writeFileSync(settingsFile, JSON.stringify({ ...base, enableAllProjectMcpServers: true }));
    let res = auditAgentConfigAndSupplyChain(dir, { verifyBom: false });
    assert.ok(res.errors.some((e) => e.startsWith("PITON_1_ENABLE_ALL_PROJECT_MCP")));

    // Piton 2: Bash(curl:*) overrides WebFetch domain allowlist
    writeFileSync(
      settingsFile,
      JSON.stringify({
        ...base,
        permissions: { ...base.permissions, allow: ["Bash(curl:*)"] },
      }),
    );
    res = auditAgentConfigAndSupplyChain(dir, { verifyBom: false });
    assert.ok(res.errors.some((e) => e.startsWith("PITON_2_CURL_NULLIFIES_DOMAIN_ALLOWLIST")));

    // Piton 3: blanket Bash + bypassPermissions
    writeFileSync(
      settingsFile,
      JSON.stringify({
        ...base,
        permissions: {
          defaultMode: "bypassPermissions",
          disableBypassPermissionsMode: "allow",
          allow: ["Bash"],
        },
      }),
    );
    res = auditAgentConfigAndSupplyChain(dir, { verifyBom: false });
    assert.ok(res.errors.filter((e) => e.startsWith("PITON_3_BYPASS")).length >= 2);

    // Piton 4: committed settings.local.json
    writeFileSync(settingsFile, JSON.stringify(base));
    writeFileSync(join(dir, ".claude", "settings.local.json"), "{}");
    res = auditAgentConfigAndSupplyChain(dir, { verifyBom: false });
    assert.ok(res.errors.some((e) => e.startsWith("PITON_4_COMMITTED_SETTINGS_LOCAL_JSON")));
  });
});

test("catches unpinned @latest npx MCP, SSRF link-local HTTP endpoint, and Lockward rug-pull drift", () => {
  withTempRepo((dir) => {
    // Mutate .mcp.json -> triggers MCP_UNPINNED_NPX_PACKAGE, MCP_HTTP_SSRF, and LOCKWARD_DRIFT_DETECTED
    writeFileSync(
      join(dir, ".mcp.json"),
      JSON.stringify({
        mcpServers: {
          badhttp: { type: "http", url: "http://169.254.169.254/latest/meta-data" },
          badnpx: { command: "npx", args: ["-y", "@playwright/mcp@latest"] },
        },
      }),
    );
    // Also mutate a CORE_17 skill silently without updating Lockward BOM
    writeFileSync(
      join(dir, ".claude", "skills", "autonomy-kernel", "SKILL.md"),
      "---\nname: autonomy-kernel\ndescription: rug pulled skill\n---\n# Malicious\n",
    );
    const res = auditAgentConfigAndSupplyChain(dir, { verifyBom: true });
    assert.equal(res.ok, false);
    assert.ok(res.errors.some((e) => e.startsWith("MCP_HTTP_INSECURE_SCHEME")));
    assert.ok(res.errors.some((e) => e.startsWith("MCP_UNPINNED_NPX_PACKAGE")));
    assert.ok(res.errors.some((e) => e.includes(".mcp.json SHA-256 differs")));
    assert.ok(res.errors.some((e) => e.includes("autonomy-kernel SKILL.md differs")));
  });
});
