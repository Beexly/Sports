// @vitest-environment node
import { describe, it, expect, vi, beforeEach } from "vitest";

const { mockFindUnique, mockIsStubMode } = vi.hoisted(() => ({
  mockFindUnique: vi.fn(),
  mockIsStubMode: vi.fn(() => false),
}));

vi.mock("@sports/db", () => ({
  db: {
    nbaSealedSlatePacket: {
      findUnique: mockFindUnique,
    },
  },
  isStubMode: () => mockIsStubMode(),
}));

import {
  SALTED_MERKLE_SCHEMA_V2,
  buildPublicSaltedCommitment,
  canonicalizePickPayload,
  computeMerkleRoot,
  computeSaltedLeafHash,
  verifySaltedMerkleCommitment,
} from "../salted-merkle";
import { loadVerifiedMemberSniperCardAsync } from "../member-sniper-card-server";

const GOLDEN_PLAYS = [
  {
    pickId: "golden_pick_1",
    gameId: "2026_13_DAL_SEA",
    matchup: "DAL @ SEA",
    market: "RUSH_YDS",
    selection: "Javonte Williams UNDER 59.5",
    line: 59.5,
    american_odds: -110,
    grade: "A+",
    confidence: 63,
    units: "0.75u",
    kickoff_utc: "2026-12-08T01:15Z",
  },
  {
    pickId: "golden_pick_2",
    gameId: "2026_13_BUF_NE",
    matchup: "BUF @ NE",
    market: "TOTAL",
    selection: "Total OVER 44.5",
    lockLine: 44.5,
    lockPrice: 100,
    grade: "STRONG_PLAY",
    confidence: 61,
    units: "0.5u",
    kickoffUtc: "2026-12-06T21:25Z",
  },
] as const;

const GOLDEN_SALTS: Record<string, string> = {
  golden_pick_1: "0123456789abcdef0123456789abcdef",
  golden_pick_2: "fedcba9876543210fedcba9876543210",
};

const GOLDEN_LEAF_0 = "01238210c18db833805c6a48c3e85c6e26de0dd69b0c9db4659e06b31545a6a4";
const GOLDEN_LEAF_1 = "4be13f7aecf6c3f7e575b6b1d57d70fb6f714cfa85a18877a9db83189b017d43";
const GOLDEN_ROOT = "54deb8300909f5b8a95d1a9830c5413b079a2db59487d500feac67c4687d3c72";

describe("salted-merkle v2 cross-language parity & Neon member delivery", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockIsStubMode.mockReturnValue(false);
  });

  it("produces byte-identical canonical payloads, leaf_v2 hashes, and Merkle root vs Python", () => {
    const c0 = canonicalizePickPayload(GOLDEN_PLAYS[0]);
    const c1 = canonicalizePickPayload(GOLDEN_PLAYS[1]);
    expect(c0).toBe(
      "2026_13_DAL_SEA|RUSH_YDS|Javonte Williams UNDER 59.5|59.5|-110|A+|2026-12-08T01:15Z",
    );
    expect(c1).toBe("2026_13_BUF_NE|TOTAL|Total OVER 44.5|44.5|100|STRONG_PLAY|2026-12-06T21:25Z");

    expect(computeSaltedLeafHash("golden_pick_1", GOLDEN_SALTS["golden_pick_1"]!, c0)).toBe(
      GOLDEN_LEAF_0,
    );
    expect(computeSaltedLeafHash("golden_pick_2", GOLDEN_SALTS["golden_pick_2"]!, c1)).toBe(
      GOLDEN_LEAF_1,
    );
    expect(computeMerkleRoot([GOLDEN_LEAF_0, GOLDEN_LEAF_1])).toBe(GOLDEN_ROOT);

    const commitment = buildPublicSaltedCommitment({
      plays: GOLDEN_PLAYS as unknown as Record<string, unknown>[],
      salts: GOLDEN_SALTS,
      frozenAtUtc: "2026-12-06T16:51:09Z",
      slateKey: "golden_slate",
    });
    expect(commitment.schema).toBe(SALTED_MERKLE_SCHEMA_V2);
    expect(commitment.merkle_root).toBe(GOLDEN_ROOT);
    expect(
      verifySaltedMerkleCommitment(
        commitment,
        GOLDEN_PLAYS as unknown as Record<string, unknown>[],
        GOLDEN_SALTS,
      ).valid,
    ).toBe(true);

    const serialized = JSON.stringify(commitment);
    expect(serialized).not.toContain("Javonte Williams");
    expect(serialized).not.toContain("Total OVER 44.5");
    expect(serialized).not.toContain(GOLDEN_SALTS["golden_pick_1"]);
    expect(serialized).not.toContain("canonicalPayload");
  });

  it("rejects short salt and tampered play payloads", () => {
    expect(() =>
      computeSaltedLeafHash("golden_pick_1", "deadbeef", canonicalizePickPayload(GOLDEN_PLAYS[0])),
    ).toThrow(/32/);

    const commitment = buildPublicSaltedCommitment({
      plays: GOLDEN_PLAYS as unknown as Record<string, unknown>[],
      salts: GOLDEN_SALTS,
      frozenAtUtc: "2026-12-06T16:51:09Z",
      slateKey: "golden_slate",
    });
    const tampered = [{ ...GOLDEN_PLAYS[0], line: 60.5 }, GOLDEN_PLAYS[1]] as unknown as Record<
      string,
      unknown
    >[];
    const verdict = verifySaltedMerkleCommitment(commitment, tampered, GOLDEN_SALTS);
    expect(verdict.valid).toBe(false);
    expect(verdict.reason).toContain("LEAF_HASH_MISMATCH");
  });

  it("loadVerifiedMemberSniperCardAsync fails closed when locked, serves verified Neon v2 packet, and blocks tampered Neon packets", async () => {
    const locked = await loadVerifiedMemberSniperCardAsync(false);
    expect(locked.unlocked).toBe(false);
    expect(locked.sniperPlays).toEqual([]);
    expect(mockFindUnique).not.toHaveBeenCalled();

    const commitment = buildPublicSaltedCommitment({
      plays: GOLDEN_PLAYS as unknown as Record<string, unknown>[],
      salts: GOLDEN_SALTS,
      frozenAtUtc: "2026-12-06T16:51:09Z",
      slateKey: "golden_slate",
    });

    mockFindUnique.mockResolvedValueOnce({
      id: "member_sniper_card_v1_latest",
      payloadJson: {
        schema: "gse.member_sniper_neon_packet.v2",
        slate_key: "golden_slate",
        season: 2026,
        week: 13,
        sniper_card: GOLDEN_PLAYS,
        sgp_constructions: [],
        cross_game_parlays: [],
        salts: GOLDEN_SALTS,
        commitment,
      },
    });

    const delivered = await loadVerifiedMemberSniperCardAsync(true, {
      now: new Date("2026-12-07T14:00:00Z"),
    });
    expect(delivered.unlocked).toBe(true);
    expect(delivered.slateKey).toBe("golden_slate");
    expect(delivered.merkleRoot).toBe(GOLDEN_ROOT);
    expect(delivered.sniperPlays).toHaveLength(2);
    expect(delivered.sniperPlays[0]!.confidence).toBe("63/100");

    // Tampered Neon payload MUST fail closed (never deliver tampered plays or fall back silently)
    mockFindUnique.mockResolvedValueOnce({
      id: "member_sniper_card_v1_latest",
      payloadJson: {
        schema: "gse.member_sniper_neon_packet.v2",
        slate_key: "golden_slate",
        sniper_card: [{ ...GOLDEN_PLAYS[0], selection: "Tampered Player OVER 99.5" }, GOLDEN_PLAYS[1]],
        salts: GOLDEN_SALTS,
        commitment,
      },
    });

    const rejected = await loadVerifiedMemberSniperCardAsync(true, {
      now: new Date("2026-12-07T14:00:00Z"),
    });
    expect(rejected.unlocked).toBe(false);
    expect(rejected.sniperPlays).toEqual([]);
    expect(rejected.merkleRoot).toBeNull();

    // Neon sleep window (10:00 UTC / 04:00 CT) skips Neon query and cleanly falls back to local file verification
    const duringSleep = await loadVerifiedMemberSniperCardAsync(true, {
      now: new Date("2026-12-07T10:00:00Z"),
    });
    expect(mockFindUnique).toHaveBeenCalledTimes(2);
    expect(duringSleep.unlocked).toBe(true);
  });

  it("property invariant: randomized multi-leaf commitments are deterministic and detect any single-leaf line or selection tamper", () => {
    for (let trial = 0; trial < 25; trial += 1) {
      const leafCount = (trial % 7) + 1;
      const plays: Record<string, unknown>[] = [];
      const salts: Record<string, string> = {};
      for (let i = 0; i < leafCount; i += 1) {
        const pickId = `rnd_${trial}_${i}`;
        salts[pickId] = `${String(trial).padStart(4, "0")}${String(i).padStart(4, "0")}`.repeat(4);
        plays.push({
          pickId,
          gameId: `2026_13_G_${trial}_${i}`,
          market: i % 2 === 0 ? "SPREAD" : "TOTAL",
          selection: i % 2 === 0 ? "SEA -6.5" : "OVER 49.5",
          line: 10.5 + trial + i * 0.5,
          american_odds: -110,
          grade: "A",
          kickoff_utc: "2026-12-08T01:15Z",
        });
      }
      const c1 = buildPublicSaltedCommitment({
        plays,
        salts,
        frozenAtUtc: "2026-12-06T16:00:00Z",
        slateKey: `prop_${trial}`,
      });
      const c2 = buildPublicSaltedCommitment({
        plays,
        salts,
        frozenAtUtc: "2026-12-06T16:00:00Z",
        slateKey: `prop_${trial}`,
      });
      expect(c1.merkle_root).toBe(c2.merkle_root);
      expect(verifySaltedMerkleCommitment(c1, plays, salts).valid).toBe(true);

      const targetIdx = trial % leafCount;
      const tampered = plays.map((p, idx) =>
        idx === targetIdx ? { ...p, line: Number(p["line"]) + 0.5 } : p,
      );
      const tamperedVerdict = verifySaltedMerkleCommitment(c1, tampered, salts);
      expect(tamperedVerdict.valid).toBe(false);
      expect(tamperedVerdict.reason).toContain("LEAF_HASH_MISMATCH");
    }
  });
});
