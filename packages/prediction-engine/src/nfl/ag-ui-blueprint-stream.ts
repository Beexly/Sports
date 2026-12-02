/**
 * AG-UI v1.0 event stream contract with Casbin-style fail-closed entitlement redaction
 * and consumer zero-jargon scrubbing (all Stage 5 picks/odds gated server-side).
 */

export type AgUiSubjectTier = "guest" | "free" | "pro" | "admin";

export type AgUiResource =
  | "blueprint:public_environment"
  | "stage5:official_picks"
  | "stage5:fair_odds"
  | "stage5:sgp_legs";

export type AgUiAction = "read" | "publish";

export type AgUiEventType =
  | "RUN_STARTED"
  | "STEP_STARTED"
  | "STEP_FINISHED"
  | "STATE_SNAPSHOT"
  | "STATE_DELTA"
  | "TEXT_MESSAGE_CONTENT"
  | "RUN_FINISHED"
  | "RUN_ERROR";

export interface AgUiBaseEvent {
  readonly type: AgUiEventType;
  readonly timestampMs: number;
}

export interface AgUiRunStartedEvent extends AgUiBaseEvent {
  readonly type: "RUN_STARTED";
  readonly threadId: string;
  readonly runId: string;
}

export interface AgUiStepEvent extends AgUiBaseEvent {
  readonly type: "STEP_STARTED" | "STEP_FINISHED";
  readonly stepName: string;
}

export interface AgUiStateSnapshotEvent extends AgUiBaseEvent {
  readonly type: "STATE_SNAPSHOT";
  readonly snapshot: Record<string, unknown>;
}

export interface JsonPatchOp {
  readonly op: "add" | "replace" | "remove" | "test";
  readonly path: string;
  readonly value?: unknown;
}

export interface AgUiStateDeltaEvent extends AgUiBaseEvent {
  readonly type: "STATE_DELTA";
  readonly delta: readonly JsonPatchOp[];
}

export interface AgUiTextMessageContentEvent extends AgUiBaseEvent {
  readonly type: "TEXT_MESSAGE_CONTENT";
  readonly messageId: string;
  readonly delta: string;
}

export interface AgUiRunFinishedEvent extends AgUiBaseEvent {
  readonly type: "RUN_FINISHED";
  readonly threadId: string;
  readonly runId: string;
}

export interface AgUiRunErrorEvent extends AgUiBaseEvent {
  readonly type: "RUN_ERROR";
  readonly message: string;
  readonly code: string;
}

export type AgUiEvent =
  | AgUiRunStartedEvent
  | AgUiStepEvent
  | AgUiStateSnapshotEvent
  | AgUiStateDeltaEvent
  | AgUiTextMessageContentEvent
  | AgUiRunFinishedEvent
  | AgUiRunErrorEvent;

export interface EntitlementDecision {
  readonly allowed: boolean;
  readonly subjectTier: AgUiSubjectTier;
  readonly resource: AgUiResource;
  readonly action: AgUiAction;
  readonly reason: string;
}

const POLICY_MATRIX: Readonly<Record<AgUiSubjectTier, Readonly<Record<AgUiResource, readonly AgUiAction[]>>>> = {
  guest: {
    "blueprint:public_environment": ["read"],
    "stage5:official_picks": [],
    "stage5:fair_odds": [],
    "stage5:sgp_legs": [],
  },
  free: {
    "blueprint:public_environment": ["read"],
    "stage5:official_picks": [],
    "stage5:fair_odds": [],
    "stage5:sgp_legs": [],
  },
  pro: {
    "blueprint:public_environment": ["read"],
    "stage5:official_picks": ["read"],
    "stage5:fair_odds": ["read"],
    "stage5:sgp_legs": ["read"],
  },
  admin: {
    "blueprint:public_environment": ["read", "publish"],
    "stage5:official_picks": ["read", "publish"],
    "stage5:fair_odds": ["read", "publish"],
    "stage5:sgp_legs": ["read", "publish"],
  },
};

const STAGE5_SENSITIVE_KEYS: ReadonlySet<string> = new Set([
  "official_picks",
  "officialPicks",
  "fair_odds",
  "fairOdds",
  "sgp_legs",
  "sgpLegs",
  "publishAllowed",
  "kelly_fraction",
  "kellyFraction",
  "selection",
  "price",
]);

const STAGE5_PATH_RE = /\/(?:official_picks|officialPicks|fair_odds|fairOdds|sgp_legs|sgpLegs|publishAllowed|kelly_fraction|kellyFraction|selection|price)\b/i;

const CONSUMER_JARGON_RE =
  /\b(?:EPA|CPOE|RYOE|YACOE|PROE|DVOA|Sinkhorn|Venn-?ABERS|Cholesky|Romano|smECE|tau_hat|JEV|log-?odds|10,000\s+worlds)\b/gi;

export function evaluateEntitlementPolicy(
  subjectTier: AgUiSubjectTier | string,
  resource: AgUiResource,
  action: AgUiAction = "read",
): EntitlementDecision {
  const tierRules = (POLICY_MATRIX as Record<string, Record<AgUiResource, readonly AgUiAction[]>>)[subjectTier];
  if (!tierRules) {
    return {
      allowed: false,
      subjectTier: "guest",
      resource,
      action,
      reason: "fail_closed_unknown_tier",
    };
  }
  const allowedActions = tierRules[resource];
  const allowed = Array.isArray(allowedActions) && allowedActions.includes(action);
  return {
    allowed,
    subjectTier: subjectTier as AgUiSubjectTier,
    resource,
    action,
    reason: allowed ? "policy_allow" : "fail_closed_policy_deny",
  };
}

function redactSnapshotValue(val: unknown): unknown {
  if (Array.isArray(val)) {
    return val.map((item) => redactSnapshotValue(item));
  }
  if (val !== null && typeof val === "object") {
    const out: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(val as Record<string, unknown>)) {
      if (STAGE5_SENSITIVE_KEYS.has(k)) {
        continue;
      }
      out[k] = redactSnapshotValue(v);
    }
    return out;
  }
  if (typeof val === "string") {
    return scrubConsumerJargon(val);
  }
  return val;
}

export function scrubConsumerJargon(text: string): string {
  return String(text).replace(CONSUMER_JARGON_RE, "matchup metric");
}

export function sanitizeAgUiEventForTier(
  event: AgUiEvent,
  subjectTier: AgUiSubjectTier | string,
): AgUiEvent {
  const canReadStage5 = evaluateEntitlementPolicy(subjectTier, "stage5:official_picks", "read").allowed;
  const isConsumerSurface = subjectTier !== "admin";

  if (event.type === "STATE_SNAPSHOT") {
    const cleaned = canReadStage5
      ? event.snapshot
      : {
          ...(redactSnapshotValue(event.snapshot) as Record<string, unknown>),
          paywallUrl: "https://www.galaxysportsedge.com/packages",
          stage5Redacted: true,
        };
    return {
      ...event,
      snapshot: cleaned,
    };
  }

  if (event.type === "STATE_DELTA" && !canReadStage5) {
    const filteredOps: JsonPatchOp[] = event.delta.map((op) => {
      if (STAGE5_PATH_RE.test(op.path)) {
        return { op: "remove", path: op.path };
      }
      if (op.value !== undefined) {
        return { ...op, value: redactSnapshotValue(op.value) };
      }
      return op;
    });
    return {
      ...event,
      delta: filteredOps,
    };
  }

  if (event.type === "TEXT_MESSAGE_CONTENT" && isConsumerSurface) {
    const scrubbedDelta = scrubConsumerJargon(event.delta);
    const safeDelta = canReadStage5
      ? scrubbedDelta
      : scrubbedDelta.replace(/\b(?:official\s+pick|best\s+bet|sgp\s+leg)\b/gi, "member-gated card");
    return {
      ...event,
      delta: safeDelta,
    };
  }

  return event;
}

export function serializeAgUiSseEvent(
  event: AgUiEvent,
  subjectTier: AgUiSubjectTier | string,
): string {
  const safeEvent = sanitizeAgUiEventForTier(event, subjectTier);
  return `data: ${JSON.stringify(safeEvent)}\n\n`;
}
