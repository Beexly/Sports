import copy
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "ops"))
import validate_router_config as v  # noqa: E402

CFG = yaml.safe_load((ROOT / "config" / "gse_model_router_config.yaml").read_text(encoding="utf-8"))


def test_shipped_config_is_valid_offline():
    assert v.validate(CFG) == []


def test_original_bad_nim_ids_are_caught_online():
    catalog = {"moonshotai/kimi-k3.1-pro", "nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia/nemotron-3-ultra-550b-a55b",
               "nvidia/nemotron-3.5-lightning-30b-a3b"}
    assert v.validate(CFG, catalog) == []
    bad = copy.deepcopy(CFG)
    bad["routes"]["nim_prototyping_fast_ops"]["model"] = "nvidia/nemotron-3.5-lightning"  # the id in the original file
    out = v.validate(bad, catalog)
    assert len(out) == 1 and "not in live catalog" in out[0]


@pytest.mark.parametrize("mut,frag", [
    (lambda c: c["guardrails"]["blocked_providers"].remove("aws-bedrock"), "aws-bedrock"),
    (lambda c: c["guardrails"].__setitem__("hard_daily_spend_cap_usd", 50), "<= 5"),
    (lambda c: c["proxy"].__setitem__("headroom_url", "http://10.0.0.5:8787"), "loopback:8787"),
    (lambda c: c["routes"]["openrouter_nospend"].__setitem__("base_url", "https://bedrock-runtime.us-east-1.amazonaws.com"), "forbidden host"),
    (lambda c: c["routes"]["openrouter_nospend"].__setitem__("api_key_env", "-".join(["sk", "or", "v1", "x" * 12])), "not an env-var name"),
    (lambda c: c["routes"]["coding_and_ocr_free"].__setitem__("base_url", "https://api.thinkingmachines.ai/v1"), "tinker has no"),
    (lambda c: c["routes"]["openrouter_nospend"].__setitem__("base_url", "http://example.com/v1"), "non-https"),
])
def test_violations_detected(mut, frag):
    bad = copy.deepcopy(CFG); mut(bad)
    assert any(frag in x for x in v.validate(bad)), v.validate(bad)


def test_no_literal_secrets_in_config_text():
    t = (ROOT / "config" / "gse_model_router_config.yaml").read_text(encoding="utf-8")
    assert not any(p in t for p in ("sk-or-v1-", "nvapi-", "tml-", "napi_"))
