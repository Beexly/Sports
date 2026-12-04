import { describe, expect, it } from "vitest";
import activeDkPoolData from "@/lib/fantasy/active-dk-nfl-pool.json";
import {
  CANONICAL_NFL_DST_TEAMS,
  EntityResolver,
  boundedEditDistance,
  normalizePlayerKey,
  resolveDstTeamCode,
} from "../entity-resolver";

describe("EntityResolver & Week 13 Active Pool Resolution", () => {
  const pool = activeDkPoolData.players;
  const resolver = new EntityResolver(pool);

  it("resolves Matthew Golden, Khalil Shakir, and Xavier Hutchinson from active Week 13 pool", () => {
    const golden = resolver.resolve("Matthew Golden");
    expect(golden.entity?.name).toBe("Matthew Golden");
    expect(golden.entity?.salary).toBe(7000);

    const shakir = resolver.resolve("Khalil Shakir");
    expect(shakir.entity?.name).toBe("Khalil Shakir");
    expect(shakir.entity?.salary).toBe(4600);

    const hutch = resolver.resolve("Xavier Hutchinson");
    expect(hutch.entity?.name).toBe("Xavier Hutchinson");
    expect(hutch.entity?.salary).toBe(3900);
  });

  it("resolves Vikings DST, Minnesota Vikings, MIN DST, and all 32 NFL DSTs", () => {
    for (const variant of ["Vikings DST", "Minnesota Vikings", "MIN DST", "Vikings", "MIN"]) {
      const res = resolver.resolve(variant, "DST");
      expect(res.entity).not.toBeNull();
      expect(res.entity?.pos).toBe("DST");
      expect(res.entity?.team).toBe("MIN");
    }

    for (const entry of CANONICAL_NFL_DST_TEAMS) {
      expect(resolveDstTeamCode(entry.canonicalName)).toBe(entry.team);
      const res = resolver.resolve(entry.canonicalName, "DST");
      expect(res.entity).not.toBeNull();
      expect(res.entity?.team).toBe(entry.team);
      expect(res.entity?.pos).toBe("DST");
      for (const alias of entry.aliases) {
        expect(resolveDstTeamCode(alias)).toBe(entry.team);
      }
    }

    expect(resolver.resolve("Bucs DST", "DST").entity?.team).toBe("TB");
    expect(resolver.resolve("Niners", "DST").entity?.team).toBe("SF");
  });

  it("strips DK IDs, slot prefixes, hyphens, initials, and generational suffixes", () => {
    expect(normalizePlayerKey("QB\tC.J. Stroud (45182986)")).toBe("cj stroud");
    expect(normalizePlayerKey("WR  Jaxon Smith-Njigba")).toBe("jaxon smith njigba");
    expect(normalizePlayerKey("RB: James Cook III")).toBe("james cook");

    expect(resolver.resolve("QB\tC.J. Stroud (45182986)").entity?.name).toBe("C.J. Stroud");
    expect(resolver.resolve("FLEX\tKhalil Shakir (123456)").entity?.name).toBe("Khalil Shakir");
    expect(resolver.resolve("Jaxon Smith Njigba").entity?.name).toBe("Jaxon Smith-Njigba");
    expect(resolver.resolve("James Cook").entity?.name).toBe("James Cook III");
  });

  it("applies bounded fuzzy matching (edit distance <= 2 on len >= 6) with collision guard", () => {
    expect(boundedEditDistance("mathew golden", "matthew golden", 2)).toBe(1);
    const fuzzy = resolver.resolve("Mathew Golden");
    expect(fuzzy.matchType).toBe("fuzzy");
    expect(fuzzy.entity?.name).toBe("Matthew Golden");

    const collisionResolver = new EntityResolver([
      { id: "1", name: "Josh Allen", pos: "QB", team: "BUF" },
      { id: "2", name: "Josh Allen", pos: "LB", team: "JAX" },
      { id: "3", name: "Chris Johna", pos: "DT", team: "KC" },
      { id: "4", name: "Chris Johns", pos: "WR", team: "NYG" },
    ]);
    const ambig = collisionResolver.resolve("Chris Johnz");
    expect(ambig.matchType).toBe("ambiguous");
    expect(ambig.entity).toBeNull();
  });
});
