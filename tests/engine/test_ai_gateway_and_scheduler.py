import asyncio
import pytest

from gse_engine.ai_gateway import CircuitBreakerRouter
from gse_engine.structured_scheduler import run_bounded_concurrent, validate_constrained_json


def test_gateway_circuit_breaker_and_free_tier():
    router = CircuitBreakerRouter(cooldown_seconds=30.0)
    assert router.select_tier(now=100.0).provider == "fireworks"
    router.mark_rate_limited("fireworks", now=100.0)
    assert router.select_tier(now=110.0).provider == "deepinfra"
    assert router.select_tier(prefer_free=True, now=110.0).provider == "freellm"
    assert router.select_tier(now=140.0).provider == "fireworks"


def test_gateway_litellm_export_has_clean_provider_labels():
    router = CircuitBreakerRouter()
    exported = router.export_litellm_model_list()
    providers = {item["litellm_params"]["custom_llm_provider"] for item in exported}
    assert "deepinfra" in providers
    assert "freellm" in providers
    assert "anthropic" not in providers


def test_structured_json_and_bounded_scheduler():
    parsed = validate_constrained_json('{"edge_bps": 145, "lane": "ev"}', {"edge_bps": int, "lane": str})
    assert parsed["edge_bps"] == 145
    with pytest.raises(KeyError):
        validate_constrained_json('{"edge_bps": 145}', {"edge_bps": int, "lane": str})

    async def _double(x: int) -> int:
        await asyncio.sleep(0.001)
        return x * 2

    out = asyncio.run(run_bounded_concurrent([1, 2, 3, 4], _double, max_concurrency=2))
    assert out == [2, 4, 6, 8]
