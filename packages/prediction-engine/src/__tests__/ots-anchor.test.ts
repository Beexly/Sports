import { describe, expect, it } from "vitest";
import {
  HEADER_MAGIC,
  MAJOR_VERSION,
  TAG_SHA256,
  buildDetachedOts,
  bytesToHex,
  deserializeDetached,
  emptyNode,
  hexToBytes,
  isBitcoinAttested,
  otsStatus,
  serializeDetached,
  submitToCalendars,
} from "../ots-anchor.js";

const ROOT = "d6b1e5a03a7b0d38fc9d4bce23a3d3bd7e0e33ad9c3ec25b5f0ba8c1c243c1f1";

describe("ots-anchor", () => {
  it("leads with OpenTimestamps magic, major version 1, SHA-256 tag, and digest", () => {
    const ots = buildDetachedOts(ROOT, ["https://alice.btc.calendar.opentimestamps.org"]);
    expect([...ots.slice(0, HEADER_MAGIC.length)]).toEqual([...HEADER_MAGIC]);
    expect(ots[HEADER_MAGIC.length]).toBe(MAJOR_VERSION);
    expect(ots[HEADER_MAGIC.length + 1]).toBe(TAG_SHA256);
    expect(bytesToHex(ots.slice(HEADER_MAGIC.length + 2, HEADER_MAGIC.length + 34))).toBe(ROOT);
  });

  it("round-trips a single pending calendar as calendar-pending", () => {
    const ots = buildDetachedOts(ROOT, ["https://alice.btc.calendar.opentimestamps.org"]);
    const d = deserializeDetached(ots);
    expect(d.digestHex).toBe(ROOT);
    expect(otsStatus(d).pendingCalendars).toEqual([
      "https://alice.btc.calendar.opentimestamps.org",
    ]);
    expect(isBitcoinAttested(d)).toBe(false);
  });

  it("round-trips three pending calendars using 0xff continuation framing", () => {
    const ots = buildDetachedOts(ROOT);
    const d = deserializeDetached(ots);
    expect(otsStatus(d).pendingCalendars).toHaveLength(3);
    expect(serializeDetached(d)).toEqual(ots);
  });

  it("round-trips a Bitcoin block header attestation and sets isBitcoinAttested=true", () => {
    const node = emptyNode();
    node.attestations.push({ kind: "bitcoin", height: 905432 });
    const back = deserializeDetached(serializeDetached({ digestHex: ROOT, root: node }));
    expect(isBitcoinAttested(back)).toBe(true);
    expect(otsStatus(back).bitcoin).toEqual([905432]);
  });

  it("preserves varuint edge values (0, 127, 128, 300, 2^31)", () => {
    for (const height of [0, 127, 128, 300, 2 ** 31]) {
      const node = emptyNode();
      node.attestations.push({ kind: "bitcoin", height });
      const back = deserializeDetached(serializeDetached({ digestHex: ROOT, root: node }));
      expect(otsStatus(back).bitcoin).toEqual([height]);
    }
  });

  it("rejects non-32-byte or malformed hex digests", () => {
    expect(() => buildDetachedOts("abcd")).toThrow(/32 bytes/);
    expect(() => buildDetachedOts(ROOT.slice(0, 62))).toThrow(/32 bytes/);
    expect(() => buildDetachedOts("z".repeat(64))).toThrow(/bad hex/);
  });

  it("grafts append+sha256+pending calendar responses onto the root node", async () => {
    const leaf = emptyNode();
    leaf.attestations.push({
      kind: "pending",
      uri: "https://alice.btc.calendar.opentimestamps.org",
    });
    const sha = emptyNode();
    sha.ops.push({ op: { op: "sha256" }, child: leaf });
    const top = emptyNode();
    top.ops.push({ op: { op: "append", data: hexToBytes("00ff10ab") }, child: sha });
    const full = serializeDetached({ digestHex: ROOT, root: top });
    const calendarFragment = full.slice(HEADER_MAGIC.length + 2 + 32);

    const calls: Array<{ url: string; body: string }> = [];
    const { ots, ok, failed } = await submitToCalendars(
      ROOT,
      {
        fetchBinary: async (url, body) => {
          calls.push({ url, body: bytesToHex(body) });
          return calendarFragment;
        },
      },
      ["https://alice.btc.calendar.opentimestamps.org"],
    );

    expect(ok).toHaveLength(1);
    expect(failed).toHaveLength(0);
    expect(calls[0]!.url).toBe("https://alice.btc.calendar.opentimestamps.org/digest");
    expect(calls[0]!.body).toBe(ROOT);
    const decoded = deserializeDetached(ots);
    expect(decoded.root.ops).toHaveLength(1);
    expect(decoded.root.ops[0]!.op.op).toBe("append");
    expect(otsStatus(decoded).pendingCalendars).toHaveLength(1);
  });

  it("degrades honestly to pending marker when a calendar fails", async () => {
    const { ots, ok, failed } = await submitToCalendars(
      ROOT,
      {
        fetchBinary: async () => {
          throw new Error("ECONNRESET");
        },
      },
      ["https://bob.btc.calendar.opentimestamps.org"],
    );
    expect(ok).toHaveLength(0);
    expect(failed).toHaveLength(1);
    expect(failed[0]!.error).toContain("ECONNRESET");
    const decoded = deserializeDetached(ots);
    expect(otsStatus(decoded).pendingCalendars).toEqual([
      "https://bob.btc.calendar.opentimestamps.org",
    ]);
  });
});
