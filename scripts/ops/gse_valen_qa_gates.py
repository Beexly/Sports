#!/usr/bin/env python3
"""
Galaxy Sports Edge & GSI — Valen-Decision-1.5 Zero-Cost QA, Triage & Vision Bbox Gates.
Pure Python stdlib (zero external deps). Compatible with:
  - Local Valen runtime: http://127.0.0.1:8000/v1/decisions (or /v1/systemone)
  - Valen free API (0.8B / 2B / 4B, no key required): https://api.valen-team.workers.dev/v1/decisions

Drop into `Beexly/Sports/scripts/ops/gse_valen_qa_gates.py` or `agent-bus/gates/`.
NEVER use Valen probabilities as GSE-Omega v4.0 game-outcome priors; strictly for perception,
routing, leak prevention, real-footage QA, and slip-region cropping.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, asdict
from typing import Any


DEFAULT_VALEN_URL = os.environ.get("VALEN_DECISIONS_URL", "http://127.0.0.1:8000/v1/decisions")
DEFAULT_VALEN_MODEL = os.environ.get("VALEN_MODEL", "valen-2b")


@dataclass
class GateResult:
    gate: str
    decision: str  # "PASS" | "BLOCK" | "REVIEW" | "AUTO_INGEST" | "DROP"
    probability: float
    choice: str | None = None
    bbox: list[float] | None = None
    raw: dict[str, Any] | None = None


class ValenClient:
    def __init__(self, endpoint: str = DEFAULT_VALEN_URL, model: str = DEFAULT_VALEN_MODEL, timeout: int = 15):
        self.endpoint = endpoint
        self.model = model
        self.timeout = timeout

    def ask(self, content: Any, questions: list[dict[str, Any]]) -> dict[str, Any]:
        payload = {"model": self.model, "input": content, "questions": questions}
        headers = {"Content-Type": "application/json"}
        if "valen-team.workers.dev" in self.endpoint:
            headers["Origin"] = "https://valen-team.github.io"
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def paid_pick_leak_guard(self, draft_text: str, block_threshold: float = 0.45) -> GateResult:
        """Blocks public posts/copy that expose subscriber-only picks, exact bet slips, or lock plays."""
        res = self.ask(
            draft_text,
            [
                {
                    "name": "leaks_paid_pick",
                    "type": "predicate",
                    "instructions": (
                        "Does this public-facing text reveal a subscriber-only sports pick, exact wager "
                        "recommendation, unit sizing, or paid lock play that should stay behind the paywall?"
                    ),
                }
            ],
        )
        prob = float(res["answers"][0]["probability"])
        decision = "BLOCK" if prob >= block_threshold else "PASS"
        return GateResult("paid_pick_leak_guard", decision, round(prob, 4), raw=res)

    def real_footage_qa_gate(self, media_input: Any, block_threshold: float = 0.55) -> GateResult:
        """Enforces GSE Real-Footage Doctrine: blocks synthetic/AI-generated sports visuals."""
        res = self.ask(
            media_input,
            [
                {
                    "name": "looks_synthetic_ai",
                    "type": "predicate",
                    "instructions": (
                        "Does this sports image or video frame look AI-generated, synthetic, or artificially "
                        "rendered rather than authentic broadcast/stadium footage or clean data graphics?"
                    ),
                }
            ],
        )
        prob = float(res["answers"][0]["probability"])
        decision = "BLOCK" if prob >= block_threshold else "PASS"
        return GateResult("real_footage_qa_gate", decision, round(prob, 4), raw=res)

    def parlay_mri_slip_crop(self, image_input: Any) -> GateResult:
        """Verifies a screenshot is a real sportsbook/pick'em slip and returns leg region bbox."""
        res = self.ask(
            image_input,
            [
                {
                    "name": "is_bet_slip",
                    "type": "predicate",
                    "instructions": "Is this image a sportsbook or pick'em parlay bet slip screenshot?",
                },
                {
                    "name": "slip_legs_region",
                    "type": "bbox",
                    "instructions": "Locate the bounding box covering all individual parlay legs and odds.",
                },
            ],
        )
        prob = float(res["answers"][0]["probability"])
        bbox = res["answers"][1].get("bbox")
        decision = "PASS" if prob >= 0.70 else ("REVIEW" if prob >= 0.35 else "BLOCK")
        return GateResult("parlay_mri_slip_crop", decision, round(prob, 4), bbox=bbox, raw=res)

    def intel_sweep_triage(self, post_text: str) -> GateResult:
        """Calibrated 3-band triage for X/SiriusXM/beat-reporter sweeps (>=0.70 ingest, 0.30-0.70 review, <=0.30 drop)."""
        res = self.ask(
            post_text,
            [
                {
                    "name": "signal_type",
                    "type": "choice",
                    "choices": ["injury_material", "scheme_signal", "weather_or_ref", "noise", "none_of_these"],
                    "instructions": "Classify whether this NFL intel item is actionable injury, scheme, weather/ref, or noise.",
                }
            ],
        )
        ans = res["answers"][0]
        choice = str(ans.get("choice", "noise"))
        probs = ans.get("probabilities", {})
        top_p = float(probs.get(choice, ans.get("probability", 0.0)))
        if choice in ("noise", "none_of_these") or top_p <= 0.30:
            decision = "DROP"
        elif top_p >= 0.70:
            decision = "AUTO_INGEST"
        else:
            decision = "REVIEW"
        return GateResult("intel_sweep_triage", decision, round(top_p, 4), choice=choice, raw=res)


if __name__ == "__main__":
    # Self-test using an ephemeral local mock HTTP server matching Valen /v1/decisions schema
    import http.server
    import threading

    class _MockValenHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            qname = body["questions"][0]["name"]
            if qname == "leaks_paid_pick":
                resp = {"answers": [{"name": qname, "probability": 0.91}]}
            elif qname == "looks_synthetic_ai":
                resp = {"answers": [{"name": qname, "probability": 0.12}]}
            elif qname == "is_bet_slip":
                resp = {
                    "answers": [
                        {"name": "is_bet_slip", "probability": 0.94},
                        {"name": "slip_legs_region", "bbox": [0.08, 0.18, 0.92, 0.84]},
                    ]
                }
            else:
                resp = {
                    "answers": [
                        {
                            "name": "signal_type",
                            "choice": "injury_material",
                            "probabilities": {"injury_material": 0.84, "scheme_signal": 0.08, "noise": 0.08},
                        }
                    ]
                }
            data = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    srv = http.server.HTTPServer(("127.0.0.1", 0), _MockValenHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    client = ValenClient(endpoint=f"http://127.0.0.1:{port}/v1/decisions")
    out = {
        "leak_guard": asdict(client.paid_pick_leak_guard("LOCK OF THE WEEK: 3u on Chiefs -3.5")),
        "footage_qa": asdict(client.real_footage_qa_gate({"image_url": "https://example.com/all22.jpg"})),
        "parlay_mri": asdict(client.parlay_mri_slip_crop({"image_url": "https://example.com/slip.png"})),
        "intel_triage": asdict(client.intel_sweep_triage("Starting LT ruled OUT with high-ankle sprain.")),
    }
    srv.shutdown()
    assert out["leak_guard"]["decision"] == "BLOCK"
    assert out["footage_qa"]["decision"] == "PASS"
    assert out["parlay_mri"]["decision"] == "PASS" and out["parlay_mri"]["bbox"] == [0.08, 0.18, 0.92, 0.84]
    assert out["intel_triage"]["decision"] == "AUTO_INGEST"
    print(json.dumps({k: {fk: fv for fk, fv in v.items() if fk != "raw"} for k, v in out.items()}, indent=2))