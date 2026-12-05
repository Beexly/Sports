/**
 * Shared runtime kill-switch and turn/spend governor for GSE cron routes and workers.
 *
 * Fail-closed contract:
 *  - Checks `GSE_GLOBAL_KILL_SWITCH` (`true` / `1` / `on` / `yes`)
 *  - Checks `GSE_KILL_<WORKFLOW_UPPER>`
 *  - Enforces bounded spend (`maxCostUsd`), turn (`maxTurns`), and wall-clock (`timeoutMs`) caps
 */

const TRUTHY_KILL_VALUES = new Set(["1", "true", "on", "yes"]);

export interface KillSwitchCheckResult {
  readonly allowed: boolean;
  readonly reason: string | null;
  readonly workflowKey: string;
}

export class RuntimeKillSwitchError extends Error {
  readonly workflowKey: string;
  readonly reason: string;

  constructor(workflowKey: string, reason: string) {
    super(`Runtime kill switch tripped for ${workflowKey}: ${reason}`);
    this.name = "RuntimeKillSwitchError";
    this.workflowKey = workflowKey;
    this.reason = reason;
  }
}

export function normalizeWorkflowKey(workflowKey: string): string {
  const normalized = (workflowKey || "")
    .trim()
    .replace(/[^A-Za-z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toUpperCase();
  return normalized.length > 0 ? normalized : "UNKNOWN";
}

function isTruthyKillFlag(value: string | undefined): boolean {
  if (typeof value !== "string") return false;
  return TRUTHY_KILL_VALUES.has(value.trim().toLowerCase());
}

export function checkRuntimeKillSwitch(
  workflowKey: string,
  env: Record<string, string | undefined> = process.env,
): KillSwitchCheckResult {
  const normalized = normalizeWorkflowKey(workflowKey);
  if (isTruthyKillFlag(env["GSE_GLOBAL_KILL_SWITCH"])) {
    return {
      allowed: false,
      reason: "GSE_GLOBAL_KILL_SWITCH",
      workflowKey: normalized,
    };
  }
  const perWorkflowEnv = `GSE_KILL_${normalized}`;
  if (isTruthyKillFlag(env[perWorkflowEnv])) {
    return {
      allowed: false,
      reason: perWorkflowEnv,
      workflowKey: normalized,
    };
  }
  return {
    allowed: true,
    reason: null,
    workflowKey: normalized,
  };
}

export function assertRuntimeKillSwitchClear(
  workflowKey: string,
  env: Record<string, string | undefined> = process.env,
): void {
  const status = checkRuntimeKillSwitch(workflowKey, env);
  if (!status.allowed) {
    throw new RuntimeKillSwitchError(
      status.workflowKey,
      status.reason ?? "KILL_SWITCH_ACTIVE",
    );
  }
}

export interface TurnAndSpendGovernorOptions {
  readonly workflowKey: string;
  readonly maxCostUsd?: number;
  readonly maxTurns?: number;
  readonly timeoutMs?: number;
  readonly env?: Record<string, string | undefined>;
  readonly nowMs?: () => number;
}

export interface TurnAndSpendGovernorState {
  readonly workflowKey: string;
  readonly totalCostUsd: number;
  readonly maxCostUsd: number;
  readonly totalTurns: number;
  readonly maxTurns: number;
  readonly elapsedMs: number;
  readonly timeoutMs: number;
}

function tightenFloatCap(explicit: number, envRaw: string | undefined): number {
  let cap = explicit;
  if (typeof envRaw === "string" && envRaw.trim().length > 0) {
    const parsed = Number(envRaw.trim());
    if (Number.isFinite(parsed) && parsed >= 0) {
      cap = Math.min(cap, parsed);
    }
  }
  return cap;
}

function tightenIntCap(explicit: number, envRaw: string | undefined): number {
  let cap = explicit;
  if (typeof envRaw === "string" && envRaw.trim().length > 0) {
    const parsed = Number.parseInt(envRaw.trim(), 10);
    if (Number.isFinite(parsed) && parsed >= 0) {
      cap = Math.min(cap, parsed);
    }
  }
  return cap;
}

export class TurnAndSpendGovernor {
  readonly workflowKey: string;
  readonly maxCostUsd: number;
  readonly maxTurns: number;
  readonly timeoutMs: number;
  private readonly env: Record<string, string | undefined>;
  private readonly nowMs: () => number;
  private readonly startedAtMs: number;
  private totalCostUsd = 0;
  private totalTurns = 0;

  constructor(options: TurnAndSpendGovernorOptions) {
    this.workflowKey = normalizeWorkflowKey(options.workflowKey);
    this.env = options.env ?? process.env;
    this.nowMs = options.nowMs ?? (() => Date.now());
    this.startedAtMs = this.nowMs();
    this.maxCostUsd = tightenFloatCap(
      options.maxCostUsd ?? 0.5,
      this.env["GSE_MAX_COST_USD"],
    );
    this.maxTurns = tightenIntCap(
      options.maxTurns ?? 20,
      this.env["GSE_MAX_LOOP_TURNS"],
    );
    this.timeoutMs = options.timeoutMs ?? 480_000;
    if (!Number.isFinite(this.maxCostUsd) || this.maxCostUsd < 0) {
      throw new RuntimeKillSwitchError(this.workflowKey, "INVALID_MAX_COST_USD");
    }
    if (!Number.isFinite(this.maxTurns) || this.maxTurns < 0) {
      throw new RuntimeKillSwitchError(this.workflowKey, "INVALID_MAX_TURNS");
    }
    if (!Number.isFinite(this.timeoutMs) || this.timeoutMs < 0) {
      throw new RuntimeKillSwitchError(this.workflowKey, "INVALID_TIMEOUT_MS");
    }
  }

  assertCanContinue(): void {
    assertRuntimeKillSwitchClear(this.workflowKey, this.env);
    const elapsed = this.nowMs() - this.startedAtMs;
    if (elapsed > this.timeoutMs) {
      throw new RuntimeKillSwitchError(
        this.workflowKey,
        `TIMEOUT_EXCEEDED:${elapsed}ms>${this.timeoutMs}ms`,
      );
    }
  }

  recordTurn(costUsd = 0, turns = 1): void {
    this.assertCanContinue();
    if (!Number.isFinite(costUsd) || costUsd < 0 || !Number.isFinite(turns) || turns < 0) {
      throw new RuntimeKillSwitchError(this.workflowKey, "NEGATIVE_OR_NONFINITE_USAGE");
    }
    this.totalCostUsd += costUsd;
    this.totalTurns += turns;
    if (this.totalCostUsd > this.maxCostUsd + 1e-9) {
      throw new RuntimeKillSwitchError(
        this.workflowKey,
        `MAX_COST_USD_EXCEEDED:${this.totalCostUsd.toFixed(6)}>${this.maxCostUsd.toFixed(6)}`,
      );
    }
    if (this.totalTurns > this.maxTurns) {
      throw new RuntimeKillSwitchError(
        this.workflowKey,
        `MAX_TURNS_EXCEEDED:${this.totalTurns}>${this.maxTurns}`,
      );
    }
    const elapsed = this.nowMs() - this.startedAtMs;
    if (elapsed > this.timeoutMs) {
      throw new RuntimeKillSwitchError(
        this.workflowKey,
        `TIMEOUT_EXCEEDED:${elapsed}ms>${this.timeoutMs}ms`,
      );
    }
  }

  getState(): TurnAndSpendGovernorState {
    return {
      workflowKey: this.workflowKey,
      totalCostUsd: Math.round(this.totalCostUsd * 1e6) / 1e6,
      maxCostUsd: this.maxCostUsd,
      totalTurns: this.totalTurns,
      maxTurns: this.maxTurns,
      elapsedMs: this.nowMs() - this.startedAtMs,
      timeoutMs: this.timeoutMs,
    };
  }
}

export function createTurnAndSpendGovernor(
  options: TurnAndSpendGovernorOptions,
): TurnAndSpendGovernor {
  return new TurnAndSpendGovernor(options);
}
