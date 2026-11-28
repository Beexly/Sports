import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";

describe("/api/intel/edge live wire contract against Beexly/gse-ml-service#1", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it("returns 503 with sidecar stopped and 200 per-book verdicts against real gse-ml-service /price/quote", async () => {
    const mlRoot = "C:\\Users\\Garrett\\gse-ml-service";
    if (!existsSync(`${mlRoot}\\app\\main.py`)) {
      return;
    }

    vi.stubEnv("GSE_ML_SERVICE_URL", "http://127.0.0.1:18091");
    const { GET, POST } = await import("@/app/api/intel/edge/route");

    // 1. Sidecar stopped -> 503
    const stopped = await GET(new NextRequest("http://localhost/api/intel/edge?sport=nba&limit=2"));
    expect(stopped.status).toBe(503);

    // 2. Start real Beexly/gse-ml-service#1 (`ConfigDict(extra="forbid")`)
    const proc = spawn(
      "python",
      ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "18091"],
      { cwd: mlRoot, stdio: "ignore" },
    );
    try {
      let ready = false;
      for (let i = 0; i < 75; i++) {
        try {
          const h = await fetch("http://127.0.0.1:18091/health");
          if (h.ok) {
            ready = true;
            break;
          }
        } catch {
          // wait for FastAPI/torch cold start
        }
        await new Promise((r) => setTimeout(r, 300));
      }
      expect(ready).toBe(true);

      const slateRes = await GET(
        new NextRequest("http://localhost/api/intel/edge?sport=nba&limit=2"),
      );
      expect(slateRes.status).toBe(200);
      const slateBody = await slateRes.json();
      expect(slateBody.rows.length).toBeGreaterThan(0);

      const postRes = await POST(
        new NextRequest("http://localhost/api/intel/edge", {
          method: "POST",
          body: JSON.stringify({
            sport: "nfl",
            market: "spread",
            side: "away",
            fairProb: 0.58,
            books: [
              { book: "pinnacle", postedOdds: -102 },
              { book: "draftkings", postedOdds: -155 },
            ],
          }),
        }),
      );
      expect(postRes.status).toBe(200);
      const postBody = await postRes.json();
      expect(postBody.rows[0].books[0].verdict).toBe("bet");
      expect(postBody.rows[0].books[1].verdict).toBe("pass");
    } finally {
      proc.kill();
    }
  }, 45000);
});
