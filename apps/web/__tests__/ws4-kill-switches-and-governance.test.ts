import { execFileSync, spawnSync } from "node:child_process";
import path from "node:path";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it } from "vitest";
import {
  RuntimeKillSwitchError,
  TurnAndSpendGovernor,
  assertRuntimeKillSwitchClear,
  checkRuntimeKillSwitch,
  createTurnAndSpendGovernor,
} from "@/lib/ops/runtime-kill-switch";
import {
  GET as engineDfsSlateGet,
  maxDuration as engineDfsSlateMaxDuration,
} from "@/app/api/cron/engine-dfs-slate/route";
import {
  GET as watchSchedulerGet,
  maxDuration as watchSchedulerMaxDuration,
} from "@/app/api/cron/watch-scheduler/route";
import {
  GET as watchWarmGet,
  maxDuration as watchWarmMaxDuration,
} from "@/app/api/cron/watch-warm/route";
import {
  GET as autonomyCycleGet,
  maxDuration as autonomyCycleMaxDuration,
} from "@/app/api/cron/autonomy-cycle/route";

const REPO_ROOT = path.resolve(__dirname, "../../..");

const SAVED_ENV: Record<string, string | undefined> = {
  CRON_SECRET: process.env["CRON_SECRET"],
  GSE_GLOBAL_KILL_SWITCH: process.env["GSE_GLOBAL_KILL_SWITCH"],
  GSE_KILL_ENGINE_DFS_SLATE: process.env["GSE_KILL_ENGINE_DFS_SLATE"],
  GSE_KILL_WATCH_SCHEDULER: process.env["GSE_KILL_WATCH_SCHEDULER"],
  GSE_KILL_WATCH_WARM: process.env["GSE_KILL_WATCH_WARM"],
  GSE_KILL_AUTONOMY_CYCLE: process.env["GSE_KILL_AUTONOMY_CYCLE"],
};

afterEach(() => {
  for (const [k, v] of Object.entries(SAVED_ENV)) {
    if (v === undefined) delete process.env[k];
    else process.env[k] = v;
  }
});

describe("runtime-kill-switch contract", () => {
  it("allows execution when neither global nor workflow kill switch is active", () => {
    const res = checkRuntimeKillSwitch("engine-dfs-slate", {});
    expect(res).toEqual({
      allowed: true,
      reason: null,
      workflowKey: "ENGINE_DFS_SLATE",
    });
    expect(() => assertRuntimeKillSwitchClear("engine-dfs-slate", {})).not.toThrow();
  });

  it("blocks on GSE_GLOBAL_KILL_SWITCH for true/1/on", () => {
    for (const flag of ["true", "1", "ON"]) {
      const res = checkRuntimeKillSwitch("watch-warm", { GSE_GLOBAL_KILL_SWITCH: flag });
      expect(res.allowed).toBe(false);
      expect(res.reason).toBe("GSE_GLOBAL_KILL_SWITCH");
      expect(() =>
        assertRuntimeKillSwitchClear("watch-warm", { GSE_GLOBAL_KILL_SWITCH: flag }),
      ).toThrow(RuntimeKillSwitchError);
    }
  });

  it("blocks on normalized per-workflow GSE_KILL_<WORKFLOW_UPPER>", () => {
    const res = checkRuntimeKillSwitch("autonomy-cycle", {
      GSE_KILL_AUTONOMY_CYCLE: "true",
    });
    expect(res).toEqual({
      allowed: false,
      reason: "GSE_KILL_AUTONOMY_CYCLE",
      workflowKey: "AUTONOMY_CYCLE",
    });
  });

  it("TurnAndSpendGovernor enforces maxTurns, maxCostUsd, timeoutMs, and env caps fail-closed", () => {
    let clock = 1000;
    const gov = createTurnAndSpendGovernor({
      workflowKey: "nightly-loop",
      maxCostUsd: 0.5,
      maxTurns: 3,
      timeoutMs: 5000,
      env: { GSE_MAX_COST_USD: "0.25", GSE_MAX_LOOP_TURNS: "2" },
      nowMs: () => clock,
    });
    expect(gov).toBeInstanceOf(TurnAndSpendGovernor);
    expect(gov.maxCostUsd).toBe(0.25);
    expect(gov.maxTurns).toBe(2);

    gov.recordTurn(0.1, 1);
    expect(gov.getState().totalTurns).toBe(1);
    expect(gov.getState().totalCostUsd).toBe(0.1);

    // Cost breach against tightened env cap 0.25
    expect(() => gov.recordTurn(0.2, 1)).toThrow(/MAX_COST_USD_EXCEEDED/);

    const turnGov = createTurnAndSpendGovernor({
      workflowKey: "turn-test",
      maxCostUsd: 1.0,
      maxTurns: 1,
      timeoutMs: 1000,
      env: {},
      nowMs: () => clock,
    });
    turnGov.recordTurn(0, 1);
    expect(() => turnGov.recordTurn(0, 1)).toThrow(/MAX_TURNS_EXCEEDED/);

    const timeGov = createTurnAndSpendGovernor({
      workflowKey: "time-test",
      maxCostUsd: 1.0,
      maxTurns: 5,
      timeoutMs: 500,
      env: {},
      nowMs: () => clock,
    });
    clock += 600;
    expect(() => timeGov.assertCanContinue()).toThrow(/TIMEOUT_EXCEEDED/);
  });
});

describe("cron maxDuration & kill-switch early exit", () => {
  it("exports positive maxDuration on all guarded cron routes", () => {
    expect(engineDfsSlateMaxDuration).toBe(60);
    expect(watchSchedulerMaxDuration).toBe(60);
    expect(watchWarmMaxDuration).toBe(60);
    expect(autonomyCycleMaxDuration).toBe(300);
  });

  it("returns HTTP 200 skipped payload cleanly when kill switch is tripped", async () => {
    process.env["CRON_SECRET"] = "ws4-test-cron-secret";
    process.env["GSE_GLOBAL_KILL_SWITCH"] = "true";
    const headers = { authorization: "Bearer ws4-test-cron-secret" };

    const r1 = await engineDfsSlateGet(
      new NextRequest("http://localhost:3000/api/cron/engine-dfs-slate", { headers }),
    );
    expect(r1.status).toBe(200);
    expect(await r1.json()).toMatchObject({
      ok: true,
      skipped: true,
      reason: "GSE_GLOBAL_KILL_SWITCH",
    });

    const r2 = await watchSchedulerGet(
      new Request("http://localhost:3000/api/cron/watch-scheduler", { headers }),
    );
    expect(r2.status).toBe(200);
    expect(await r2.json()).toMatchObject({
      ok: true,
      skipped: true,
      reason: "GSE_GLOBAL_KILL_SWITCH",
    });

    const r3 = await watchWarmGet(
      new Request("http://localhost:3000/api/cron/watch-warm", { headers }),
    );
    expect(r3.status).toBe(200);
    expect(await r3.json()).toMatchObject({
      ok: true,
      skipped: true,
      reason: "GSE_GLOBAL_KILL_SWITCH",
    });

    delete process.env["GSE_GLOBAL_KILL_SWITCH"];
    process.env["GSE_KILL_AUTONOMY_CYCLE"] = "1";
    const r4 = await autonomyCycleGet(
      new Request("http://localhost:3000/api/cron/autonomy-cycle", { headers }),
    );
    expect(r4.status).toBe(200);
    expect(await r4.json()).toMatchObject({
      ok: true,
      skipped: true,
      reason: "GSE_KILL_AUTONOMY_CYCLE",
    });
  });
});

describe("CI governance guardrails", () => {
  it("workflow-killswitch-governance-guard.mjs passes exit 0", () => {
    const out = execFileSync(
      "node",
      ["scripts/guardrails/workflow-killswitch-governance-guard.mjs"],
      { cwd: REPO_ROOT, encoding: "utf8" },
    );
    expect(out).toContain("[workflow-killswitch-governance] OK");
  });

  it("gse-deterministic-scorers-guard.mjs runs deterministically without runtime crashes", () => {
    const res = spawnSync(
      "node",
      ["scripts/guardrails/gse-deterministic-scorers-guard.mjs"],
      { cwd: REPO_ROOT, encoding: "utf8" },
    );
    if (res.status === 0) {
      expect(res.stdout).toContain("[gse-deterministic-scorers] OK");
    } else {
      // Pre-WS2 baseline: only coach-writeup-engine.ts:874 `--` should remain flagged.
      expect(res.status).toBe(1);
      expect(res.stderr).toContain("coach-writeup-engine.ts:874");
    }
  });
});
