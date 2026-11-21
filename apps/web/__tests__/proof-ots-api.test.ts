import { describe, expect, it } from "vitest";
import { NextRequest } from "next/server";
import {
  HEADER_MAGIC,
  deserializeDetached,
  isBitcoinAttested,
} from "@sports/prediction-engine";
import { GET } from "@/app/api/proof/ots/[digestHex]/route";

const VALID_DIGEST = "d6b1e5a03a7b0d38fc9d4bce23a3d3bd7e0e33ad9c3ec25b5f0ba8c1c243c1f1";

describe("GET /api/proof/ots/[digestHex]", () => {
  it("returns 400 when digestHex is not a valid 64-char SHA-256 hex string", async () => {
    const req = new NextRequest("https://www.galaxysportsedge.com/api/proof/ots/not-a-digest");
    const res = await GET(req, { params: { digestHex: "not-a-digest" } });
    expect(res.status).toBe(400);
    const body = (await res.json()) as { error: string };
    expect(body.error).toMatch(/64-character/);
  });

  it("returns raw OpenTimestamps .ots bytes with valid HEADER_MAGIC by default", async () => {
    const req = new NextRequest(`https://www.galaxysportsedge.com/api/proof/ots/${VALID_DIGEST}`);
    const res = await GET(req, { params: { digestHex: VALID_DIGEST } });
    expect(res.status).toBe(200);
    expect(res.headers.get("content-type")).toBe("application/vnd.opentimestamps.ots");
    const bytes = new Uint8Array(await res.arrayBuffer());
    expect([...bytes.slice(0, HEADER_MAGIC.length)]).toEqual([...HEADER_MAGIC]);
    const parsed = deserializeDetached(bytes);
    expect(parsed.digestHex).toBe(VALID_DIGEST);
    expect(isBitcoinAttested(parsed)).toBe(false);
  });

  it("returns honest calendar-pending metadata when format=json", async () => {
    const req = new NextRequest(
      `https://www.galaxysportsedge.com/api/proof/ots/${VALID_DIGEST.toUpperCase()}?format=json`,
    );
    const res = await GET(req, { params: { digestHex: VALID_DIGEST.toUpperCase() } });
    expect(res.status).toBe(200);
    const body = (await res.json()) as {
      digestHex: string;
      status: string;
      bitcoinAttested: boolean;
      bitcoinBlocks: number[];
      pendingCalendars: string[];
      otsBase64: string;
    };
    expect(body.digestHex).toBe(VALID_DIGEST);
    expect(body.status).toBe("calendar-pending");
    expect(body.bitcoinAttested).toBe(false);
    expect(body.bitcoinBlocks).toEqual([]);
    expect(body.pendingCalendars.length).toBeGreaterThanOrEqual(3);
    const roundTrip = deserializeDetached(Uint8Array.from(Buffer.from(body.otsBase64, "base64")));
    expect(roundTrip.digestHex).toBe(VALID_DIGEST);
  });
});
