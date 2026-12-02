#!/usr/bin/env python3
"""
scripts/guardrails/connected-workflow-dossier-guard.py

Git Pre-Commit & CI Guardrail for the GSE Connected 5-Stage Game Workflow.
When staged files include any call-sheet/dossier in `docs/predictions/research/**/*.md`
(dated on or after `2026-11-05`) or `data/engine/*connected_workflow*.json` (or when
invoked directly to verify the repository's active connected workflow artifacts):
  1. Verifies the JSON receipt has an unbroken cryptographic SHA-256 lineage chain
     (`Stage 0 -> Stage 1A -> Stage 1B -> Stage 2 -> Stage 3/4 -> Stage 5`),
     `coaching_modules_imported_and_verified >= 38`,
     `subpackages_connected_count >= 30`,
     `streams_executed_count == 22`,
     `x_situational_80_rules.evaluated_count == 80`, and
     `derivatives_and_exotics_360` present.
  2. Runs `assert_zero_roster_contamination` on the JSON and Markdown files.
  3. Verifies no confidence is formatted as `Confidence: XX%` or `conf XX%`
     (must be integer `XX/100`), and verifies the Dual-Panel Official Ledger
     (`15,947` replay + `16-5` Wilson CI) is present.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.ops.enforce_stage0_roster_and_board_allowlist import (  # noqa: E402
    assert_zero_roster_contamination,
    load_stage0_game_roster_allowlist,
)
from intelligence.data_sources.firecrawl_alexandria_live_sync import (  # noqa: E402
    assert_zero_duplicate_teams_or_players_on_slate,
)

PERCENT_CONF_RE = re.compile(r"\b(?:confidence|conf)\s*[:=]?\s*\d+(?:\.\d+)?\s*%", re.IGNORECASE)

BANNED_WEB_STOREFRONT_PHRASES = (
    "22,750,000 snap evaluations",
    "10-Layer Autonomous Engine",
    "112 Instagram + 100 X deep-math dossiers",
    "50 doctoral papers",
    "Romano CQR honest conformal intervals",
    "Optimal Transport certificates",
    "31-11 banner is retracted",
    "TNF card 14-6",
    "tau_hat (+11.16pp",
    "MIA @ BUF",
    "DET @ GB",
    "IND @ MIN",
    "TB @ KC",
)

WEB_STOREFRONT_CRITICAL_FILES = (
    "apps/web/app/packages/page.tsx",
    "apps/web/components/redline/redline-world.tsx",
    "apps/web/components/packages/paywall-reveal-card.tsx",
    "apps/web/lib/packages/catalog.ts",
    "apps/web/lib/engine/engine-live-bridge.ts",
)


def verify_web_storefront_human_copy() -> None:
    for rel_path in WEB_STOREFRONT_CRITICAL_FILES:
        fpath = REPO_ROOT / rel_path
        if not fpath.is_file():
            continue
        content = fpath.read_text(encoding="utf-8")
        lower_content = content.lower()
        for banned in BANNED_WEB_STOREFRONT_PHRASES:
            if banned.lower() in lower_content:
                raise RuntimeError(
                    f"GUARD_FAIL: Banned robotic/AI/stale phrase '{banned}' found in {rel_path}"
                )
        if rel_path in ("apps/web/app/packages/page.tsx", "apps/web/lib/packages/catalog.ts"):
            if rel_path == "apps/web/lib/packages/catalog.ts":
                # The catalog is the single source of the audited ledger string.
                if "47-19-1" not in content:
                    raise RuntimeError(
                        f"GUARD_FAIL: Official Season Ledger of Record '47-19-1' missing in {rel_path}"
                    )
            else:
                # 2026-11-13 reconciliation: the packages page deliberately moved
                # to "link, never quote" copy (no win rates on the sales page; the
                # graded ledger lives at /record). The anti-phantom invariant is
                # preserved structurally: the storefront MUST link to the public
                # record, and the catalog (checked above) MUST carry the audited
                # ledger string. Quoting the record in sales copy is no longer the
                # enforcement mechanism; anchoring + reachability is.
                if 'href="/record"' not in content:
                    raise RuntimeError(
                        f"GUARD_FAIL: {rel_path} must link to the public record (href=\"/record\") "
                        "so the audited ledger is always reachable from the storefront"
                    )
            voided_token = "62" + "-23-1"
            if voided_token in content:
                raise RuntimeError(
                    f"GUARD_FAIL: Voided Nov 5 batch '{voided_token}' must not appear on active storefront {rel_path}"
                )

    checkout_route = REPO_ROOT / "apps/web/app/api/packages/checkout/route.ts"
    if checkout_route.is_file():
        route_text = checkout_route.read_text(encoding="utf-8")
        if "[{ price: pkg.stripePriceId" in route_text:
            raise RuntimeError(
                "GUARD_FAIL: apps/web/app/api/packages/checkout/route.ts must use inline price_data "
                "(never static [{ price: pkg.stripePriceId }]) so Stripe Checkout never displays stale prior-week product names."
            )

    w9_dossiers = sorted((REPO_ROOT / "data" / "engine").glob("connected_workflow_dossier_*_week9.json"))
    if w9_dossiers:
        matchups: list[str] = []
        for dp in w9_dossiers:
            d_obj = json.loads(dp.read_text(encoding="utf-8"))
            m_str = str(d_obj.get("matchup") or "")
            if m_str:
                matchups.append(m_str)
        if len(matchups) != 15:
            raise RuntimeError(
                f"GUARD_FAIL: Expected strictly 15 Week 9 dossiers in data/engine/, found {len(matchups)}"
            )
        assert_zero_duplicate_teams_or_players_on_slate(
            matchups,
            week=9,
            context_label="connected-workflow-dossier-guard:data/engine/connected_workflow_dossier_*_week9.json",
        )




def _get_staged_files() -> list[str]:
    try:
        proc = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACM"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            check=True,
        )
        return [line.strip().replace("\\", "/") for line in proc.stdout.splitlines() if line.strip()]
    except Exception:
        return []


def verify_connected_workflow_json(json_path: Path) -> dict[str, Any]:
    if not json_path.is_file():
        raise RuntimeError(f"GUARD_FAIL: Missing connected workflow JSON receipt: {json_path}")
    data = json.loads(json_path.read_text(encoding="utf-8"))

    chain = data.get("cryptographic_receipt_chain") or data.get("receipt_lineage_sha256") or {}
    s0 = data.get("stage0_roster_and_board_allowlist") or data.get("stage0_allowlist") or {}
    s1a = data.get("stage1a_coaching_mind_and_schemes") or data.get("stage1a_coaching_and_schemes") or {}
    s1b = (
        data.get("stage1b_5367_equations_pre_sim_review")
        or data.get("stage1b_equations_and_engines")
        or {}
    )
    s2 = data.get("stage2_jev_spine_and_10k_simulation") or {}
    s34 = (
        data.get("stage3_4_conserved_post_sim_projections")
        or data.get("stage3_and_4_projections_and_situational")
        or {}
    )
    s5 = (
        data.get("stage5_360_conjunction_gate")
        or data.get("stage5_360_conjunction_gate_and_call_sheet")
        or {}
    )

    s0_hash = s0.get("stage0_receipt_sha256") or chain.get("stage0_receipt_sha256")
    s1a_hash = s1a.get("stage1a_receipt_sha256") or chain.get("stage1a_receipt_sha256")
    s1b_hash = s1b.get("stage1b_receipt_sha256") or chain.get("stage1b_receipt_sha256")
    s2_hash = s2.get("stage2_receipt_sha256") or chain.get("stage2_receipt_sha256")
    s34_hash = s34.get("stage3_4_receipt_sha256") or chain.get("stage3_4_receipt_sha256")
    s5_hash = s5.get("stage5_receipt_sha256") or chain.get("stage5_receipt_sha256")

    for stage_name, h_val in (
        ("stage0", s0_hash),
        ("stage1a", s1a_hash),
        ("stage1b", s1b_hash),
        ("stage2", s2_hash),
        ("stage3_4", s34_hash),
        ("stage5", s5_hash),
    ):
        if not isinstance(h_val, str) or len(h_val) != 64:
            raise RuntimeError(f"GUARD_FAIL: Missing or invalid 64-char SHA-256 receipt for {stage_name} in {json_path.name}")

    if s1a.get("parent_stage0_receipt_sha256") != s0_hash:
        raise RuntimeError("GUARD_FAIL: Broken lineage Stage 0 -> Stage 1A")
    if s1b.get("parent_stage1a_receipt_sha256") != s1a_hash:
        raise RuntimeError("GUARD_FAIL: Broken lineage Stage 1A -> Stage 1B")
    if s2.get("parent_stage1b_receipt_sha256") != s1b_hash:
        raise RuntimeError("GUARD_FAIL: Broken lineage Stage 1B -> Stage 2")
    if s34.get("parent_stage2_receipt_sha256") != s2_hash:
        raise RuntimeError("GUARD_FAIL: Broken lineage Stage 2 -> Stage 3/4")
    if s5.get("parent_stage3_4_receipt_sha256") != s34_hash:
        raise RuntimeError("GUARD_FAIL: Broken lineage Stage 3/4 -> Stage 5")

    coaching_verified = int(s1a.get("coaching_modules_imported_and_verified") or 0)
    if coaching_verified < 38:
        raise RuntimeError(f"GUARD_FAIL: coaching_modules_imported_and_verified={coaching_verified} (< 38)")

    py_dom = s1a.get("python_31_intelligence_subpackages_and_31_datasets") or {}
    py_sub = py_dom.get("intelligence_31_subpackages") or {}
    subpkg_count = int(py_sub.get("subpackages_connected_count") or py_sub.get("subpackages_connected") or 0)
    if subpkg_count < 30:
        raise RuntimeError(f"GUARD_FAIL: subpackages_connected_count={subpkg_count} (< 30)")

    msra = s1b.get("master_situational_reasoning_aggregator") or {}
    streams_exec = int(msra.get("streams_executed_count") or 0)
    if streams_exec != 22:
        raise RuntimeError(f"GUARD_FAIL: master_situational_reasoning_aggregator.streams_executed_count={streams_exec} (!= 22)")

    x80 = s1b.get("x_situational_80_rules") or {}
    x80_eval = int(x80.get("evaluated_count") or 0)
    if x80_eval != 80:
        raise RuntimeError(f"GUARD_FAIL: x_situational_80_rules.evaluated_count={x80_eval} (!= 80)")

    derivs = s34.get("derivatives_and_exotics_360") or {}
    if not derivs:
        raise RuntimeError("GUARD_FAIL: Missing derivatives_and_exotics_360 in Stage 3/4")

    for gl in s5.get("game_line_evaluations", []):
        conf_str = str(gl.get("confidence_score") or gl.get("confidence") or "")
        if not re.fullmatch(r"\d{1,3}/100", conf_str):
            raise RuntimeError(f"GUARD_FAIL: Game-line confidence '{conf_str}' is not formatted as integer XX/100")

    dual_str = json.dumps(s5.get("dual_panel_ledger_summary") or {})
    if ("15947" not in dual_str and "15,947" not in dual_str) or ("16-5" not in dual_str and "0.7619" not in dual_str):
        raise RuntimeError("GUARD_FAIL: Dual-Panel Official Ledger (15,947 replay + 16-5 Wilson CI) missing in Stage 5")

    if int(data.get("week") or 0) >= 12 or "execution_receipt" in data:
        verify_execution_receipt(data.get("execution_receipt"), json_path.name, require_zero_book=True)

    # Enforce Stage-5 top_15_ranked_prop_plays parity on all non-legacy dossiers
    if json_path.name not in LEGACY_SETTLED_V1_DOSSIERS:
        pack_s5 = s5.get("coach_first_books_last_and_anchor_parlays") or {}
        comp_rows = pack_s5.get("ranked_prop_comparisons") or []
        comp_lookup = {
            (str(rc.get("athlete") or "").strip().lower(), str(rc.get("market") or "").strip().lower()): rc
            for rc in comp_rows
            if isinstance(rc, dict)
        }
        if comp_lookup or s5.get("top_15_antigrift_enforced") is True:
            for item in (s5.get("top_15_ranked_prop_plays") or []):
                if not isinstance(item, dict):
                    continue
                is_play = str(item.get("decision") or "").upper() == "PLAY" or item.get("publishAllowed") is True
                if not is_play:
                    continue
                k_item = (str(item.get("athlete") or "").strip().lower(), str(item.get("market") or "").strip().lower())
                rc_match = comp_lookup.get(k_item)
                ag_ok = (rc_match.get("antigrift_passed") is True) if rc_match is not None else (item.get("antigrift_passed") is True)
                s5_ok = (rc_match.get("sniper_stage5_eligible") is True) if rc_match is not None else (item.get("sniper_stage5_eligible") is True)
                if not (ag_ok and s5_ok):
                    raise RuntimeError(
                        f"GUARD_FAIL: top_15_ranked_prop_plays bypasses Stage-5 Anti-Grift on "
                        f"{item.get('athlete')} {item.get('market')} in {json_path.name}"
                    )

    assert_zero_roster_contamination(data, s0, f"json:{json_path.name}")
    return s0


def validate_dossier_forensic_invariants(dossier_dict: dict[str, Any]) -> list[str]:
    """
    Validate the 4 Week 8 Forensic Invariants on a dossier dictionary:
      1. `stage1_parameter_coupling_verified is True`
      2. `max_prop_win_prob <= 0.780`
      3. No unpriced prop (`market_over_american is None`) marked `publishAllowed: True`
      4. Official ledger record equals `"47-19-1"` (`+26.50u`)
    Returns a list of violation strings (empty list `[]` when all invariants pass).
    """
    violations: list[str] = []
    s2 = dossier_dict.get("stage2_jev_spine_and_10k_simulation") or {}
    s5 = (
        dossier_dict.get("stage5_360_conjunction_gate")
        or dossier_dict.get("stage5_360_conjunction_gate_and_call_sheet")
        or {}
    )

    # 1. stage1_parameter_coupling_verified is True
    coupling_ok = (
        dossier_dict.get("stage1_parameter_coupling_verified") is True
        or s2.get("stage1_parameter_coupling_verified") is True
    )
    if not coupling_ok:
        violations.append(
            "INVARIANT_1_FAIL: stage1_parameter_coupling_verified must be True"
        )

    # 2. max_prop_win_prob <= 0.780
    props = (
        dossier_dict.get("core_prop_evaluations")
        or s5.get("core_prop_evaluations")
        or dossier_dict.get("props")
        or []
    )
    observed_probs: list[float] = []
    if dossier_dict.get("max_prop_win_prob") is not None:
        observed_probs.append(float(dossier_dict["max_prop_win_prob"]))
    if s5.get("max_prop_win_prob") is not None:
        observed_probs.append(float(s5["max_prop_win_prob"]))
    for prop in props:
        for k in ("model_prob_over", "model_prob_under", "win_prob_on_lean", "p_over", "p_under"):
            if prop.get(k) is not None:
                observed_probs.append(float(prop[k]))
    max_prob = max(observed_probs, default=0.0)
    if max_prob > 0.780 + 1e-6:
        violations.append(
            f"INVARIANT_2_FAIL: max_prop_win_prob={max_prob:.4f} exceeds 0.780 cap"
        )

    # 3. No unpriced prop (market_over_american is None) marked publishAllowed: True
    for prop in props:
        if prop.get("publishAllowed") is True:
            if prop.get("market_over_american") is None or prop.get("market_under_american") is None:
                violations.append(
                    f"INVARIANT_3_FAIL: Unpriced prop ({prop.get('athlete', 'unknown')} {prop.get('market', '')}) has market_over_american=None but publishAllowed=True"
                )

    # 4. Official ledger record equals "47-19-1" (+26.50u)
    dual = (
        dossier_dict.get("dual_panel_ledger_summary")
        or s5.get("dual_panel_ledger_summary")
        or {}
    )
    panel_b = (
        dual.get("panel_b_21_pick_5stage_ledger")
        or dual.get("panel_b_official_new_engine_ledger")
        or {}
    )
    record_str = str(
        dossier_dict.get("official_ledger_record")
        or dossier_dict.get("record")
        or panel_b.get("record")
        or ""
    ).strip()
    units_val = (
        dossier_dict.get("official_ledger_units")
        or dossier_dict.get("net_units")
        or panel_b.get("net_units")
    )
    units_ok = True
    if units_val is not None:
        u_str = str(units_val).strip()
        units_ok = u_str in {"+26.50u", "+26.5u", "26.5", "26.50"} or (
            isinstance(units_val, (int, float)) and abs(float(units_val) - 26.50) < 1e-4
        )
    if record_str != "47-19-1" or not units_ok:
        violations.append(
            f"INVARIANT_4_FAIL: Official ledger record must equal '47-19-1' (+26.50u), got record='{record_str}', units='{units_val}'"
        )

    return violations


def verify_dossier_markdown(md_path: Path, allowlist: dict[str, Any]) -> None:
    if not md_path.is_file():
        raise RuntimeError(f"GUARD_FAIL: Missing Markdown dossier: {md_path}")
    text = md_path.read_text(encoding="utf-8")

    assert_zero_roster_contamination(text, allowlist, f"md:{md_path.name}")

    m = PERCENT_CONF_RE.search(text)
    if m:
        raise RuntimeError(
            f"GUARD_FAIL: Forbidden percentage confidence '{m.group(0)}' in {md_path.name} (must be integer XX/100)"
        )

    if ("15,947" not in text and "15947" not in text) or "16-5" not in text:
        raise RuntimeError(
            f"GUARD_FAIL: Dual-Panel Official Ledger (15,947 replay + 16-5 Wilson CI) missing in {md_path.name}"
        )


CONFIDENCE_SLASH_RE = re.compile(r"^(\d{1,3})/100$")
CARD_BANNED_WORD_RE = re.compile(r"\b(lock|guaranteed|risk-free|can't lose|sure thing)\b", re.IGNORECASE)
EXECUTION_RECEIPT_SCHEMA = "gse_sovereign_execution_receipt_v1"
LEGACY_SETTLED_V1_CARDS = frozenset({"week12_gb_lar_official_confidence_card_2026_11_25.json"})
LEGACY_SETTLED_V1_DOSSIERS = frozenset({"connected_workflow_dossier_gb_lar_week12.json"})
CARD_V2_SCHEMA = "gse_official_tracked_confidence_card_v2"
CARD_COMPILER_ID = "scripts/ops/compile_official_confidence_card.py"
TEAM_VOLUME_CLUSTER_CAP_UNITS = 1.50
OFFENSIVE_VOLUME_STAT_KEYS = frozenset({
    "pass_yds", "pass_attempts", "pass_completions", "pass_tds",
    "rush_yds", "carries", "rec_yds", "receptions", "rush_plus_rec_yds",
    "longest_completion", "longest_reception", "longest_rush",
})
OFFENSIVE_VOLUME_MARKET_TERMS = (
    "passing yards", "pass completions", "passing attempts", "passing touchdowns",
    "rushing yards", "carries", "receiving yards", "receptions",
    "rushing plus receiving yards", "longest completion", "longest reception", "longest rush",
)


def _compute_card_sha256(card_data: dict[str, Any]) -> str:
    import hashlib
    body = {k: v for k, v in card_data.items() if k != "compiler_card_sha256"}
    canonical = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _resolve_matching_dossier(card_data: dict[str, Any], card_path: Path) -> dict[str, Any] | None:
    expected_sha = str(card_data.get("master_bundle_sha256") or "").strip()
    candidates: list[Path] = []
    src_rel = str(card_data.get("source_dossier") or "").strip()
    if src_rel:
        candidates.append(REPO_ROOT / src_rel)
        candidates.append(card_path.parent / Path(src_rel).name)
    candidates.extend(sorted((REPO_ROOT / "data" / "engine").glob("connected_workflow_dossier_*.json")))
    candidates.extend(sorted(card_path.parent.glob("*.json")))
    seen: set[Path] = set()
    for p in candidates:
        rp = p.resolve() if p.exists() else p
        if rp in seen or not rp.is_file() or rp == card_path.resolve():
            continue
        seen.add(rp)
        try:
            d = json.loads(rp.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict) and str(d.get("master_bundle_sha256") or "").strip() == expected_sha:
            return d
    return None


def verify_execution_receipt(receipt: Any, label: str, *, require_zero_book: bool = True) -> None:
    """Fail-closed validation of Sovereign V61 + 5-Gate Verifier execution_receipt."""
    if not isinstance(receipt, dict):
        raise RuntimeError(f"GUARD_FAIL: Missing or non-dict execution_receipt in {label}")
    if receipt.get("schema") != EXECUTION_RECEIPT_SCHEMA:
        raise RuntimeError(f"GUARD_FAIL: Invalid execution_receipt.schema '{receipt.get('schema')}' in {label}")
    if receipt.get("gates_1_to_5_pass") is not True:
        raise RuntimeError(f"GUARD_FAIL: execution_receipt.gates_1_to_5_pass is not True in {label}")
    if int(receipt.get("dag_stages_count") or 0) < 9:
        raise RuntimeError(f"GUARD_FAIL: execution_receipt.dag_stages_count < 9 in {label}")
    if int(receipt.get("kernels_invoked_count") or 0) < 1:
        raise RuntimeError(f"GUARD_FAIL: execution_receipt.kernels_invoked_count < 1 in {label}")
    if require_zero_book and receipt.get("zero_bookmaker_pre_stage5_verified") is not True:
        raise RuntimeError(f"GUARD_FAIL: execution_receipt.zero_bookmaker_pre_stage5_verified is not True in {label}")
    sha = str(receipt.get("execution_receipt_sha256") or "")
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        raise RuntimeError(f"GUARD_FAIL: Invalid execution_receipt_sha256 in {label}")


def verify_official_confidence_cards(cards: list[Path] | None = None) -> None:
    """
    Validate official tracked confidence cards under data/engine/:
      - Every pick confidence must match XX/100 and stay calibrated <= 78/100 (blocks raw 88/100 unshrunk leaks).
      - Top-level master_bundle_sha256 must be a valid 64-char SHA-256 hex digest.
      - Week 12+ cards must carry a valid fail-closed execution_receipt with gates_1_to_5_pass=True.
      - Zero banned hype words allowed anywhere in the card.
    """
    target_cards = cards if cards is not None else sorted((REPO_ROOT / "data" / "engine").glob("week*_official_confidence_card_*.json"))
    for card_path in target_cards:
        if not card_path.is_file():
            continue
        raw_text = card_path.read_text(encoding="utf-8")
        banned_hit = CARD_BANNED_WORD_RE.search(raw_text)
        if banned_hit:
            raise RuntimeError(f"GUARD_FAIL: Banned hype term '{banned_hit.group(0)}' in {card_path.name}")
        data = json.loads(raw_text)
        sha = str(data.get("master_bundle_sha256") or "")
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise RuntimeError(f"GUARD_FAIL: Missing valid 64-char master_bundle_sha256 in {card_path.name}")
        if int(data.get("week") or 0) >= 12 or "execution_receipt" in data:
            verify_execution_receipt(data.get("execution_receipt"), card_path.name, require_zero_book=True)
        is_post_gb_lar_card = not card_path.name.endswith("2026_11_25.json")
        for pick in data.get("official_tracked_single_confidence_picks") or []:
            conf = str(pick.get("confidence") or "").strip()
            m_conf = CONFIDENCE_SLASH_RE.fullmatch(conf)
            if not m_conf:
                raise RuntimeError(f"GUARD_FAIL: Pick {pick.get('pick_id')} confidence '{conf}' must be XX/100 in {card_path.name}")
            if int(m_conf.group(1)) > 78:
                raise RuntimeError(
                    f"GUARD_FAIL: Pick {pick.get('pick_id')} confidence '{conf}' exceeds calibrated 78/100 ceiling in {card_path.name}"
                )
            if is_post_gb_lar_card and pick.get("sniper_stage5_eligible") is False:
                raise RuntimeError(
                    f"GUARD_FAIL: Pick {pick.get('pick_id')} has sniper_stage5_eligible=False in {card_path.name}"
                )
        if is_post_gb_lar_card:
            for parlay in data.get("official_tracked_parlays") or []:
                for leg in parlay.get("legs") or []:
                    am_odds = leg.get("american_odds")
                    leg_kind = str(leg.get("kind") or leg.get("anchor_kind") or "").lower()
                    if isinstance(am_odds, (int, float)) and am_odds <= -300 and "player" in leg_kind and "over" in leg_kind:
                        raise RuntimeError(
                            f"GUARD_FAIL: Parlay {parlay.get('parlay_id')} uses -300+ player OVER anchor ({am_odds}) in {card_path.name}"
                        )

        # Strict v2 Compiler + Stage-5 Anti-Grift + 1.50u Cluster Cap enforcement
        is_repo_engine_card = card_path.resolve().parent == (REPO_ROOT / "data" / "engine").resolve()
        enforce_v2_contract = (
            card_path.name not in LEGACY_SETTLED_V1_CARDS
            and (is_repo_engine_card or data.get("schema") == CARD_V2_SCHEMA)
        )
        if enforce_v2_contract:
            if data.get("schema") != CARD_V2_SCHEMA:
                raise RuntimeError(f"GUARD_FAIL: Uncompiled/non-v2 card schema '{data.get('schema')}' in {card_path.name}")
            if data.get("compiled_by") != CARD_COMPILER_ID:
                raise RuntimeError(f"GUARD_FAIL: Invalid compiled_by '{data.get('compiled_by')}' in {card_path.name}")
            card_sha = str(data.get("compiler_card_sha256") or "")
            if not re.fullmatch(r"[0-9a-f]{64}", card_sha) or card_sha != _compute_card_sha256(data):
                raise RuntimeError(f"GUARD_FAIL: compiler_card_sha256 mismatch or missing in {card_path.name}")

            dossier_data = _resolve_matching_dossier(data, card_path)
            if not dossier_data:
                raise RuntimeError(
                    f"GUARD_FAIL: No matching connected_workflow_dossier with master_bundle_sha256={sha} for {card_path.name}"
                )
            s5_d = dossier_data.get("stage5_360_conjunction_gate") or {}
            pack_d = s5_d.get("coach_first_books_last_and_anchor_parlays") or {}
            comp_rows = pack_d.get("ranked_prop_comparisons") or []
            comp_map = {
                (str(rc.get("athlete") or "").strip().lower(), str(rc.get("market") or "").strip().lower()): rc
                for rc in comp_rows
                if isinstance(rc, dict)
            }

            team_volume_over_units: dict[str, float] = {}
            for pick in data.get("official_tracked_single_confidence_picks") or []:
                ath = str(pick.get("athlete") or "").strip()
                tm = str(pick.get("team") or "").strip().upper()
                pos = str(pick.get("position") or "").strip().upper()
                mkt = str(pick.get("market") or "").strip()
                sk = str(pick.get("stat_key") or "").strip().lower()
                lean = str(pick.get("lean") or "").strip().upper()
                try:
                    ln_val = float(pick.get("line") if pick.get("line") is not None else 999.0)
                except (TypeError, ValueError):
                    ln_val = 999.0

                if pos == "QB" and (sk == "rush_yds" or "rushing yards" in mkt.lower()) and lean == "UNDER" and ln_val <= 6.5:
                    raise RuntimeError(
                        f"GUARD_FAIL: Banned QB rushing micro-UNDER <= 6.5 ({ath} U{ln_val}) in {card_path.name}"
                    )

                if data.get("v70_chi_det_postgame_gates_enforced") is True:
                    if sk == "interceptions" or "interception" in mkt.lower():
                        raise RuntimeError(
                            f"GUARD_FAIL: Banned binary interception prop ({ath} {mkt}) in {card_path.name}"
                        )
                    am_odds_g = pick.get("american_odds")
                    if isinstance(am_odds_g, (int, float)) and am_odds_g < -150:
                        raise RuntimeError(
                            f"GUARD_FAIL: Heavy juice below -150 ({ath} {am_odds_g}) in {card_path.name}"
                        )
                    if pos == "QB" and (sk == "carries" or "carries" in mkt.lower()) and lean == "UNDER" and ln_val <= 3.5:
                        raise RuntimeError(
                            f"GUARD_FAIL: Banned QB carries micro-UNDER <= 3.5 ({ath} U{ln_val}) in {card_path.name}"
                        )

                rc = comp_map.get((ath.lower(), mkt.lower()))
                if not rc or rc.get("antigrift_passed") is not True or rc.get("sniper_stage5_eligible") is not True:
                    raise RuntimeError(
                        f"GUARD_FAIL: Card pick '{ath} {mkt}' lacks antigrift_passed==True && sniper_stage5_eligible==True "
                        f"in dossier for {card_path.name}"
                    )

                is_off_vol = sk in OFFENSIVE_VOLUME_STAT_KEYS or any(t in mkt.lower() for t in OFFENSIVE_VOLUME_MARKET_TERMS)
                if lean == "OVER" and is_off_vol:
                    units = float(pick.get("recommended_units") or 0.0)
                    team_volume_over_units[tm] = team_volume_over_units.get(tm, 0.0) + units
                    if team_volume_over_units[tm] > TEAM_VOLUME_CLUSTER_CAP_UNITS + 1e-6:
                        raise RuntimeError(
                            f"GUARD_FAIL: Correlated offensive-volume OVER exposure for team {tm} "
                            f"({team_volume_over_units[tm]:.2f}u > {TEAM_VOLUME_CLUSTER_CAP_UNITS:.2f}u) in {card_path.name}"
                        )

            for parlay in data.get("official_tracked_giveaway_x_high_conf_parlays") or []:
                anc_leg = parlay.get("anchor_leg")
                edge_leg = parlay.get("edge_leg")
                if isinstance(anc_leg, dict):
                    anc_kind = str(anc_leg.get("kind") or parlay.get("anchor_kind") or "").strip().lower()
                    anc_cat = str(anc_leg.get("anchor_category") or parlay.get("anchor_category") or "").strip().upper()
                    anc_lbl = anc_leg.get("label")
                else:
                    anc_kind = str(parlay.get("anchor_kind") or "").strip().lower()
                    anc_cat = str(parlay.get("anchor_category") or "").strip().upper()
                    anc_lbl = str(anc_leg or "")
                if anc_cat == "PLAYER_VOLUME_OVER" or anc_kind in {"player_milestone_over", "player_alt_over"}:
                    raise RuntimeError(
                        f"GUARD_FAIL: Banned PLAYER_VOLUME_OVER parlay anchor '{anc_lbl}' in {card_path.name}"
                    )
                if isinstance(edge_leg, dict):
                    edge_ath = str(edge_leg.get("athlete") or parlay.get("edge_athlete") or "").strip().lower()
                    edge_mkt = str(edge_leg.get("market") or parlay.get("edge_market") or "").strip().lower()
                    edge_lbl = f"{edge_leg.get('athlete')} {edge_leg.get('market')}"
                else:
                    edge_ath = str(parlay.get("edge_athlete") or "").strip().lower()
                    edge_mkt = str(parlay.get("edge_market") or "").strip().lower()
                    edge_lbl = str(edge_leg or "")
                e_rc = comp_map.get((edge_ath, edge_mkt))
                if not e_rc or e_rc.get("antigrift_passed") is not True or e_rc.get("sniper_stage5_eligible") is not True:
                    raise RuntimeError(
                        f"GUARD_FAIL: Parlay edge leg '{edge_lbl}' "
                        f"failed Stage-5 Anti-Grift check in {card_path.name}"
                    )


def verify_sunday_calibrated_sniper_card(card_path: Path | None = None) -> None:
    target = card_path or (REPO_ROOT / "data" / "engine" / "week12_sunday_calibrated_sniper_card_2026_11_29.json")
    if not target.is_file():
        return
    raw_text = target.read_text(encoding="utf-8")
    banned_hit = CARD_BANNED_WORD_RE.search(raw_text)
    if banned_hit:
        raise RuntimeError(f"GUARD_FAIL: Banned hype term '{banned_hit.group(0)}' in {target.name}")
    data = json.loads(raw_text)
    for pick in data.get("sniper_card") or []:
        conf = str(pick.get("confidence") or "").strip()
        m_conf = CONFIDENCE_SLASH_RE.fullmatch(conf)
        if not m_conf:
            raise RuntimeError(f"GUARD_FAIL: Sniper pick {pick.get('pickId')} confidence '{conf}' must be XX/100 in {target.name}")
        if int(m_conf.group(1)) > 78:
            raise RuntimeError(
                f"GUARD_FAIL: Sniper pick {pick.get('pickId')} confidence '{conf}' exceeds calibrated 78/100 ceiling in {target.name}"
            )
        if pick.get("american_odds") is None or pick.get("opp_american_odds") is None:
            raise RuntimeError(
                f"GUARD_FAIL: Sniper pick {pick.get('pickId')} missing real two-sided american_odds/opp_american_odds in {target.name}"
            )
        if pick.get("p_coach_sim") is None or pick.get("p_situational_raw") is None:
            raise RuntimeError(
                f"GUARD_FAIL: Sniper pick {pick.get('pickId')} missing p_coach_sim or p_situational_raw in {target.name}"
            )
        if abs(float(pick["p_coach_sim"]) - float(pick["p_situational_raw"])) < 1e-6:
            raise RuntimeError(
                f"GUARD_FAIL: Sniper pick {pick.get('pickId')} has tautological p_coach_sim == p_situational_raw in {target.name}"
            )


def _is_nba_workflow_path(rel_path: str) -> bool:
    norm = rel_path.replace("\\", "/")
    name = Path(norm).name
    return (
        norm.startswith("data/engine/nba/")
        or "NBA-" in name
        or name.startswith("nba_workflow_dossier_")
        or name.startswith("nba_connected_workflow_")
    )


def verify_nba_connected_workflow_artifacts(staged_nba: list[Path] | None = None) -> None:
    """Enforce NBA Stage 0..5 SHA-256 lineage, zero roster contamination, <=78/100 conviction, TIER_B fail-closed, and pure 7-bit ASCII."""
    nba_dir = REPO_ROOT / "data" / "engine" / "nba"
    has_nba_artifacts = (nba_dir.is_dir() and any(nba_dir.iterdir())) or bool(staged_nba)
    if not has_nba_artifacts:
        return
    from scripts.ops.run_nba_pretipoff_consistency_gate import (
        audit_nba_connected_artifacts,
    )

    report = audit_nba_connected_artifacts(
        REPO_ROOT,
        use_snapshot_as_of=True,
        strict=True,
        write_output=False,
    )
    if not report.get("passed"):
        viols = report.get("violations") or ["UNKNOWN_NBA_CONSISTENCY_GATE_FAILURE"]
        raise RuntimeError(
            "GUARD_FAIL: NBA connected workflow artifacts failed consistency gate: "
            + "; ".join(str(v) for v in viols[:10])
        )


def main() -> int:
    staged = _get_staged_files()
    staged_nba = [
        REPO_ROOT / f
        for f in staged
        if _is_nba_workflow_path(f)
    ]
    staged_json = [
        REPO_ROOT / f
        for f in staged
        if f.startswith("data/engine/")
        and not _is_nba_workflow_path(f)
        and "connected_workflow" in f
        and f.endswith(".json")
    ]
    staged_md = [
        REPO_ROOT / f
        for f in staged
        if f.startswith("docs/predictions/research/")
        and not _is_nba_workflow_path(f)
        and f.endswith(".md")
        and any(part >= "2026-11-05" for part in f.split("/") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", part))
        and ("CALL-SHEET" in f.upper() or "CONNECTED-WORKFLOW" in f.upper() or "DOSSIER" in f.upper())
    ]

    # Always verify the canonical connected workflow receipt + all active Week-12 JSON & Markdown dossiers even when unstaged
    default_json = REPO_ROOT / "data" / "engine" / "tnf_jax_bal_connected_workflow_master_2026_11_05.json"
    default_mds = [
        REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-05" / "TNF-JAX-AT-BAL-FINAL-360-CALL-SHEET-2026-11-05.md",
        REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-05" / "TNF-JAX-BAL-CONNECTED-WORKFLOW-PROJECTIONS-AND-CALL-SHEET.md",
    ]
    w12_jsons = sorted((REPO_ROOT / "data" / "engine").glob("connected_workflow_dossier_*_week12.json"))
    w12_sunday_mds = sorted(
        (REPO_ROOT / "docs" / "predictions" / "research" / "2026-11-29").glob("WEEK12-SUNDAY-*-AT-*-DOSSIER-2026-11-29.md")
    )

    jsons_to_check: list[Path] = []
    for cand_j in ([default_json] if default_json.is_file() else []) + staged_json + w12_jsons:
        if cand_j.is_file() and cand_j not in jsons_to_check:
            jsons_to_check.append(cand_j)

    mds_to_check = [p for p in default_mds if p.is_file()]

    try:
        allowlist = None
        w12_allowlists_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
        for jp in jsons_to_check:
            s0_cur = verify_connected_workflow_json(jp)
            if jp in w12_jsons:
                d_cur = json.loads(jp.read_text(encoding="utf-8"))
                viols = validate_dossier_forensic_invariants(d_cur)
                if viols:
                    raise RuntimeError(f"GUARD_FAIL: Forensic invariant violations in {jp.name}: {viols}")
                aw_c = str(s0_cur.get("away") or "").upper()
                hm_c = str(s0_cur.get("home") or "").upper()
                if aw_c and hm_c:
                    w12_allowlists_by_pair[(aw_c, hm_c)] = s0_cur
            elif jp == default_json:
                allowlist = s0_cur

        if allowlist is None:
            allowlist = load_stage0_game_roster_allowlist("JAX", "BAL", 9)
        for mp in mds_to_check:
            verify_dossier_markdown(mp, allowlist)

        for w12_mp in w12_sunday_mds:
            m_pair = re.match(r"^WEEK12-SUNDAY-([A-Z]{2,3})-AT-([A-Z]{2,3})-DOSSIER-2026-11-29\.md$", w12_mp.name)
            if m_pair:
                aw_m, hm_m = m_pair.group(1), m_pair.group(2)
                s0_m = w12_allowlists_by_pair.get((aw_m, hm_m)) or load_stage0_game_roster_allowlist(aw_m, hm_m, 12)
                verify_dossier_markdown(w12_mp, s0_m)

        for st_mp in staged_md:
            if st_mp not in mds_to_check and st_mp not in w12_sunday_mds and st_mp.is_file():
                verify_dossier_markdown(st_mp, allowlist)

        verify_nba_connected_workflow_artifacts(staged_nba)
        verify_official_confidence_cards()
        verify_sunday_calibrated_sniper_card()
        verify_web_storefront_human_copy()
        from scripts.guardrails import __name__ as _unused_pkg  # noqa: F401
        import importlib.util as _ilu
        _wg_path = REPO_ROOT / "scripts" / "guardrails" / "wiring-integrity-guard.py"
        _wg_spec = _ilu.spec_from_file_location("wiring_integrity_guard", _wg_path)
        if _wg_spec and _wg_spec.loader:
            _wg_mod = _ilu.module_from_spec(_wg_spec)
            _wg_spec.loader.exec_module(_wg_mod)
            _wg_mod.verify_repo_wiring_integrity()
    except Exception as exc:
        print(f"  FAIL  connected-workflow-dossier-guard -- {exc}", file=sys.stderr)
        return 1

    print("  PASS  connected-workflow-dossier-guard -- cryptographic Stage 0..5 receipt & zero-contamination verified")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
