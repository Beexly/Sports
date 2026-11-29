// @vitest-environment node
import { describe, it, expect, vi } from "vitest";
import fs from "node:fs";
import path from "node:path";

vi.hoisted(() => {
  if (process.env.FORCE_REAL_PRISMA !== "true") {
    process.env.DATABASE_URL = "stub";
  }
});

import { loadVerifiedMemberSniperCard } from "../member-sniper-card-server";
import { GET as unlockGet } from "@/app/api/packages/unlock/route";

describe("member-sniper-card-server — fail-closed active Week 12 Sunday delivery", () => {
  const ACTIVE_SUNDAY_SELECTIONS = [
    "Under 41.5",
    "CIN -9.5",
    "CLE -6.0",
    "CAR +3.0",
    "Over 41.5",
    "Under 39.5",
  ];

  it("resolves via selection-free active_member_delivery_manifest.json with zero leaked picks", () => {
    const manifestCandidates = [
      path.resolve(process.cwd(), "data", "published", "active_member_delivery_manifest.json"),
      path.resolve(process.cwd(), "..", "..", "data", "published", "active_member_delivery_manifest.json"),
    ];
    const manifestPath = manifestCandidates.find((p) => fs.existsSync(p));
    expect(manifestPath).toBeDefined();
    const raw = fs.readFileSync(manifestPath!, "utf-8");
    for (const sel of ACTIVE_SUNDAY_SELECTIONS) {
      expect(raw).not.toContain(sel);
    }
    const manifest = JSON.parse(raw);
    expect(manifest.schema).toBe("gse.member_delivery_manifest.v1");
    expect(manifest.expected_merkle_root).toMatch(/^[0-9a-f]{64}$/);
    expect(Array.isArray(manifest.committed_pick_ids)).toBe(true);
    expect(manifest.committed_pick_ids.length).toBeGreaterThanOrEqual(1);
  });

  it("returns zero plays and zero leaked selections when unlocked is false", () => {
    const res = loadVerifiedMemberSniperCard(false);
    expect(res.unlocked).toBe(false);
    expect(res.sniperCard).toEqual([]);
    expect(res.sniperPlays).toEqual([]);
    expect(res.merkleRoot).toBeNull();
    const serialized = JSON.stringify(res);
    for (const sel of ACTIVE_SUNDAY_SELECTIONS) {
      expect(serialized).not.toContain(sel);
    }
  });

  it("delivers verified active Week 12 sniper plays when unlocked is true", () => {
    const res = loadVerifiedMemberSniperCard(true);
    expect(res.unlocked).toBe(true);
    expect(res.sniperPlays.length).toBe(6);
    expect(res.sniperCard.length).toBe(res.sniperPlays.length);
    expect(res.merkleRoot).toMatch(/^[0-9a-f]{64}$/);

    const selections = res.sniperPlays.map((p) => p.selection);
    for (const sel of ACTIVE_SUNDAY_SELECTIONS) {
      expect(selections).toContain(sel);
    }

    for (const play of res.sniperPlays) {
      expect(play.confidence).toMatch(/^\d{1,2}\/100$/);
      expect(JSON.stringify(play)).not.toContain("%");
    }
  });

  it("GET /api/packages/unlock fails closed (401, no leak) without payment proof", async () => {
    const res = await unlockGet(
      new Request("http://localhost/api/packages/unlock?package=sunday-full-slate-pack"),
    );
    expect(res.status).toBe(401);
    const bodyText = await res.text();
    for (const sel of ACTIVE_SUNDAY_SELECTIONS) {
      expect(bodyText).not.toContain(sel);
    }
  });

  it("GET /api/packages/unlock returns unlocked memberSlate for verified purchase", async () => {
    const res = await unlockGet(
      new Request(
        "http://localhost/api/packages/unlock?package=sunday-full-slate-pack&session_id=cs_test_mock_sunday",
      ),
    );
    expect(res.status).toBe(200);
    const data = await res.json();
    expect(data.unlocked).toBe(true);
    expect(data.memberSlate?.unlocked).toBe(true);
    expect(data.memberSlate?.sniperPlays?.length).toBe(6);
  });
});
