#!/usr/bin/env python3
"""Build hosts.txt: hostname, first_seen (earliest CT not_before), evidence."""
import json, os, re, datetime, collections

APEX = ["betus.com.pa", "covers.com", "draftkings.com", "kalshi.com",
        "underdogsports.com", "caesars.com", "fanduel.com"]
dns = json.load(open("dns.json"))

rows = []
for apex in APEX:
    fn = f"ct/{apex}.json"
    if not os.path.exists(fn):
        continue
    try:
        data = json.load(open(fn))
    except Exception:
        print("skip bad", apex); continue
    best = {}
    for e in data:
        try:
            nb = datetime.date.fromisoformat(e["not_before"][:10])
        except Exception:
            continue
        cid = e.get("id")
        issuer = (e.get("issuer_name") or "")[:90].replace("\n", " ")
        for n in set(e.get("name_value", "").split("\n")):
            n = n.strip().lower().lstrip("*.").rstrip(".")
            if not n.endswith(apex) or n == apex:
                continue
            if not re.fullmatch(r"[a-z0-9._-]+", n):
                continue
            cur = best.get(n)
            if cur is None or nb < cur[0]:
                best[n] = (nb, cid, issuer)
            elif cid and cid < cur[1]:
                best[n] = (nb, cid, issuer)
    for n, (nb, cid, issuer) in best.items():
        rows.append((apex, n, nb.isoformat(), f"crt.sh id={cid} issuer={issuer}"))

# DNS-observed hosts (any subdomain that resolved, even if absent from CT)
seen = {r[1] for r in rows}
for apex, v in dns.items():
    for fq, rs in v["subs"].items():
        if fq not in seen:
            types = "/".join(sorted({x for r in rs for x in ([r["type"]] if r.get("answers") else [])}))
            rows.append((apex, fq, "n/a", f"DoH {types} resolves (not in CT window)"))

rows.sort(key=lambda r: (APEX.index(r[0]), r[2], r[1]))
with open("hosts.txt", "w") as f:
    f.write("# hostname\tfirst_seen\tin_scope_apex\tevidence\n")
    f.write("# first_seen = earliest certificate not_before in crt.sh (CT log issuance date), UTC\n")
    for apex, h, fs, ev in rows:
        f.write(f"{h}\t{fs}\t{apex}\t{ev}\n")
print("rows", len(rows))
for a in APEX:
    print(a, sum(1 for r in rows if r[0] == a))
