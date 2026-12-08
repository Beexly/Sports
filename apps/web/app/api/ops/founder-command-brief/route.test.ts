import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  auth: vi.fn(),
  isStubMode: vi.fn<() => boolean>(),
  findUnique: vi.fn(),
  findFirst: vi.fn(),
}));

vi.mock("@/lib/auth", () => ({
  auth: mocks.auth,
}));

vi.mock("@sports/db", () => ({
  db: {
    nbaSealedSlatePacket: {
      findUnique: mocks.findUnique,
      findFirst: mocks.findFirst,
    },
  },
  isStubMode: () => mocks.isStubMode(),
}));

import { GET } from "./route";
import { resetFounderCommandBriefCacheForTests } from "@/lib/ops/founder-command-brief";

describe("GET /api/ops/founder-command-brief", () => {
  const prevCronSecret = process.env["CRON_SECRET"];
  const prevSleepFlag = process.env["ENFORCE_NEON_SLEEP_IN_TESTS"];

  beforeEach(() => {
    vi.clearAllMocks();
    resetFounderCommandBriefCacheForTests();
    process.env["CRON_SECRET"] = "test-founder-cron-secret";
    delete process.env["ENFORCE_NEON_SLEEP_IN_TESTS"];
    mocks.isStubMode.mockReturnValue(false);
    mocks.auth.mockResolvedValue(null);
    mocks.findUnique.mockResolvedValue({
      payloadJson: {
        schema: "gse.founder_command_brief.v1",
        generatedAtUtc: "2026-12-08T01:00:00Z",
        actionSummary: "All 6 pipelines green.",
        heartbeats: [],
      },
      sealedAt: new Date("2026-12-08T01:00:00Z"),
    });
    mocks.findFirst.mockResolvedValue(null);
  });

  afterEach(() => {
    if (prevCronSecret === undefined) {
      delete process.env["CRON_SECRET"];
    } else {
      process.env["CRON_SECRET"] = prevCronSecret;
    }
    if (prevSleepFlag === undefined) {
      delete process.env["ENFORCE_NEON_SLEEP_IN_TESTS"];
    } else {
      process.env["ENFORCE_NEON_SLEEP_IN_TESTS"] = prevSleepFlag;
    }
    vi.useRealTimers();
    vi.restoreAllMocks();
  });

  it("fails closed with 401 when unauthenticated", async () => {
    const req = new Request("https://www.galaxysportsedge.com/api/ops/founder-command-brief");
    const res = await GET(req);
    expect(res.status).toBe(401);
    expect(res.headers.get("cache-control")).toBe("no-store");
    expect(await res.json()).toEqual({ ok: false, error: "unauthorized" });
  });

  it("fails closed with 401 for non-admin signed-in user", async () => {
    mocks.auth.mockResolvedValue({ user: { role: "MEMBER", email: "user@example.com" } });
    const req = new Request("https://www.galaxysportsedge.com/api/ops/founder-command-brief");
    const res = await GET(req);
    expect(res.status).toBe(401);
  });

  it("authorizes with Bearer CRON_SECRET and queries Neon outside sleep window", async () => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-08T01:00:00Z"));

    const req = new Request("https://www.galaxysportsedge.com/api/ops/founder-command-brief", {
      headers: { Authorization: "Bearer test-founder-cron-secret" },
    });
    const res = await GET(req);
    expect(res.status).toBe(200);
    expect(res.headers.get("cache-control")).toBe("no-store");
    const body = (await res.json()) as { ok: boolean; sleepWindowActive: boolean; source: string };
    expect(body.ok).toBe(true);
    expect(body.sleepWindowActive).toBe(false);
    expect(body.source).toBe("neon");
    expect(mocks.findUnique).toHaveBeenCalled();
  });

  it("authorizes ADMIN session and skips DB queries during 08:30-12:30 UTC Neon sleep window", async () => {
    process.env["ENFORCE_NEON_SLEEP_IN_TESTS"] = "true";
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2026-12-08T10:00:00Z"));
    mocks.auth.mockResolvedValue({ user: { role: "ADMIN", email: "founder@galaxysportsedge.com" } });

    const req = new Request("https://www.galaxysportsedge.com/api/ops/founder-command-brief");
    const res = await GET(req);
    expect(res.status).toBe(200);
    const body = (await res.json()) as { ok: boolean; sleepWindowActive: boolean };
    expect(body.ok).toBe(true);
    expect(body.sleepWindowActive).toBe(true);
    expect(mocks.findUnique).not.toHaveBeenCalled();
    expect(mocks.findFirst).not.toHaveBeenCalled();
  });
});
