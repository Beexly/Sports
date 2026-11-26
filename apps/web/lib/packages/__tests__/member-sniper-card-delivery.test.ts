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

describe("member-sniper-card-server — fail-closed Thanksgiving delivery", () => {
  it("resolves via selection-free active_member_delivery_manifest.json with zero leaked picks", () => {
    const manifestCandidates = [
      path.resolve(process.cwd(), "data", "published", "active_member_delivery_manifest.json"),
      path.resolve(process.cwd(), "..", "..", "data", "published", "active_member_delivery_manifest.json"),
    ];
    const manifestPath = manifestCandidates.find((p) => fs.existsSync(p));
    expect(manifestPath).toBeDefined();
    const raw = fs.readFileSync(manifestPath!, "utf-8");
    expect(raw).not.toContain("CHI -1.5");
    expect(raw).not.toContain("PHI +8.5");
    const manifest = JSON.parse(raw);
    expect(manifest.schema).toBe("gse.member_delivery_manifest.v1");
    expect(manifest.expected_merkle_root).toMatch(/^efc819cd/);
  });

  it("returns zero plays and zero leaked selections when unlocked is false", () => {
    const res = loadVerifiedMemberSniperCard(false);
    expect(res.unlocked).toBe(false);
    expect(res.sniperCard).toEqual([]);
    expect(res.sniperPlays).toEqual([]);
    expect(res.merkleRoot).toBeNull();
    const serialized = JSON.stringify(res);
    expect(serialized).not.toContain("CHI -1.5");
    expect(serialized).not.toContain("PHI +8.5");
  });

  it("delivers the 2 verified Thanksgiving sniper plays when unlocked is true", () => {
    const res = loadVerifiedMemberSniperCard(true);
    expect(res.unlocked).toBe(true);
    expect(res.sniperPlays).toHaveLength(2);
    expect(res.sniperCard).toHaveLength(2);
    expect(res.merkleRoot).toMatch(/^efc819cd/);

    const selections = res.sniperPlays.map((p) => p.selection);
    expect(selections).toContain("CHI -1.5");
    expect(selections).toContain("PHI +8.5");

    for (const play of res.sniperPlays) {
      expect(play.confidence).toMatch(/^\d{1,2}\/100$/);
      expect(JSON.stringify(play)).not.toContain("%");
    }
  });

  it("GET /api/packages/unlock fails closed (401, no leak) without payment proof", async () => {
    const res = await unlockGet(
      new Request("http://localhost/api/packages/unlock?package=thanksgiving-5game-pack"),
    );
    expect(res.status).toBe(401);
    const bodyText = await res.text();
    expect(bodyText).not.toContain("CHI -1.5");
    expect(bodyText).not.toContain("PHI +8.5");
  });

  it("GET /api/packages/unlock returns unlocked memberSlate for verified purchase", async () => {
    const res = await unlockGet(
      new Request(
        "http://localhost/api/packages/unlock?package=thanksgiving-5game-pack&session_id=cs_test_mock_thanksgiving",
      ),
    );
    expect(res.status).toBe(200);
    const data = await res.json();
    expect(data.unlocked).toBe(true);
    expect(data.memberSlate?.unlocked).toBe(true);
    expect(data.memberSlate?.sniperPlays).toHaveLength(2);
  });
});
