import { describe, it, expect, afterEach } from "vitest";
import { execFileSync } from "node:child_process";
import {
  existsSync,
  mkdtempSync,
  mkdirSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import {
  DataIngestionAdapter,
  PathTraversalError,
  ExternalFeedIngestionError,
  CrmAttemptLedger,
  evaluateDeliverabilityDnsReadiness,
} from "./index.js";

const tempDirs: string[] = [];

function createTempDir(prefix: string): string {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  tempDirs.push(dir);
  return dir;
}

afterEach(() => {
  while (tempDirs.length > 0) {
    const dir = tempDirs.pop();
    if (dir && existsSync(dir)) {
      rmSync(dir, { recursive: true, force: true });
    }
  }
});

describe("Wave 3 DataIngestionAdapter (CSV/JSON/JSONL/Parquet + Path Security)", () => {
  it("parses RFC-4180 CSV with quoted commas, JSON arrays, and JSONL with deterministic SHA-256 receipts", () => {
    const baseDir = createTempDir("gse-ext-feed-");
    const adapter = new DataIngestionAdapter({
      baseDir,
      now: () => new Date("2026-12-07T23:55:00.000Z"),
    });

    const csvPath = join(baseDir, "contacts.csv");
    writeFileSync(
      csvPath,
      'email,note,consent_status,consent_source\n"alpha@example.com","Dallas, TX signup",OPTED_IN,web_form\n"beta@example.com","Quoted ""VIP"" tier",UNKNOWN,\n',
    );
    const csvReceipt1 = adapter.readFeed<Record<string, string>>("contacts.csv");
    const csvReceipt2 = adapter.readFeed<Record<string, string>>("contacts.csv");

    expect(csvReceipt1.format).toBe("csv");
    expect(csvReceipt1.complianceClassification).toBe("FIRST_PARTY_LOCAL_DROP");
    expect(csvReceipt1.recordCount).toBe(2);
    expect(csvReceipt1.rows[0]?.note).toBe("Dallas, TX signup");
    expect(csvReceipt1.rows[1]?.note).toBe('Quoted "VIP" tier');
    expect(csvReceipt1.sha256).toMatch(/^[a-f0-9]{64}$/);
    expect(csvReceipt1.sha256).toBe(csvReceipt2.sha256);

    writeFileSync(
      join(baseDir, "lines.json"),
      JSON.stringify({ rows: [{ player: "Zach Charbonnet", line: 75.5 }] }),
    );
    const jsonReceipt = adapter.readFeed("lines.json");
    expect(jsonReceipt.format).toBe("json");
    expect(jsonReceipt.recordCount).toBe(1);
    expect(jsonReceipt.rows[0]).toEqual({ player: "Zach Charbonnet", line: 75.5 });

    writeFileSync(
      join(baseDir, "events.jsonl"),
      '{"id":1,"team":"SEA"}\n{"id":2,"team":"DAL"}\n',
    );
    const jsonlReceipt = adapter.readFeed("events.jsonl");
    expect(jsonlReceipt.format).toBe("jsonl");
    expect(jsonlReceipt.recordCount).toBe(2);
    expect(jsonlReceipt.rows[1]).toEqual({ id: 2, team: "DAL" });
  });

  it("verifies real Parquet PAR1 magic and reads Parquet rows via local Python reader while rejecting corrupt Parquet envelopes", () => {
    const baseDir = createTempDir("gse-ext-parquet-");
    const parquetPath = join(baseDir, "sample.parquet");
    execFileSync("python3", [
      "-c",
      [
        "import sys",
        "try:",
        "  import polars as pl",
        '  pl.DataFrame([{"player": "CeeDee Lamb", "yards": 92.5}, {"player": "Zach Charbonnet", "yards": 75.5}]).write_parquet(sys.argv[1])',
        "except Exception:",
        "  import pyarrow as pa, pyarrow.parquet as pq",
        '  pq.write_table(pa.Table.from_pylist([{"player": "CeeDee Lamb", "yards": 92.5}, {"player": "Zach Charbonnet", "yards": 75.5}]), sys.argv[1])',
      ].join("\n"),
      parquetPath,
    ]);

    const adapter = new DataIngestionAdapter({ baseDir });
    const receipt = adapter.readFeed("sample.parquet");
    expect(receipt.format).toBe("parquet");
    expect(receipt.recordCount).toBe(2);
    expect(receipt.rows[0]?.player).toBe("CeeDee Lamb");

    writeFileSync(join(baseDir, "fake.parquet"), "NOT_A_PARQUET_FILE");
    expect(() => adapter.readFeed("fake.parquet")).toThrow(ExternalFeedIngestionError);
  });

  it("rejects parent traversal, absolute paths, symlink escapes, unsupported extensions, and oversized files", () => {
    const rootDir = createTempDir("gse-ext-sec-");
    const baseDir = join(rootDir, "external_feeds");
    const outsideDir = join(rootDir, "outside");
    mkdirSync(baseDir, { recursive: true });
    mkdirSync(outsideDir, { recursive: true });

    writeFileSync(join(outsideDir, "secret.csv"), "a,b\n1,2\n");
    symlinkSync(join(outsideDir, "secret.csv"), join(baseDir, "escape.csv"));
    writeFileSync(join(baseDir, "bad.txt"), "hello");
    writeFileSync(join(baseDir, "big.json"), JSON.stringify([{ x: "1234567890" }]));

    const adapter = new DataIngestionAdapter({ baseDir, maxBytes: 16 });
    expect(() => adapter.readFeed("../outside/secret.csv")).toThrow(PathTraversalError);
    expect(() => adapter.readFeed("/etc/passwd")).toThrow(PathTraversalError);
    expect(() => adapter.readFeed("escape.csv")).toThrow(PathTraversalError);
    expect(() => adapter.readFeed("bad.txt")).toThrow(ExternalFeedIngestionError);
    expect(() => adapter.readFeed("big.json")).toThrow(ExternalFeedIngestionError);
  });
});

describe("Wave 3 CrmAttemptLedger & Deliverability DNS Evaluator", () => {
  it("enforces fail-closed Unknown-Consent Never Sends, deduplicates by idempotency key, and enforces rate limits", async () => {
    const dir = createTempDir("gse-crm-ledger-");
    const ledgerPath = join(dir, "attempts.jsonl");
    const sent: string[] = [];
    let currentMs = Date.parse("2026-12-07T23:55:00.000Z");

    const ledger = new CrmAttemptLedger({
      provider: "beehiiv",
      ledgerPath,
      maxPerMinute: 2,
      maxPerHour: 10,
      now: () => new Date(currentMs),
      dispatcher: (req) => {
        sent.push(req.email);
      },
    });

    const batch = await ledger.processBatch("mnf-w13", [
      { email: "unknown@example.com", consentStatus: "UNKNOWN", consentSource: "legacy_dump" },
      { email: "unsub@example.com", consentStatus: "UNSUBSCRIBED", consentSource: "web_footer" },
      { email: "nosrc@example.com", consentStatus: "OPTED_IN", consentSource: "   " },
      { email: "not-an-email", consentStatus: "OPTED_IN", consentSource: "signup_page" },
      { email: "OptedOne@example.com", consentStatus: "OPTED_IN", consentSource: "footer_form" },
      { email: "optedone@example.com", consentStatus: "OPTED_IN", consentSource: "footer_form" },
      { email: "OptedTwo@example.com", consentStatus: "OPTED_IN", consentSource: "checkout_optin" },
      { email: "OptedThree@example.com", consentStatus: "OPTED_IN", consentSource: "checkout_optin" },
    ]);

    expect(sent).toEqual(["optedone@example.com", "optedtwo@example.com"]);
    expect(batch.records.map((r) => r.outcome)).toEqual([
      "QUARANTINED_UNKNOWN_CONSENT",
      "QUARANTINED_UNKNOWN_CONSENT",
      "QUARANTINED_UNKNOWN_CONSENT",
      "QUARANTINED_INVALID_EMAIL",
      "DISPATCHED",
      "SKIPPED_DUPLICATE_IDEMPOTENCY",
      "DISPATCHED",
      "DEFERRED_RATE_LIMIT",
    ]);
    expect(batch.telemetry).toEqual({
      eligibleOptIn: 4,
      dispatched: 2,
      quarantinedUnknownConsent: 3,
      quarantinedInvalidEmail: 1,
      skippedDuplicate: 1,
      deferredRateLimit: 1,
      providerErrors: 0,
    });

    // Reloading persisted JSONL ledger must remember prior dispatched idempotency keys.
    currentMs += 120_000;
    const reloaded = new CrmAttemptLedger({
      provider: "beehiiv",
      ledgerPath,
      maxPerMinute: 5,
      now: () => new Date(currentMs),
      dispatcher: (req) => {
        sent.push(req.email);
      },
    });
    const dupAfterRestart = await reloaded.recordAndDispatch("mnf-w13", {
      email: "optedone@example.com",
      consentStatus: "OPTED_IN",
      consentSource: "footer_form",
    });
    expect(dupAfterRestart.outcome).toBe("SKIPPED_DUPLICATE_IDEMPOTENCY");
    expect(sent).toHaveLength(2);
  });

  it("validates SPF/DKIM/DMARC DNS deliverability readiness deterministically", () => {
    const pass = evaluateDeliverabilityDnsReadiness({
      sendingDomain: "mail.galaxysportsedge.com",
      spfRecord: "v=spf1 include:_spf.resend.com include:spf.beehiiv.com -all",
      dkimSelectors: [
        { selector: "resend._domainkey", txtRecord: "v=DKIM1; k=rsa; p=MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8A" },
      ],
      dmarcRecord: "v=DMARC1; p=quarantine; rua=mailto:dmarc@galaxysportsedge.com",
    });
    expect(pass.ready).toBe(true);
    expect(pass.issues).toEqual([]);

    const fail = evaluateDeliverabilityDnsReadiness({
      sendingDomain: "galaxysportsedge.com",
      spfRecord: "v=spf1 +all",
      dkimSelectors: [{ selector: "s1", txtRecord: "v=DKIM1; k=rsa; p=" }],
      dmarcRecord: "v=DMARC1; p=none",
    });
    expect(fail.ready).toBe(false);
    expect(fail.spfValid).toBe(false);
    expect(fail.dkimValid).toBe(false);
    expect(fail.dmarcValid).toBe(false);
    expect(fail.issues.length).toBeGreaterThanOrEqual(3);
  });
});
