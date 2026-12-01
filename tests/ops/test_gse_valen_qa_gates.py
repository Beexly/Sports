from __future__ import annotations

import http.server
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import gse_valen_qa_gates as valen  # noqa: E402


def _start_mock(responses: list[dict]):
    captured: list[tuple[dict, dict]] = []

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            captured.append((dict(self.headers), body))
            resp = responses.pop(0) if responses else {"answers": []}
            raw = json.dumps(resp).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, captured


def test_all_four_valen_gates_and_thresholds():
    srv, captured = _start_mock(
        [
            {"answers": [{"name": "leaks_paid_pick", "probability": 0.45}]},  # boundary -> BLOCK
            {"answers": [{"name": "leaks_paid_pick", "probability": 0.44}]},  # PASS
            {"answers": [{"name": "looks_synthetic_ai", "probability": 0.55}]},  # boundary -> BLOCK
            {"answers": [{"name": "looks_synthetic_ai", "probability": 0.12}]},  # PASS
            {
                "answers": [
                    {"name": "is_bet_slip", "probability": 0.50},
                    {"name": "slip_legs_region", "bbox": [0.1, 0.2, 0.9, 0.8]},
                ]
            },  # 0.35..0.69 -> REVIEW
            {
                "answers": [
                    {"name": "signal_type", "choice": "injury_material", "probabilities": {"injury_material": 0.72}},
                ]
            },  # AUTO_INGEST
            {
                "answers": [
                    {"name": "signal_type", "choice": "noise", "probabilities": {"noise": 0.95}},
                ]
            },  # DROP
            {
                "answers": [
                    {"name": "signal_type", "choice": "scheme_signal", "probabilities": {"scheme_signal": 0.50}},
                ]
            },  # REVIEW
        ]
    )
    try:
        ep = f"http://127.0.0.1:{srv.server_address[1]}/v1/decisions"
        c = valen.ValenClient(endpoint=ep, model="valen-2b")
        assert c.paid_pick_leak_guard("3u lock").decision == "BLOCK"
        assert c.paid_pick_leak_guard("EPA splits").decision == "PASS"
        assert c.real_footage_qa_gate({"image_url": "ai.png"}).decision == "BLOCK"
        assert c.real_footage_qa_gate({"image_url": "all22.jpg"}).decision == "PASS"
        slip = c.parlay_mri_slip_crop({"image_url": "slip.png"})
        assert slip.decision == "REVIEW" and slip.bbox == [0.1, 0.2, 0.9, 0.8]
        assert c.intel_sweep_triage("LT out").decision == "AUTO_INGEST"
        assert c.intel_sweep_triage("gm memes").decision == "DROP"
        assert c.intel_sweep_triage("zone blitz tweak").decision == "REVIEW"
        assert len(captured) == 8
    finally:
        srv.shutdown()


def test_workers_dev_origin_header_set(monkeypatch):
    captured_headers: list[dict] = []

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"answers": [{"name": "leaks_paid_pick", "probability": 0.1}]}).encode("utf-8")

    def _fake_urlopen(req, timeout=15):
        captured_headers.append(dict(req.header_items()))
        return _FakeResp()

    monkeypatch.setattr(valen.urllib.request, "urlopen", _fake_urlopen)
    c = valen.ValenClient(endpoint="https://api.valen-team.workers.dev/v1/decisions")
    res = c.paid_pick_leak_guard("Clean game tempo note")
    assert res.decision == "PASS"
    assert captured_headers[0].get("Origin") == "https://valen-team.github.io"
