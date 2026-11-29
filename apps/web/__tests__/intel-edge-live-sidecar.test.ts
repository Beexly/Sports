// @vitest-environment node
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { NextRequest } from "next/server";
import { afterEach, describe, expect, it, vi } from "vitest";

function resolveMlServiceRoot(): string | null {
  const candidates = [
    resolve(__dirname, "../../../gse-ml-service"),
    "C:\\Users\\Garrett\\gse-ml-service",
  ];
  for (const dir of candidates) {
    if (existsSync(resolve(dir, "app/main.py"))) {
      return dir;
    }
  }
  return null;
}

function resolvePythonWithUvicorn(cwd: string): string | null {
  const candidates = [
    "/home/antigravity/.venvs/gse-intel/bin/python3",
    "python3",
    "python",
  ];
  for (const bin of candidates) {
    try {
      const check = spawnSync(bin, ["-c", "import uvicorn, fastapi"], { cwd, stdio: "ignore" });
      if (check.status === 0) return bin;
    } catch {
      // try next candidate
    }
  }
  return null;
}

describe("/api/intel/edge live wire contract against gse-ml-service", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  it("returns 503 with sidecar stopped and 200 per-book verdicts against real gse-ml-service /price/quote", async () => {
    const mlRoot = resolveMlServiceRoot();
    if (!mlRoot) {
      return;
    }
    const pyBin = resolvePythonWithUvicorn(mlRoot);
    if (!pyBin) {
      return;
    }

    vi.stubEnv("GSE_ML_SERVICE_URL", "http://127.0.0.1:18091");
    const { GET, POST } = await import("@/app/api/intel/edge/route");

    // 1. Sidecar stopped -> 503
    const stopped = await GET(new NextRequest("http://localhost/api/intel/edge?sport=nba&limit=2"));
    expect(stopped.status).toBe(503);

    // 2. Start real gse-ml-service (`ConfigDict(extra="forbid")`)
    const proc = spawn(
      pyBin,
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
        new NextRequest("http://localhost/api/intel/edge?sport=nhl&limit=2"),
      );
      expect(slateRes.status).toBe(200);
      expect(slateRes.headers.get("cache-control")).toContain("s-maxage=60");
      const slateBody = await slateRes.json();
      expect(slateBody.rows.length).toBeGreaterThan(0);

      const postRes = await POST(
        new NextRequest("http://localhost/api/intel/edge", {
          method: "POST",
          body: JSON.stringify({
            sport: "nfl",
            market: "spread",
            side: "away",
            two_way_prices: [-135, 118],
            devig_method: "shin",
            prob_se: 0.03,
            limit_usd: 500,
            books: [
              { book: "softbook_plus", postedOdds: 115 },
              { book: "softbook_minus", postedOdds: -155 },
            ],
          }),
        }),
      );
      expect(postRes.status).toBe(200);
      expect(postRes.headers.get("cache-control")).toContain("no-store");
      const postBody = await postRes.json();
      expect(postBody.rows[0].books[0].verdict).toBe("bet");
      expect(postBody.rows[0].books[1].verdict).toBe("pass");
    } finally {
      proc.kill();
    }
  }, 45000);
});
