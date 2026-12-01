import pytest

from scripts.ops.deepinfra_batch import CANONICAL_PROVIDER, resolve_batch_provider, run_batch_job


def test_deepinfra_batch_uses_canonical_provider_label():
    out = run_batch_job([{"id": "job-1"}, {"id": "job-2", "provider": "DeepInfra"}])
    assert len(out) == 2
    assert all(row["provider"] == CANONICAL_PROVIDER for row in out)
    assert all(row["provider"] != "anthropic" for row in out)


def test_deepinfra_batch_rejects_anthropic_mislabel():
    with pytest.raises(ValueError, match="Provider label conflict"):
        resolve_batch_provider("anthropic")
    with pytest.raises(ValueError, match="Provider label conflict"):
        run_batch_job([{"id": "job-bad", "provider": "anthropic"}])
