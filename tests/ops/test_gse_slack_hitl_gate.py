from __future__ import annotations

import http.server
import json
import os
import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "ops"))
import gse_slack_hitl_gate as gate  # noqa: E402


def test_build_slack_and_telegram_payloads():
    sp = gate.build_slack_payload(
        title="Approval Needed",
        summary="Promote model v5.3.1",
        repo="Beexly/Sports",
        severity="APPROVAL",
        action_needed="Merge PR #1314",
    )
    assert sp["text"].startswith("[APPROVAL] Approval Needed")
    assert len(sp["blocks"]) == 3
    assert "Owner Action Needed" in sp["blocks"][2]["text"]["text"]

    tp = gate.build_telegram_payload(
        chat_id="12345",
        title="Alert",
        summary="Smoke ok",
        severity="INFO",
    )
    assert tp["chat_id"] == "12345"
    assert "[INFO] Alert" in tp["text"]


def test_dry_run_without_env_returns_both_channels(monkeypatch):
    monkeypatch.delenv("GSE_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_CHAT_ID", raising=False)

    res = gate.send_hitl_alert("Dry Run", "Check payload", dry_run=True)
    assert res["dry_run"] is True
    channels = {c["channel"]: c for c in res["channels"]}
    assert set(channels.keys()) == {"slack", "telegram"}
    assert channels["slack"]["status"] == "dry_run"
    assert channels["telegram"]["status"] == "dry_run"


def test_fail_closed_when_unconfigured_and_not_dry_run(monkeypatch):
    monkeypatch.delenv("GSE_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_CHAT_ID", raising=False)

    with pytest.raises(RuntimeError, match="Configure GSE_SLACK_WEBHOOK_URL"):
        gate.send_hitl_alert("Should Fail", "Missing creds", dry_run=False)


def test_live_http_post_to_local_mock_webhook(monkeypatch):
    received: list[dict] = []

    class _Handler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(n).decode("utf-8"))
            received.append(body)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"ok")

    srv = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("GSE_SLACK_WEBHOOK_URL", f"http://127.0.0.1:{port}/hook")
        monkeypatch.delenv("GSE_TELEGRAM_BOT_TOKEN", raising=False)
        monkeypatch.delenv("GSE_TELEGRAM_CHAT_ID", raising=False)
        res = gate.send_hitl_alert("Live Mock", "Verify POST", severity="WARN", dry_run=False)
        assert res["channels"] == [{"channel": "slack", "status": 200}]
        assert len(received) == 1
        assert "[WARN] Live Mock" in received[0]["text"]
    finally:
        srv.shutdown()


def test_cli_main_dry_run_and_live_telegram_mock(monkeypatch, capsys):
    monkeypatch.delenv("GSE_SLACK_WEBHOOK_URL", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("GSE_TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.setattr(sys, "argv", ["gse_slack_hitl_gate.py", "--title", "CLI Dry", "--summary", "Smoke", "--dry-run"])
    rc = gate.main()
    assert rc is None
    captured = capsys.readouterr().out
    assert "dry_run" in captured

    posted: list[tuple[str, dict]] = []

    class _TgHandler(http.server.BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def do_POST(self):
            n = int(self.headers.get("Content-Length", "0"))
            posted.append((self.path, json.loads(self.rfile.read(n).decode("utf-8"))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

    srv = http.server.HTTPServer(("127.0.0.1", 0), _TgHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        monkeypatch.setattr(gate, "_post_json", lambda url, payload: posted.append((url, payload)) or (200, "ok"))
        monkeypatch.setenv("GSE_TELEGRAM_BOT_TOKEN", "bot-test-tok")
        monkeypatch.setenv("GSE_TELEGRAM_CHAT_ID", "9999")
        res = gate.send_hitl_alert("TG Test", "Live Telegram route", dry_run=False)
        assert res["channels"] == [{"channel": "telegram", "status": 200}]
        assert posted[0][0].startswith("https://api.telegram.org/botbot-test-tok/")
        assert posted[0][1]["chat_id"] == "9999"
    finally:
        srv.shutdown()
