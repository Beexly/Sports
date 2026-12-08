import { createHash } from "node:crypto";
import { appendFileSync, existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";

export type CrmProvider = "beehiiv" | "convertkit" | "resend";

export type CrmAttemptOutcome =
  | "DISPATCHED"
  | "QUARANTINED_UNKNOWN_CONSENT"
  | "QUARANTINED_INVALID_EMAIL"
  | "SKIPPED_DUPLICATE_IDEMPOTENCY"
  | "DEFERRED_RATE_LIMIT"
  | "PROVIDER_ERROR";

export interface CrmContactCandidate {
  readonly email: string;
  readonly consentStatus?: "OPTED_IN" | "UNKNOWN" | "UNSUBSCRIBED" | "BOUNCED" | string;
  readonly consentSource?: string | null;
  readonly metadata?: Readonly<Record<string, unknown>>;
}

export interface CrmAttemptRecord {
  readonly attemptId: string;
  readonly idempotencyKey: string;
  readonly provider: CrmProvider;
  readonly campaignId: string;
  readonly emailNormalized: string;
  readonly consentStatusObserved: string;
  readonly consentSourceObserved: string;
  readonly outcome: CrmAttemptOutcome;
  readonly dispatched: boolean;
  readonly recordedAtUtc: string;
  readonly reason: string;
}

export interface CrmTelemetrySnapshot {
  readonly eligibleOptIn: number;
  readonly dispatched: number;
  readonly quarantinedUnknownConsent: number;
  readonly quarantinedInvalidEmail: number;
  readonly skippedDuplicate: number;
  readonly deferredRateLimit: number;
  readonly providerErrors: number;
}

export interface CrmDispatcherRequest {
  readonly provider: CrmProvider;
  readonly campaignId: string;
  readonly email: string;
  readonly idempotencyKey: string;
  readonly consentSource: string;
  readonly metadata?: Readonly<Record<string, unknown>>;
}

export type CrmDispatcher = (request: CrmDispatcherRequest) => Promise<void> | void;

export interface CrmAttemptLedgerOptions {
  readonly provider: CrmProvider;
  readonly ledgerPath?: string;
  readonly maxPerMinute?: number;
  readonly maxPerHour?: number;
  readonly dispatcher?: CrmDispatcher;
  readonly now?: () => Date;
}

export interface DkimSelectorInput {
  readonly selector: string;
  readonly txtRecord: string;
}

export interface DeliverabilityDnsInput {
  readonly sendingDomain: string;
  readonly spfRecord: string;
  readonly dkimSelectors: readonly DkimSelectorInput[];
  readonly dmarcRecord: string;
}

export interface DeliverabilityDnsReport {
  readonly ready: boolean;
  readonly sendingDomain: string;
  readonly spfValid: boolean;
  readonly dkimValid: boolean;
  readonly dmarcValid: boolean;
  readonly issues: readonly string[];
}

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function computeCrmIdempotencyKey(
  provider: CrmProvider,
  campaignId: string,
  email: string,
): string {
  const normalizedEmail = email.trim().toLowerCase();
  return createHash("sha256")
    .update(`${provider}:${campaignId.trim()}:${normalizedEmail}`)
    .digest("hex");
}

export function evaluateDeliverabilityDnsReadiness(
  input: DeliverabilityDnsInput,
): DeliverabilityDnsReport {
  const issues: string[] = [];
  const sendingDomain = input.sendingDomain.trim().toLowerCase();
  if (!sendingDomain || !/^[a-z0-9.-]+\.[a-z]{2,}$/i.test(sendingDomain)) {
    issues.push("sendingDomain must be a valid FQDN");
  }

  const spf = input.spfRecord.trim();
  const hasSpfVersion = /\bv=spf1\b/i.test(spf);
  const hasDangerousAll = /\+all\b/i.test(spf);
  const hasClosingAll = /[-~?]all\b/i.test(spf);
  const spfValid = hasSpfVersion && !hasDangerousAll && hasClosingAll;
  if (!hasSpfVersion) issues.push("SPF record missing v=spf1");
  if (hasDangerousAll) issues.push("SPF record uses unsafe +all open relay qualifier");
  if (!hasClosingAll) issues.push("SPF record missing terminal -all/~all/?all qualifier");

  let dkimValid = input.dkimSelectors.length > 0;
  if (input.dkimSelectors.length === 0) {
    issues.push("At least one active DKIM selector is required");
  } else {
    for (const sel of input.dkimSelectors) {
      const selector = sel.selector.trim();
      const txt = sel.txtRecord.trim();
      const hasDkimVer = /\bv=DKIM1\b/i.test(txt);
      const pMatch = /\bp=([^;\s]+)/i.exec(txt);
      if (!selector) {
        dkimValid = false;
        issues.push("DKIM selector name cannot be empty");
      }
      if (!hasDkimVer) {
        dkimValid = false;
        issues.push(`DKIM selector ${selector || "<empty>"} missing v=DKIM1`);
      }
      if (!pMatch || !pMatch[1] || pMatch[1].trim().length < 16) {
        dkimValid = false;
        issues.push(`DKIM selector ${selector || "<empty>"} missing non-empty public key p=`);
      }
    }
  }

  const dmarc = input.dmarcRecord.trim();
  const hasDmarcVer = /\bv=DMARC1\b/i.test(dmarc);
  const policyMatch = /\bp=(none|quarantine|reject)\b/i.exec(dmarc);
  const policy = policyMatch?.[1]?.toLowerCase() ?? null;
  const dmarcValid = hasDmarcVer && (policy === "quarantine" || policy === "reject");
  if (!hasDmarcVer) issues.push("DMARC record missing v=DMARC1");
  if (!policy) {
    issues.push("DMARC record missing p= policy");
  } else if (policy === "none") {
    issues.push("DMARC policy p=none is monitoring-only; enforce p=quarantine or p=reject before live sends");
  }

  return {
    ready: issues.length === 0,
    sendingDomain,
    spfValid,
    dkimValid,
    dmarcValid,
    issues,
  };
}

/**
 * Append-only CRM attempt ledger with non-negotiable fail-closed unknown-consent quarantine,
 * SHA-256 idempotency deduplication, and sliding-window rate-limit enforcement.
 */
export class CrmAttemptLedger {
  readonly provider: CrmProvider;
  readonly ledgerPath: string | null;
  readonly maxPerMinute: number;
  readonly maxPerHour: number;
  private readonly dispatcher?: CrmDispatcher;
  private readonly now: () => Date;
  private readonly records: CrmAttemptRecord[] = [];
  private readonly dispatchedKeys = new Set<string>();
  private readonly dispatchTimestampsMs: number[] = [];
  private telemetry: {
    eligibleOptIn: number;
    dispatched: number;
    quarantinedUnknownConsent: number;
    quarantinedInvalidEmail: number;
    skippedDuplicate: number;
    deferredRateLimit: number;
    providerErrors: number;
  } = {
    eligibleOptIn: 0,
    dispatched: 0,
    quarantinedUnknownConsent: 0,
    quarantinedInvalidEmail: 0,
    skippedDuplicate: 0,
    deferredRateLimit: 0,
    providerErrors: 0,
  };

  constructor(options: CrmAttemptLedgerOptions) {
    this.provider = options.provider;
    this.ledgerPath = options.ledgerPath ? resolve(options.ledgerPath) : null;
    this.maxPerMinute = options.maxPerMinute ?? 60;
    this.maxPerHour = options.maxPerHour ?? 1000;
    if (!(Number.isInteger(this.maxPerMinute) && this.maxPerMinute > 0)) {
      throw new Error("maxPerMinute must be a positive integer");
    }
    if (!(Number.isInteger(this.maxPerHour) && this.maxPerHour >= this.maxPerMinute)) {
      throw new Error("maxPerHour must be an integer >= maxPerMinute");
    }
    this.dispatcher = options.dispatcher;
    this.now = options.now ?? (() => new Date());

    if (this.ledgerPath && existsSync(this.ledgerPath)) {
      this.hydrateExistingLedger(this.ledgerPath);
    }
  }

  private hydrateExistingLedger(path: string): void {
    const content = readFileSync(path, "utf8");
    for (const line of content.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      const parsed = JSON.parse(trimmed) as CrmAttemptRecord;
      this.records.push(parsed);
      if (parsed.dispatched && parsed.outcome === "DISPATCHED") {
        this.dispatchedKeys.add(parsed.idempotencyKey);
        const ts = Date.parse(parsed.recordedAtUtc);
        if (Number.isFinite(ts)) this.dispatchTimestampsMs.push(ts);
      }
    }
  }

  private appendRecord(record: CrmAttemptRecord): CrmAttemptRecord {
    this.records.push(record);
    if (this.ledgerPath) {
      mkdirSync(dirname(this.ledgerPath), { recursive: true });
      appendFileSync(this.ledgerPath, `${JSON.stringify(record)}\n`, { encoding: "utf8" });
    }
    return record;
  }

  getRecords(): readonly CrmAttemptRecord[] {
    return this.records;
  }

  getTelemetry(): CrmTelemetrySnapshot {
    return { ...this.telemetry };
  }

  async recordAndDispatch(
    campaignId: string,
    candidate: CrmContactCandidate,
  ): Promise<CrmAttemptRecord> {
    const nowDate = this.now();
    const nowMs = nowDate.getTime();
    const recordedAtUtc = nowDate.toISOString();
    const normalizedEmail = (candidate.email ?? "").trim().toLowerCase();
    const consentStatusObserved = (candidate.consentStatus ?? "UNKNOWN").trim() || "UNKNOWN";
    const consentSourceObserved = (candidate.consentSource ?? "").trim();
    const idempotencyKey = computeCrmIdempotencyKey(this.provider, campaignId, normalizedEmail);
    const attemptId = createHash("sha256")
      .update(`${idempotencyKey}:${recordedAtUtc}:${this.records.length}`)
      .digest("hex")
      .slice(0, 16);

    if (!EMAIL_REGEX.test(normalizedEmail)) {
      this.telemetry.quarantinedInvalidEmail += 1;
      return this.appendRecord({
        attemptId,
        idempotencyKey,
        provider: this.provider,
        campaignId,
        emailNormalized: normalizedEmail,
        consentStatusObserved,
        consentSourceObserved,
        outcome: "QUARANTINED_INVALID_EMAIL",
        dispatched: false,
        recordedAtUtc,
        reason: "Invalid recipient email syntax; contact quarantined",
      });
    }

    // Fail-closed Unknown-Consent Never Sends gate (non-bypassable by design).
    if (consentStatusObserved !== "OPTED_IN" || consentSourceObserved.length === 0) {
      this.telemetry.quarantinedUnknownConsent += 1;
      return this.appendRecord({
        attemptId,
        idempotencyKey,
        provider: this.provider,
        campaignId,
        emailNormalized: normalizedEmail,
        consentStatusObserved,
        consentSourceObserved,
        outcome: "QUARANTINED_UNKNOWN_CONSENT",
        dispatched: false,
        recordedAtUtc,
        reason:
          consentStatusObserved !== "OPTED_IN"
            ? `Unknown-Consent Never Sends gate blocked status=${consentStatusObserved}`
            : "Unknown-Consent Never Sends gate blocked empty consentSource",
      });
    }

    this.telemetry.eligibleOptIn += 1;

    if (this.dispatchedKeys.has(idempotencyKey)) {
      this.telemetry.skippedDuplicate += 1;
      return this.appendRecord({
        attemptId,
        idempotencyKey,
        provider: this.provider,
        campaignId,
        emailNormalized: normalizedEmail,
        consentStatusObserved,
        consentSourceObserved,
        outcome: "SKIPPED_DUPLICATE_IDEMPOTENCY",
        dispatched: false,
        recordedAtUtc,
        reason: "Duplicate attempt prevented by idempotency key",
      });
    }

    const recentMinute = this.dispatchTimestampsMs.filter((ts) => nowMs - ts < 60_000).length;
    const recentHour = this.dispatchTimestampsMs.filter((ts) => nowMs - ts < 3_600_000).length;
    if (recentMinute >= this.maxPerMinute || recentHour >= this.maxPerHour) {
      this.telemetry.deferredRateLimit += 1;
      return this.appendRecord({
        attemptId,
        idempotencyKey,
        provider: this.provider,
        campaignId,
        emailNormalized: normalizedEmail,
        consentStatusObserved,
        consentSourceObserved,
        outcome: "DEFERRED_RATE_LIMIT",
        dispatched: false,
        recordedAtUtc,
        reason:
          recentMinute >= this.maxPerMinute
            ? `Rate limit reached (${recentMinute}/${this.maxPerMinute} per minute)`
            : `Rate limit reached (${recentHour}/${this.maxPerHour} per hour)`,
      });
    }

    if (this.dispatcher) {
      try {
        await this.dispatcher({
          provider: this.provider,
          campaignId,
          email: normalizedEmail,
          idempotencyKey,
          consentSource: consentSourceObserved,
          metadata: candidate.metadata,
        });
      } catch (err) {
        this.telemetry.providerErrors += 1;
        return this.appendRecord({
          attemptId,
          idempotencyKey,
          provider: this.provider,
          campaignId,
          emailNormalized: normalizedEmail,
          consentStatusObserved,
          consentSourceObserved,
          outcome: "PROVIDER_ERROR",
          dispatched: false,
          recordedAtUtc,
          reason: err instanceof Error ? err.message : String(err),
        });
      }
    }

    this.dispatchedKeys.add(idempotencyKey);
    this.dispatchTimestampsMs.push(nowMs);
    this.telemetry.dispatched += 1;

    return this.appendRecord({
      attemptId,
      idempotencyKey,
      provider: this.provider,
      campaignId,
      emailNormalized: normalizedEmail,
      consentStatusObserved,
      consentSourceObserved,
      outcome: "DISPATCHED",
      dispatched: true,
      recordedAtUtc,
      reason: "Verified opt-in contact dispatched within rate limits",
    });
  }

  async processBatch(
    campaignId: string,
    candidates: readonly CrmContactCandidate[],
  ): Promise<{
    readonly records: readonly CrmAttemptRecord[];
    readonly telemetry: CrmTelemetrySnapshot;
  }> {
    const batchRecords: CrmAttemptRecord[] = [];
    for (const candidate of candidates) {
      batchRecords.push(await this.recordAndDispatch(campaignId, candidate));
    }
    return {
      records: batchRecords,
      telemetry: this.getTelemetry(),
    };
  }
}
