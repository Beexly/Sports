"""Unified AI Gateway consolidating GSE model providers with clean labels & fallback tiers."""

from __future__ import annotations

from dataclasses import dataclass, field
import time


@dataclass(frozen=True)
class GatewayTier:
    name: str
    provider: str
    model: str
    base_url: str
    priority: int
    is_free_tier: bool = False


DEFAULT_GATEWAY_TIERS: tuple[GatewayTier, ...] = (
    GatewayTier("primary-fast", "fireworks", "llama-3.3-70b-instruct", "https://api.fireworks.ai/inference/v1", 1),
    GatewayTier("batch-worker", "deepinfra", "Qwen/Qwen2.5-72B-Instruct", "https://api.deepinfra.com/v1/openai", 2),
    GatewayTier("parallel-synth", "parallel-ai", "speed", "https://api.parallel.ai/v1", 3),
    GatewayTier("gateway-fallback", "apimart", "deepseek-v3", "https://api.apimart.ai/v1", 4),
    GatewayTier("open-weights", "modelscope", "qwen2.5-72b", "https://api-inference.modelscope.cn/v1", 5),
    GatewayTier("orca-compat", "orcarouter", "auto", "https://orcarouter.example/v1", 6),
    GatewayTier("meta-cookbook", "meta-model", "Llama-4-Maverick-17B-128E-Instruct-FP8", "https://api.llama.com/compat/v1", 7),
    GatewayTier("free-tier", "freellm", "freellm-free", "https://freellm.net/v1", 8, is_free_tier=True),
)


@dataclass
class CircuitBreakerRouter:
    tiers: tuple[GatewayTier, ...] = DEFAULT_GATEWAY_TIERS
    cooldown_seconds: float = 60.0
    _tripped_until: dict[str, float] = field(default_factory=dict)

    def mark_rate_limited(self, provider: str, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else now
        self._tripped_until[provider] = ts + self.cooldown_seconds

    def available_tiers(self, now: float | None = None) -> list[GatewayTier]:
        ts = time.monotonic() if now is None else now
        active = [t for t in self.tiers if self._tripped_until.get(t.provider, 0.0) <= ts]
        return sorted(active, key=lambda t: t.priority)

    def select_tier(self, prefer_free: bool = False, now: float | None = None) -> GatewayTier:
        candidates = self.available_tiers(now=now)
        if prefer_free:
            free = [t for t in candidates if t.is_free_tier]
            if free:
                return free[0]
        if not candidates:
            return sorted(self.tiers, key=lambda t: t.priority)[0]
        return candidates[0]

    def export_litellm_model_list(self) -> list[dict]:
        return [
            {
                "model_name": t.name,
                "litellm_params": {
                    "model": f"openai/{t.model}",
                    "api_base": t.base_url,
                    "custom_llm_provider": t.provider,
                },
            }
            for t in self.tiers
        ]
