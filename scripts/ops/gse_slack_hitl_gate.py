#!/usr/bin/env python3
"""
Galaxy Sports Edge & GSI — $0 Slack / Telegram HITL Approval & Alert Gate
Replaces Claude Dispatch (retiring Dec 7, 2026) with zero monthly SaaS fee (skips $9.99/mo Pushary).
Pure Python stdlib. Supports Slack Incoming Webhooks and Telegram Bot API, plus --dry-run testing.

Drop into `agent-bus/hitl/gse_slack_hitl_gate.py` or `Beexly/Sports/scripts/ops/`.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.request
from typing import Any


def build_slack_payload(
    title: str,
    summary: str,
    repo: str = "Beexly/Sports",
    severity: str = "INFO",
    action_needed: str | None = None,
) -> dict[str, Any]:
    emoji = {"INFO": ":white_check_mark:", "WARN": ":warning:", "APPROVAL": ":rotating_light:"}.get(
        severity.upper(), ":information_source:"
    )
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    blocks: list[dict[str, Any]] = [
        {"type": "header", "text": {"type": "plain_text", "text": f"{title}"}},
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"{emoji} *[{severity.upper()}]* `{repo}` · _{ts}_\n{summary}",
            },
        },
    ]
    if action_needed:
        blocks.append(
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Owner Action Needed:*\n{action_needed}"},
            }
        )
    return {"text": f"[{severity.upper()}] {title} ({repo})", "blocks": blocks}


def build_telegram_payload(
    chat_id: str,
    title: str,
    summary: str,
    repo: str = "Beexly/Sports",
    severity: str = "INFO",
    action_needed: str | None = None,
) -> dict[str, Any]:
    lines = [f"[{severity.upper()}] {title} ({repo})", summary]
    if action_needed:
        lines.append(f"Owner Action Needed: {action_needed}")
    return {"chat_id": chat_id, "text": "\n\n".join(lines)}


def send_hitl_alert(
    title: str,
    summary: str,
    repo: str = "Beexly/Sports",
    severity: str = "INFO",
    action_needed: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    slack_url = os.environ.get("GSE_SLACK_WEBHOOK_URL", "").strip()
    tg_token = os.environ.get("GSE_TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat = os.environ.get("GSE_TELEGRAM_CHAT_ID", "").strip()

    dispatched: dict[str, Any] = {"dry_run": dry_run, "channels": []}

    if slack_url or dry_run:
        payload = build_slack_payload(title, summary, repo=repo, severity=severity, action_needed=action_needed)
        if dry_run:
            dispatched["channels"].append({"channel": "slack", "status": "dry_run", "payload": payload})
        else:
            req = urllib.request.Request(
                slack_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                dispatched["channels"].append({"channel": "slack", "status": resp.status})

    if (tg_token and tg_chat) or dry_run:
        payload = build_telegram_payload(
            tg_chat or "DRY_RUN_CHAT", title, summary, repo=repo, severity=severity, action_needed=action_needed
        )
        if dry_run:
            dispatched["channels"].append({"channel": "telegram", "status": "dry_run", "payload": payload})
        else:
            url = f"https://api.telegram.org/bot{tg_token}/sendMessage"
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                dispatched["channels"].append({"channel": "telegram", "status": resp.status})

    if not dispatched["channels"]:
        raise RuntimeError("Configure GSE_SLACK_WEBHOOK_URL or GSE_TELEGRAM_BOT_TOKEN + GSE_TELEGRAM_CHAT_ID.")
    return dispatched


def main() -> None:
    p = argparse.ArgumentParser(description="GSE $0 Slack/Telegram HITL Approval & Alert Gate")
    p.add_argument("--title", required=True)
    p.add_argument("--summary", required=True)
    p.add_argument("--repo", default="Beexly/Sports")
    p.add_argument("--severity", default="INFO", choices=["INFO", "WARN", "APPROVAL"])
    p.add_argument("--action", default=None)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()
    res = send_hitl_alert(args.title, args.summary, args.repo, args.severity, args.action, dry_run=args.dry_run)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()