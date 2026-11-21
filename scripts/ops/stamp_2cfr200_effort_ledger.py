"""2 CFR 200.430(g) Weekly Time-Effort Ledger Validator & SHA-256 Stamper."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import pathlib
from dataclasses import dataclass

ALLOWED_COST_CENTER_PREFIXES = (
    "CC-GSN-COMM",
    "CC-GSN-IRAD",
    "CC-GSN-FED-",
    "CC-GSI-PROBONO",
    "CC-GSI-GRANT",
)
MAX_OUTSIDE_HOURS_NSF_SBIR = 19.6


@dataclass(frozen=True)
class EffortAuditResult:
    week_ending: str
    total_hours: float
    outside_hours: float
    gsn_hours: float
    by_cost_center: dict[str, float]
    nsf_51pct_compliant: bool
    sha256_digest: str


def audit_effort_csv(csv_path: pathlib.Path, active_nsf_sbir: bool = False) -> EffortAuditResult:
    totals: dict[str, float] = {}
    week_ending = ""
    raw_bytes = csv_path.read_bytes()
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cc = (row.get("cost_center") or "").strip()
            if not any(cc == p or (p.endswith("-") and cc.startswith(p)) for p in ALLOWED_COST_CENTER_PREFIXES):
                raise ValueError(f"Invalid 2 CFR 200.430 cost_center: {cc!r}")
            hrs = float(row["hours"])
            if hrs < 0.0:
                raise ValueError("Negative hours prohibited")
            totals[cc] = totals.get(cc, 0.0) + hrs
            week_ending = (row.get("week_ending") or week_ending).strip()

    total_hours = sum(totals.values())
    if total_hours <= 0.0:
        raise ValueError("Effort ledger must record > 0 hours (100% total institutional activity)")

    outside_hours = sum(
        h for cc, h in totals.items() if cc.startswith("CC-GSI-") or cc == "CC-GSN-COMM"
    )
    gsn_hours = sum(h for cc, h in totals.items() if cc.startswith("CC-GSN-") and cc != "CC-GSN-COMM")
    compliant = (outside_hours <= MAX_OUTSIDE_HOURS_NSF_SBIR) if active_nsf_sbir else True
    if active_nsf_sbir and not compliant:
        raise ValueError(
            f"NSF 26-510 >=51% breach: outside_hours={outside_hours:.2f} > {MAX_OUTSIDE_HOURS_NSF_SBIR}"
        )

    digest = hashlib.sha256(raw_bytes).hexdigest()
    return EffortAuditResult(
        week_ending=week_ending,
        total_hours=round(total_hours, 4),
        outside_hours=round(outside_hours, 4),
        gsn_hours=round(gsn_hours, 4),
        by_cost_center={k: round(v, 4) for k, v in sorted(totals.items())},
        nsf_51pct_compliant=compliant,
        sha256_digest=digest,
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", type=pathlib.Path, required=True)
    ap.add_argument("--active-nsf-sbir", action="store_true")
    args = ap.parse_args()
    res = audit_effort_csv(args.csv, active_nsf_sbir=args.active_nsf_sbir)
    print(json.dumps(res.__dict__, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
