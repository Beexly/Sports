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

function resolveRepoRoot(): string {
  const candidates = [process.cwd(), path.resolve(process.cwd(), "..", "..")];
  for (const cand of candidates) {
    if (fs.existsSync(path.join(cand, "data", "published", "active_member_delivery_manifest.json"))) {
      return cand;
    }
  }
  return process.cwd();
}

function loadActiveManifestAndSelections(): {
  manifestRaw: string;
  manifest: Record<string, unknown>;
  expectedSelections: string[];
} {
  const root = resolveRepoRoot();
  const manifestPath = path.join(root, "data", "published", "active_member_delivery_manifest.json");
  const manifestRaw = fs.readFileSync(manifestPath, "utf-8");
  const manifest = JSON.parse(manifestRaw) as Record<string, unknown>;
  const cardRel = String(manifest.calibrated_card_relpath ?? "");
  const cardPath = path.join(root, ...cardRel.split("/"));
  const card = JSON.parse(fs.readFileSync(cardPath, "utf-8")) as {
    sniper_card?: Array<{ selection?: string }>;
  };
  const expectedSelections = (card.sniper_card ?? [])
    .map((item) => String(item.selection ?? "").trim())
    .filter((sel) => sel.length > 0 && !/tee\s+higgins/i.test(sel));
  return { manifestRaw, manifest, expectedSelections };
}

describe("member-sniper-card-server - fail-closed active Week 12 Sunday delivery", () => {
  it("resolves via selection-free active_member_delivery_manifest.json with zero leaked picks", () => {
    const { manifestRaw, manifest, expectedSelections } = loadActiveManifestAndSelections();
    expect(expectedSelections.length).toBeGreaterThanOrEqual(1);
    for (const sel of expectedSelections) {
      expect(manifestRaw).not.toContain(sel);
    }
    expect(manifest.schema).toBe("gse.member_delivery_manifest.v1");
    expect(manifest.expected_merkle_root).toMatch(/^[0-9a-f]{64}$/);
    expect(Array.isArray(manifest.committed_pick_ids)).toBe(true);
    expect((manifest.committed_pick_ids as string[]).length).toBe(expectedSelections.length);
  });

  it("returns zero plays, empty parlays/props, and zero leaked selections when unlocked is false", () => {
    const { expectedSelections } = loadActiveManifestAndSelections();
    const res = loadVerifiedMemberSniperCard(false);
    expect(res.unlocked).toBe(false);
    expect(res.sniperCard).toEqual([]);
    expect(res.sniperPlays).toEqual([]);
    expect(res.sgpConstructions).toEqual([]);
    expect(res.crossGameParlays).toEqual([]);
    expect(res.props360Summary).toBeNull();
    expect(res.merkleRoot).toBeNull();
    const serialized = JSON.stringify(res);
    for (const sel of expectedSelections) {
      expect(serialized).not.toContain(sel);
    }
  });

  it("delivers verified active Week 12 sniper plays and 360 props summary when unlocked is true", () => {
    const { expectedSelections } = loadActiveManifestAndSelections();
    const res = loadVerifiedMemberSniperCard(true);
    expect(res.unlocked).toBe(true);
    expect(res.sniperPlays.length).toBe(expectedSelections.length);
    expect(res.sniperPlays.length).toBeGreaterThanOrEqual(1);
    expect(res.sniperPlays.length).toBeLessThanOrEqual(8);
    expect(res.sniperCard.length).toBe(res.sniperPlays.length);
    expect(res.merkleRoot).toMatch(/^[0-9a-f]{64}$/);
    expect(Array.isArray(res.sgpConstructions)).toBe(true);
    expect(Array.isArray(res.crossGameParlays)).toBe(true);
    expect(res.props360Summary).not.toBeNull();
    expect(res.props360Summary!.totalProjections).toBeGreaterThan(0);

    const selections = res.sniperPlays.map((p) => p.selection);
    for (const sel of expectedSelections) {
      expect(selections).toContain(sel);
    }

    for (const play of res.sniperPlays) {
      expect(play.confidence).toMatch(/^\d{1,2}\/100$/);
      expect(JSON.stringify(play)).not.toContain("%");
      expect(play.selection).not.toMatch(/tee\s+higgins/i);
    }
    expect(JSON.stringify(res.props360Summary)).not.toContain("%");
    expect(JSON.stringify(res.props360Summary)).not.toMatch(/tee\s+higgins/i);
  });

  it("GET /api/packages/unlock fails closed (401, no leak) without payment proof", async () => {
    const { expectedSelections } = loadActiveManifestAndSelections();
    const res = await unlockGet(
      new Request("http://localhost/api/packages/unlock?package=sunday-full-slate-pack"),
    );
    expect(res.status).toBe(401);
    const bodyText = await res.text();
    for (const sel of expectedSelections) {
      expect(bodyText).not.toContain(sel);
    }
  });

  it("GET /api/packages/unlock returns unlocked memberSlate and Week 12 Sunday/MNF writeups for verified purchase", async () => {
    // Week 13 slate rollout moved default `now` past Week 12; pin Date for Week 12 Sunday/MNF unlock assertions.
    vi.useFakeTimers({ now: new Date("2026-11-29T16:30:00Z"), toFake: ["Date"] });
    try {
      const { expectedSelections } = loadActiveManifestAndSelections();
      const res = await unlockGet(
        new Request(
          "http://localhost/api/packages/unlock?package=sunday-full-slate-pack&session_id=cs_test_mock_sunday",
        ),
      );
      expect(res.status).toBe(200);
      const data = await res.json();
      expect(data.unlocked).toBe(true);
      expect(data.memberSlate?.unlocked).toBe(true);
      expect(data.memberSlate?.sniperPlays?.length).toBe(expectedSelections.length);
      expect(data.writeups?.length).toBe(11);
      const noCin = data.writeups.find((w: { gameId: string }) => w.gameId === "2026_12_NO_CIN");
      expect(noCin).toBeDefined();
      expect(JSON.stringify(noCin)).toMatch(/Tee Higgins.*OUT/i);
    } finally {
      vi.useRealTimers();
    }
  });
});
