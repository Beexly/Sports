import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_f6_partner_registry_blocks_non_compliant_partners():
    registry = (REPO_ROOT / "apps/web/lib/revenue/partner-registry.ts").read_text(encoding="utf-8")
    assert "id: 'juice-reel'" in registry
    assert "status: 'blocked_pending_f6_review'" in registry
    # Ensure no approved partner has affiliateFreeCompliant: false
    blocks = registry.split("{\n    id:")[1:]
    for block in blocks:
        if "status: 'approved'" in block:
            assert "affiliateFreeCompliant: true" in block
            assert "affiliateFreeCompliant: false" not in block


def test_no_affiliate_tracking_params_in_apps_or_packages():
    forbidden = re.compile(r"(fanduel\.com/aff|draftkings\.com/aff|revshare|cpa_link|promo_code_redirect)", re.I)
    for folder in ("apps", "packages"):
        for p in (REPO_ROOT / folder).rglob("*"):
            if p.is_file() and p.suffix in {".ts", ".tsx", ".py", ".js", ".mjs"}:
                text = p.read_text(encoding="utf-8", errors="ignore")
                assert not forbidden.search(text), f"Forbidden affiliate pattern in {p}"
