// @vitest-environment node
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { POST } from "./route";

describe("POST /api/cron/bot-outbox", () => {
  const origCronSecret = process.env.CRON_SECRET;
  const origMute = process.env.MUTE_BOT;
  const origApproved = process.env.MUSE_X_PUBLISH_APPROVED;
  const origDraftOnly = process.env.DRAFT_ONLY;

  beforeEach(() => {
    process.env.CRON_SECRET = "test-cron-secret-bot-outbox";
    delete process.env.MUTE_BOT;
    delete process.env.MUSE_X_PUBLISH_APPROVED;
    delete process.env.DRAFT_ONLY;
  });

  afterEach(() => {
    if (origCronSecret === undefined) delete process.env.CRON_SECRET;
    else process.env.CRON_SECRET = origCronSecret;
    if (origMute === undefined) delete process.env.MUTE_BOT;
    else process.env.MUTE_BOT = origMute;
    if (origApproved === undefined) delete process.env.MUSE_X_PUBLISH_APPROVED;
    else process.env.MUSE_X_PUBLISH_APPROVED = origApproved;
    if (origDraftOnly === undefined) delete process.env.DRAFT_ONLY;
    else process.env.DRAFT_ONLY = origDraftOnly;
  });

  it("rejects missing or invalid bearer authorization with 401", async () => {
    const unauth = await POST(
      new Request("http://localhost/api/cron/bot-outbox", { method: "POST" }),
    );
    expect(unauth.status).toBe(401);

    const wrong = await POST(
      new Request("http://localhost/api/cron/bot-outbox", {
        method: "POST",
        headers: { Authorization: "Bearer wrong-secret" },
      }),
    );
    expect(wrong.status).toBe(401);
  });

  it("fails closed in DRAFT_ONLY_HELD mode by default", async () => {
    const res = await POST(
      new Request("http://localhost/api/cron/bot-outbox", {
        method: "POST",
        headers: { Authorization: "Bearer test-cron-secret-bot-outbox" },
      }),
    );
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.ok).toBe(true);
    expect(body.status).toBe("DRAFT_ONLY_HELD");
    expect(body.held).toBe(true);
    expect(body.published).toBe(0);
    expect(body.draftOnly).toBe(true);
    expect(body.externalDelivery).toBe(false);
  });

  it("reports READY_NO_PENDING_OUTBOX only when all three publish gates are unlocked", async () => {
    process.env.MUTE_BOT = "false";
    process.env.MUSE_X_PUBLISH_APPROVED = "true";
    process.env.DRAFT_ONLY = "false";

    const res = await POST(
      new Request("http://localhost/api/cron/bot-outbox", {
        method: "POST",
        headers: { Authorization: "Bearer test-cron-secret-bot-outbox" },
      }),
    );
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.ok).toBe(true);
    expect(body.status).toBe("READY_NO_PENDING_OUTBOX");
    expect(body.held).toBe(false);
    expect(body.published).toBe(0);
    expect(body.draftOnly).toBe(false);
  });
});
