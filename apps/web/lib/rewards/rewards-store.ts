/**
 * GSE Rewards & Credit-Back Store (dual backend).
 *
 * 1) Postgres when !isStubMode() (CREATE TABLE IF NOT EXISTS for
 *    gse_referral_links, gse_referral_events, gse_store_credit_mints with zero
 *    changes to packages/db/prisma/schema.prisma).
 * 2) Local atomic JSON file for dev/CI/stub mode (non-Vercel) or when
 *    GSE_REWARDS_STORE_PATH is explicitly configured.
 * 3) On Vercel + stub mode: refuses durable writes honestly so routes return 503.
 *
 * Implements StoreCreditStore (`getMint`, `putMint`) compatible with `settlePack`
 * in `apps/web/lib/billing/store-credit-ledger.ts`.
 */

import { createHash } from "node:crypto";
import { promises as fs } from "node:fs";
import path from "node:path";
import { db, isStubMode } from "@sports/db";
import type {
  StoreCreditMintRecord,
  StoreCreditStore,
} from "@/lib/billing/store-credit-ledger";
import {
  deriveReferralCode,
  nextReferralTier,
  redactEmail,
  REFERRAL_LADDER_TIERS,
  resolveReferralTier,
  type ReferralLadderTier,
} from "./referral-ladder";

export interface ReferralLinkRecord {
  readonly code: string;
  readonly canonicalEmail: string;
  readonly rawEmail: string;
  readonly createdAt: string;
}

export type ReferralEventStatus = "PENDING" | "VERIFIED";

export interface ReferralEventRecord {
  readonly id: string;
  readonly referrerCode: string;
  readonly refereeCanonicalEmail: string;
  readonly refereeRawEmail: string;
  readonly status: ReferralEventStatus;
  readonly createdAt: string;
  readonly verifiedAt: string | null;
  readonly verificationTokenHash?: string | null;
  readonly verificationTokenExpiresAt?: string | null;
}

export interface SanitizedRefereeHint {
  readonly hint: string;
  readonly status: ReferralEventStatus;
  readonly createdAt: string;
}

export interface ReferralLadderSummary {
  readonly code: string;
  readonly verifiedCount: number;
  readonly pendingCount: number;
  readonly currentTier: ReferralLadderTier;
  readonly nextTier: ReferralLadderTier | null;
  readonly tiers: readonly (ReferralLadderTier & { readonly unlocked: boolean })[];
  readonly redactedReferees: readonly SanitizedRefereeHint[];
}

export interface RecordInviteResult {
  readonly event: ReferralEventRecord;
  readonly duplicate: boolean;
  readonly alreadyVerifiedElsewhere: boolean;
}

export interface VerifyReferralResult {
  readonly verified: boolean;
  readonly alreadyVerified: boolean;
  readonly event: ReferralEventRecord | null;
}

export interface RewardsStore extends StoreCreditStore {
  readonly backend: "postgres" | "file" | "memory" | "unavailable";
  registerReferrer(input: {
    readonly rawEmail: string;
    readonly canonicalEmail: string;
    readonly code?: string;
    readonly nowIso?: string;
  }): Promise<{ readonly link: ReferralLinkRecord; readonly created: boolean }>;
  getReferrerByCode(code: string): Promise<ReferralLinkRecord | null>;
  getReferrerByEmail(canonicalEmail: string): Promise<ReferralLinkRecord | null>;
  recordInvite(input: {
    readonly referrerCode: string;
    readonly refereeRawEmail: string;
    readonly refereeCanonicalEmail: string;
    readonly nowIso?: string;
    readonly verificationTokenHash?: string;
    readonly verificationTokenExpiresAt?: string;
  }): Promise<RecordInviteResult>;
  verifyReferral(input: {
    readonly referrerCode: string;
    readonly refereeCanonicalEmail: string;
    readonly nowIso?: string;
  }): Promise<VerifyReferralResult>;
  getLadderSummary(referrerCode: string): Promise<ReferralLadderSummary | null>;
}

export type RewardsStorageMode = "postgres" | "file" | "unavailable";

export function resolveRewardsStorageMode(): RewardsStorageMode {
  if (process.env["GSE_REWARDS_STORE_PATH"]?.trim()) return "file";
  if (!isStubMode()) return "postgres";
  if (process.env["VERCEL"] === "1") return "unavailable";
  return "file";
}

function defaultRewardsStorePath(): string {
  return (
    process.env["GSE_REWARDS_STORE_PATH"]?.trim() ||
    path.join(process.cwd(), ".gse-local", "rewards-store.json")
  );
}

function referralEventId(referrerCode: string, canonicalEmail: string): string {
  return createHash("sha256")
    .update(`${referrerCode.trim().toUpperCase()}::${canonicalEmail.trim().toLowerCase()}`)
    .digest("hex")
    .slice(0, 32);
}

function buildLadderSummary(
  code: string,
  events: readonly ReferralEventRecord[],
): ReferralLadderSummary {
  const verifiedCount = events.filter((e) => e.status === "VERIFIED").length;
  const pendingCount = events.filter((e) => e.status === "PENDING").length;
  const currentTier = resolveReferralTier(verifiedCount);
  const nextTier = nextReferralTier(verifiedCount);
  return {
    code,
    verifiedCount,
    pendingCount,
    currentTier,
    nextTier,
    tiers: REFERRAL_LADDER_TIERS.map((tier) => ({
      ...tier,
      unlocked: verifiedCount >= tier.minVerifiedFriends,
    })),
    redactedReferees: events.map((e) => ({
      hint: redactEmail(e.refereeRawEmail),
      status: e.status,
      createdAt: e.createdAt,
    })),
  };
}

// ---------------------------------------------------------------------------
// In-memory / File persistence helper
// ---------------------------------------------------------------------------

interface StoreSnapshot {
  links: ReferralLinkRecord[];
  events: ReferralEventRecord[];
  mints: StoreCreditMintRecord[];
}

function createSnapshotStore(
  backend: "memory" | "file",
  readSnapshot: () => Promise<StoreSnapshot>,
  writeSnapshot: (next: StoreSnapshot) => Promise<void>,
  withLock: <T>(fn: () => Promise<T>) => Promise<T>,
): RewardsStore {
  return {
    backend,

    async getMint(purchaseId: string, slateKey: string): Promise<StoreCreditMintRecord | null> {
      const snap = await readSnapshot();
      return (
        snap.mints.find((m) => m.purchaseId === purchaseId && m.slateKey === slateKey) ?? null
      );
    },

    async putMint(record: StoreCreditMintRecord): Promise<void> {
      await withLock(async () => {
        const snap = await readSnapshot();
        const exists = snap.mints.some(
          (m) => m.purchaseId === record.purchaseId && m.slateKey === record.slateKey,
        );
        if (exists) return;
        snap.mints.push(record);
        await writeSnapshot(snap);
      });
    },

    async registerReferrer(input) {
      return withLock(async () => {
        const snap = await readSnapshot();
        const existing = snap.links.find((l) => l.canonicalEmail === input.canonicalEmail);
        if (existing) {
          return { link: existing, created: false };
        }
        const code = (input.code ?? deriveReferralCode(input.canonicalEmail)).toUpperCase();
        const link: ReferralLinkRecord = {
          code,
          canonicalEmail: input.canonicalEmail,
          rawEmail: input.rawEmail,
          createdAt: input.nowIso ?? new Date().toISOString(),
        };
        snap.links.push(link);
        await writeSnapshot(snap);
        return { link, created: true };
      });
    },

    async getReferrerByCode(code: string): Promise<ReferralLinkRecord | null> {
      const normalized = code.trim().toUpperCase();
      const snap = await readSnapshot();
      return snap.links.find((l) => l.code === normalized) ?? null;
    },

    async getReferrerByEmail(canonicalEmail: string): Promise<ReferralLinkRecord | null> {
      const normalized = canonicalEmail.trim().toLowerCase();
      const snap = await readSnapshot();
      return snap.links.find((l) => l.canonicalEmail === normalized) ?? null;
    },

    async recordInvite(input): Promise<RecordInviteResult> {
      return withLock(async () => {
        const snap = await readSnapshot();
        const code = input.referrerCode.trim().toUpperCase();
        const existingForPair = snap.events.find(
          (e) =>
            e.referrerCode === code &&
            e.refereeCanonicalEmail === input.refereeCanonicalEmail,
        );
        if (existingForPair) {
          return {
            event: existingForPair,
            duplicate: true,
            alreadyVerifiedElsewhere: false,
          };
        }

        const verifiedElsewhere = snap.events.find(
          (e) =>
            e.refereeCanonicalEmail === input.refereeCanonicalEmail &&
            e.status === "VERIFIED",
        );
        if (verifiedElsewhere) {
          return {
            event: verifiedElsewhere,
            duplicate: true,
            alreadyVerifiedElsewhere: true,
          };
        }

        const event: ReferralEventRecord = {
          id: referralEventId(code, input.refereeCanonicalEmail),
          referrerCode: code,
          refereeCanonicalEmail: input.refereeCanonicalEmail,
          refereeRawEmail: input.refereeRawEmail,
          status: "PENDING",
          createdAt: input.nowIso ?? new Date().toISOString(),
          verifiedAt: null,
          verificationTokenHash: input.verificationTokenHash ?? null,
          verificationTokenExpiresAt: input.verificationTokenExpiresAt ?? null,
        };
        snap.events.push(event);
        await writeSnapshot(snap);
        return {
          event,
          duplicate: false,
          alreadyVerifiedElsewhere: false,
        };
      });
    },

    async verifyReferral(input): Promise<VerifyReferralResult> {
      return withLock(async () => {
        const snap = await readSnapshot();
        const code = input.referrerCode.trim().toUpperCase();
        const nowIso = input.nowIso ?? new Date().toISOString();

        const verifiedElsewhere = snap.events.find(
          (e) =>
            e.refereeCanonicalEmail === input.refereeCanonicalEmail &&
            e.status === "VERIFIED",
        );
        if (verifiedElsewhere) {
          return {
            verified: false,
            alreadyVerified: true,
            event: verifiedElsewhere,
          };
        }

        const idx = snap.events.findIndex(
          (e) =>
            e.referrerCode === code &&
            e.refereeCanonicalEmail === input.refereeCanonicalEmail,
        );

        if (idx >= 0) {
          const current = snap.events[idx]!;
          const updated: ReferralEventRecord = {
            ...current,
            status: "VERIFIED",
            verifiedAt: nowIso,
          };
          snap.events[idx] = updated;
          await writeSnapshot(snap);
          return { verified: true, alreadyVerified: false, event: updated };
        }

        const created: ReferralEventRecord = {
          id: referralEventId(code, input.refereeCanonicalEmail),
          referrerCode: code,
          refereeCanonicalEmail: input.refereeCanonicalEmail,
          refereeRawEmail: input.refereeCanonicalEmail,
          status: "VERIFIED",
          createdAt: nowIso,
          verifiedAt: nowIso,
        };
        snap.events.push(created);
        await writeSnapshot(snap);
        return { verified: true, alreadyVerified: false, event: created };
      });
    },

    async getLadderSummary(referrerCode: string): Promise<ReferralLadderSummary | null> {
      const code = referrerCode.trim().toUpperCase();
      const snap = await readSnapshot();
      const link = snap.links.find((l) => l.code === code);
      if (!link) return null;
      const events = snap.events.filter((e) => e.referrerCode === code);
      return buildLadderSummary(code, events);
    },
  };
}

export function createInMemoryRewardsStore(): RewardsStore {
  const snapshot: StoreSnapshot = { links: [], events: [], mints: [] };
  let chain: Promise<unknown> = Promise.resolve();
  return createSnapshotStore(
    "memory",
    async () => snapshot,
    async () => undefined,
    <T>(fn: () => Promise<T>): Promise<T> => {
      const next = chain.then(fn, fn);
      chain = next.then(
        () => undefined,
        () => undefined,
      );
      return next;
    },
  );
}

const fileWriteLocks = new Map<string, Promise<unknown>>();
function withFileLock<T>(filePath: string, fn: () => Promise<T>): Promise<T> {
  const prev = fileWriteLocks.get(filePath) ?? Promise.resolve();
  const next = prev.then(fn, fn);
  fileWriteLocks.set(
    filePath,
    next.then(
      () => undefined,
      () => undefined,
    ),
  );
  return next;
}

export function createFileRewardsStore(
  filePath: string = defaultRewardsStorePath(),
): RewardsStore {
  async function readSnapshot(): Promise<StoreSnapshot> {
    try {
      const raw = await fs.readFile(filePath, "utf8");
      const parsed = JSON.parse(raw) as Partial<StoreSnapshot>;
      return {
        links: Array.isArray(parsed.links) ? parsed.links : [],
        events: Array.isArray(parsed.events) ? parsed.events : [],
        mints: Array.isArray(parsed.mints) ? parsed.mints : [],
      };
    } catch (err) {
      if ((err as NodeJS.ErrnoException).code === "ENOENT") {
        return { links: [], events: [], mints: [] };
      }
      throw err;
    }
  }

  async function writeSnapshot(next: StoreSnapshot): Promise<void> {
    await fs.mkdir(path.dirname(filePath), { recursive: true });
    const tmp = `${filePath}.${process.pid}.tmp`;
    await fs.writeFile(tmp, JSON.stringify(next, null, 2), "utf8");
    await fs.rename(tmp, filePath);
  }

  return createSnapshotStore("file", readSnapshot, writeSnapshot, (fn) =>
    withFileLock(filePath, fn),
  );
}

// ---------------------------------------------------------------------------
// Postgres durable adapter (CREATE TABLE IF NOT EXISTS, no schema.prisma edit)
// ---------------------------------------------------------------------------

let pgTablesReady: Promise<void> | null = null;

async function ensurePgTables(): Promise<void> {
  if (!pgTablesReady) {
    pgTablesReady = (async () => {
      await db.$executeRawUnsafe(`
        CREATE TABLE IF NOT EXISTS gse_referral_links (
          code TEXT PRIMARY KEY,
          canonical_email TEXT UNIQUE NOT NULL,
          raw_email TEXT NOT NULL,
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
      `);
      await db.$executeRawUnsafe(`
        CREATE TABLE IF NOT EXISTS gse_referral_events (
          id TEXT PRIMARY KEY,
          referrer_code TEXT NOT NULL,
          referee_canonical_email TEXT NOT NULL,
          referee_raw_email TEXT NOT NULL,
          status TEXT NOT NULL DEFAULT 'PENDING',
          created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
          verified_at TIMESTAMPTZ,
          verification_token_hash TEXT,
          verification_token_expires_at TIMESTAMPTZ,
          UNIQUE (referrer_code, referee_canonical_email)
        )
      `);
      await db.$executeRawUnsafe(`
        ALTER TABLE gse_referral_events
          ADD COLUMN IF NOT EXISTS verification_token_hash TEXT
      `);
      await db.$executeRawUnsafe(`
        ALTER TABLE gse_referral_events
          ADD COLUMN IF NOT EXISTS verification_token_expires_at TIMESTAMPTZ
      `);
      await db.$executeRawUnsafe(`
        CREATE TABLE IF NOT EXISTS gse_store_credit_mints (
          purchase_id TEXT NOT NULL,
          slate_key TEXT NOT NULL,
          pack_price_cents INTEGER NOT NULL,
          net_units DOUBLE PRECISION NOT NULL,
          credit_back_cents INTEGER NOT NULL,
          upgrade_credit_cents INTEGER NOT NULL,
          choice TEXT NOT NULL,
          granted_cents INTEGER NOT NULL,
          minted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
          PRIMARY KEY (purchase_id, slate_key)
        )
      `);
    })().catch((err) => {
      pgTablesReady = null;
      throw err;
    });
  }
  await pgTablesReady;
}

interface PgLinkRow {
  code: string;
  canonical_email: string;
  raw_email: string;
  created_at: Date | string;
}

interface PgEventRow {
  id: string;
  referrer_code: string;
  referee_canonical_email: string;
  referee_raw_email: string;
  status: string;
  created_at: Date | string;
  verified_at: Date | string | null;
  verification_token_hash?: string | null;
  verification_token_expires_at?: Date | string | null;
}

interface PgMintRow {
  purchase_id: string;
  slate_key: string;
  pack_price_cents: number;
  net_units: number;
  credit_back_cents: number;
  upgrade_credit_cents: number;
  choice: string;
  granted_cents: number;
  minted_at: Date | string;
}

function mapPgLink(r: PgLinkRow): ReferralLinkRecord {
  return {
    code: r.code,
    canonicalEmail: r.canonical_email,
    rawEmail: r.raw_email,
    createdAt: r.created_at instanceof Date ? r.created_at.toISOString() : String(r.created_at),
  };
}

function mapPgEvent(r: PgEventRow): ReferralEventRecord {
  return {
    id: r.id,
    referrerCode: r.referrer_code,
    refereeCanonicalEmail: r.referee_canonical_email,
    refereeRawEmail: r.referee_raw_email,
    status: r.status === "VERIFIED" ? "VERIFIED" : "PENDING",
    createdAt: r.created_at instanceof Date ? r.created_at.toISOString() : String(r.created_at),
    verifiedAt:
      r.verified_at === null
        ? null
        : r.verified_at instanceof Date
          ? r.verified_at.toISOString()
          : String(r.verified_at),
    verificationTokenHash: r.verification_token_hash ?? null,
    verificationTokenExpiresAt:
      r.verification_token_expires_at == null
        ? null
        : r.verification_token_expires_at instanceof Date
          ? r.verification_token_expires_at.toISOString()
          : String(r.verification_token_expires_at),
  };
}

function mapPgMint(r: PgMintRow): StoreCreditMintRecord {
  return {
    purchaseId: r.purchase_id,
    slateKey: r.slate_key,
    packPriceCents: Number(r.pack_price_cents),
    netUnits: Number(r.net_units),
    creditBackCents: Number(r.credit_back_cents),
    upgradeCreditCents: Number(r.upgrade_credit_cents),
    choice: r.choice === "upgrade-credit" ? "upgrade-credit" : "store-credit",
    grantedCents: Number(r.granted_cents),
    mintedAt: r.minted_at instanceof Date ? r.minted_at.toISOString() : String(r.minted_at),
  };
}

export function createPgRewardsStore(): RewardsStore {
  return {
    backend: "postgres",

    async getMint(purchaseId: string, slateKey: string): Promise<StoreCreditMintRecord | null> {
      await ensurePgTables();
      const rows = (await db.$queryRawUnsafe(
        `SELECT purchase_id, slate_key, pack_price_cents, net_units, credit_back_cents,
                upgrade_credit_cents, choice, granted_cents, minted_at
           FROM gse_store_credit_mints
          WHERE purchase_id = $1 AND slate_key = $2
          LIMIT 1`,
        purchaseId,
        slateKey,
      )) as PgMintRow[];
      return rows.length > 0 ? mapPgMint(rows[0]!) : null;
    },

    async putMint(record: StoreCreditMintRecord): Promise<void> {
      await ensurePgTables();
      await db.$executeRawUnsafe(
        `INSERT INTO gse_store_credit_mints
           (purchase_id, slate_key, pack_price_cents, net_units, credit_back_cents,
            upgrade_credit_cents, choice, granted_cents, minted_at)
         VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9::timestamptz)
         ON CONFLICT (purchase_id, slate_key) DO NOTHING`,
        record.purchaseId,
        record.slateKey,
        record.packPriceCents,
        record.netUnits,
        record.creditBackCents,
        record.upgradeCreditCents,
        record.choice,
        record.grantedCents,
        record.mintedAt,
      );
    },

    async registerReferrer(input) {
      await ensurePgTables();
      const code = (input.code ?? deriveReferralCode(input.canonicalEmail)).toUpperCase();
      const createdAt = input.nowIso ?? new Date().toISOString();
      await db.$executeRawUnsafe(
        `INSERT INTO gse_referral_links (code, canonical_email, raw_email, created_at)
         VALUES ($1, $2, $3, $4::timestamptz)
         ON CONFLICT (canonical_email) DO NOTHING`,
        code,
        input.canonicalEmail,
        input.rawEmail,
        createdAt,
      );
      const rows = (await db.$queryRawUnsafe(
        `SELECT code, canonical_email, raw_email, created_at
           FROM gse_referral_links
          WHERE canonical_email = $1
          LIMIT 1`,
        input.canonicalEmail,
      )) as PgLinkRow[];
      const link = mapPgLink(rows[0]!);
      return { link, created: link.createdAt === createdAt && link.code === code };
    },

    async getReferrerByCode(code: string): Promise<ReferralLinkRecord | null> {
      await ensurePgTables();
      const rows = (await db.$queryRawUnsafe(
        `SELECT code, canonical_email, raw_email, created_at
           FROM gse_referral_links
          WHERE code = $1
          LIMIT 1`,
        code.trim().toUpperCase(),
      )) as PgLinkRow[];
      return rows.length > 0 ? mapPgLink(rows[0]!) : null;
    },

    async getReferrerByEmail(canonicalEmail: string): Promise<ReferralLinkRecord | null> {
      await ensurePgTables();
      const rows = (await db.$queryRawUnsafe(
        `SELECT code, canonical_email, raw_email, created_at
           FROM gse_referral_links
          WHERE canonical_email = $1
          LIMIT 1`,
        canonicalEmail.trim().toLowerCase(),
      )) as PgLinkRow[];
      return rows.length > 0 ? mapPgLink(rows[0]!) : null;
    },

    async recordInvite(input): Promise<RecordInviteResult> {
      await ensurePgTables();
      const code = input.referrerCode.trim().toUpperCase();
      const existingRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at
           FROM gse_referral_events
          WHERE referrer_code = $1 AND referee_canonical_email = $2
          LIMIT 1`,
        code,
        input.refereeCanonicalEmail,
      )) as PgEventRow[];
      if (existingRows.length > 0) {
        return {
          event: mapPgEvent(existingRows[0]!),
          duplicate: true,
          alreadyVerifiedElsewhere: false,
        };
      }

      const verifiedRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at
           FROM gse_referral_events
          WHERE referee_canonical_email = $1 AND status = 'VERIFIED'
          LIMIT 1`,
        input.refereeCanonicalEmail,
      )) as PgEventRow[];
      if (verifiedRows.length > 0) {
        return {
          event: mapPgEvent(verifiedRows[0]!),
          duplicate: true,
          alreadyVerifiedElsewhere: true,
        };
      }

      const id = referralEventId(code, input.refereeCanonicalEmail);
      const nowIso = input.nowIso ?? new Date().toISOString();
      await db.$executeRawUnsafe(
        `INSERT INTO gse_referral_events
           (id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at,
            verification_token_hash, verification_token_expires_at)
         VALUES ($1, $2, $3, $4, 'PENDING', $5::timestamptz, $6, $7::timestamptz)
         ON CONFLICT (referrer_code, referee_canonical_email) DO NOTHING`,
        id,
        code,
        input.refereeCanonicalEmail,
        input.refereeRawEmail,
        nowIso,
        input.verificationTokenHash ?? null,
        input.verificationTokenExpiresAt ?? null,
      );
      const afterRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at,
                verification_token_hash, verification_token_expires_at
           FROM gse_referral_events
          WHERE referrer_code = $1 AND referee_canonical_email = $2
          LIMIT 1`,
        code,
        input.refereeCanonicalEmail,
      )) as PgEventRow[];
      return {
        event: mapPgEvent(afterRows[0]!),
        duplicate: false,
        alreadyVerifiedElsewhere: false,
      };
    },

    async verifyReferral(input): Promise<VerifyReferralResult> {
      await ensurePgTables();
      const code = input.referrerCode.trim().toUpperCase();
      const nowIso = input.nowIso ?? new Date().toISOString();

      const verifiedRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at
           FROM gse_referral_events
          WHERE referee_canonical_email = $1 AND status = 'VERIFIED'
          LIMIT 1`,
        input.refereeCanonicalEmail,
      )) as PgEventRow[];
      if (verifiedRows.length > 0) {
        return {
          verified: false,
          alreadyVerified: true,
          event: mapPgEvent(verifiedRows[0]!),
        };
      }

      const id = referralEventId(code, input.refereeCanonicalEmail);
      await db.$executeRawUnsafe(
        `INSERT INTO gse_referral_events
           (id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at)
         VALUES ($1, $2, $3, $4, 'VERIFIED', $5::timestamptz, $5::timestamptz)
         ON CONFLICT (referrer_code, referee_canonical_email)
         DO UPDATE SET status = 'VERIFIED', verified_at = EXCLUDED.verified_at`,
        id,
        code,
        input.refereeCanonicalEmail,
        input.refereeCanonicalEmail,
        nowIso,
      );
      const updatedRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at
           FROM gse_referral_events
          WHERE referrer_code = $1 AND referee_canonical_email = $2
          LIMIT 1`,
        code,
        input.refereeCanonicalEmail,
      )) as PgEventRow[];
      return {
        verified: true,
        alreadyVerified: false,
        event: updatedRows.length > 0 ? mapPgEvent(updatedRows[0]!) : null,
      };
    },

    async getLadderSummary(referrerCode: string): Promise<ReferralLadderSummary | null> {
      await ensurePgTables();
      const code = referrerCode.trim().toUpperCase();
      const links = (await db.$queryRawUnsafe(
        `SELECT code, canonical_email, raw_email, created_at
           FROM gse_referral_links
          WHERE code = $1
          LIMIT 1`,
        code,
      )) as PgLinkRow[];
      if (links.length === 0) return null;

      const eventRows = (await db.$queryRawUnsafe(
        `SELECT id, referrer_code, referee_canonical_email, referee_raw_email, status, created_at, verified_at
           FROM gse_referral_events
          WHERE referrer_code = $1
          ORDER BY created_at ASC`,
        code,
      )) as PgEventRow[];
      return buildLadderSummary(code, eventRows.map(mapPgEvent));
    },
  };
}

export function selectRewardsStore(): RewardsStore {
  const mode = resolveRewardsStorageMode();
  if (mode === "postgres") return createPgRewardsStore();
  if (mode === "file") return createFileRewardsStore();
  return {
    backend: "unavailable",
    async getMint() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async putMint() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async registerReferrer() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async getReferrerByCode() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async getReferrerByEmail() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async recordInvite() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async verifyReferral() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
    async getLadderSummary() {
      throw new Error("Rewards storage unavailable on Vercel without DATABASE_URL.");
    },
  };
}
