/**
 * Forecast cache keyed by initialization time.
 *
 * A forecast cycle is immutable once published: the same (source, init) pair
 * always yields the same ensemble. So the cache key is exactly that pair,
 * and a slate of games sharing one init costs one pull, total. A new init
 * is a new key — old numbers are never served under a new cycle's name, and
 * the signal builder's staleness check still applies to cached forecasts.
 *
 * In-memory always; JSON files on disk when a directory is provided
 * (WEATHERNEXT_CACHE_DIR in the pipeline) so a scheduled job can reuse a
 * cycle across process runs. Cache failures are swallowed by design: the
 * cache is an optimization, never a reason to lose a signal.
 *
 * Licensing: see types.ts — experimental data, CC BY 4.0 (historic) /
 * GDM Real-Time Terms of Use (real-time). Not a warning source.
 */

import { mkdir, readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";

import type { EnsembleForecast } from "./types.js";

export class InitTimeForecastCache {
  private readonly memory = new Map<string, ReadonlyMap<string, EnsembleForecast>>();
  private readonly dir: string | null;

  constructor(dir?: string | null) {
    this.dir = dir ?? null;
  }

  private key(sourceId: string, initTimeUtc: string): string {
    return `${sourceId}|${initTimeUtc}`;
  }

  private fileFor(sourceId: string, initTimeUtc: string): string {
    const safe = `${sourceId}__${initTimeUtc}`.replace(/[^a-zA-Z0-9_.-]+/g, "_");
    return join(this.dir as string, `${safe}.json`);
  }

  async get(
    sourceId: string,
    initTimeUtc: string,
  ): Promise<ReadonlyMap<string, EnsembleForecast> | null> {
    const key = this.key(sourceId, initTimeUtc);
    const hit = this.memory.get(key);
    if (hit) return hit;
    if (this.dir) {
      try {
        const raw = await readFile(this.fileFor(sourceId, initTimeUtc), "utf8");
        const parsed = JSON.parse(raw) as EnsembleForecast[];
        const map = new Map(parsed.map((f) => [f.venue.team, f]));
        this.memory.set(key, map);
        return map;
      } catch {
        return null;
      }
    }
    return null;
  }

  async put(
    sourceId: string,
    initTimeUtc: string,
    forecasts: ReadonlyMap<string, EnsembleForecast>,
  ): Promise<void> {
    this.memory.set(this.key(sourceId, initTimeUtc), forecasts);
    if (this.dir) {
      try {
        await mkdir(this.dir, { recursive: true });
        await writeFile(
          this.fileFor(sourceId, initTimeUtc),
          JSON.stringify([...forecasts.values()]),
          "utf8",
        );
      } catch {
        // Disk cache is best-effort; the in-memory entry already landed.
      }
    }
  }
}
