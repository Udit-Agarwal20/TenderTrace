from pathlib import Path

import httpx
import pytest

from app.config import cfg
from app.model import Provider


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "evaluation"))
    from budget import Budget

    monkeypatch.setattr(cfg, "ai_base", "https://api.openai.com/v1")
    monkeypatch.setattr(cfg, "ai_model", "gpt-4.1-mini")
    monkeypatch.setattr(cfg, "embed_model", "text-embedding-3-small")
    monkeypatch.setattr(cfg, "ai_key", "test-only")
    return Budget(tmp_path / "ledger.sqlite", "0.01")


def test_insufficient_balance_stops_before_retry(ledger, monkeypatch):
    calls = []

    def reject(*args, **kwargs):
        calls.append(1)
        return httpx.Response(429, json={"error": {"code": "insufficient_quota"}})

    monkeypatch.setattr(httpx, "post", reject)
    with pytest.raises(RuntimeError, match="quota unavailable"):
        Provider(ledger).request("chat/completions", {"max_completion_tokens": 4000})
    assert len(calls) == 1
    assert ledger.summary()["unsettled"] == 1
    assert ledger.summary()["estimated_usd_from_reported_usage"] == 0
    again = type(ledger)(ledger.path, "0.01")
    with pytest.raises(RuntimeError, match="budget exhausted"):
        Provider(again).request("chat/completions", {"max_completion_tokens": 4000})
    assert len(calls) == 1


def test_charges_settled_across_runs(ledger, monkeypatch):
    monkeypatch.setattr(
        Provider,
        "_send",
        lambda *args: {"usage": {"prompt_tokens": 100, "completion_tokens": 100}},
    )
    ai = Provider(ledger)
    ai.request("chat/completions", {"max_completion_tokens": 512})
    ai.request("embeddings", {"input": ["test"]})
    assert (
        ledger.summary()["cumulative_usd_including_reserves"]
        == ai.estimated_cost()
        == 0.000202
    )
    assert ledger.summary()["unsettled"] == 0
    assert ledger.summary()["estimated_usd_from_reported_usage"] == 0.000202
    assert ledger.summary()["reported_tokens"] == {
        "input": 100,
        "output": 100,
        "embedding": 100,
    }
    monkeypatch.setattr(cfg, "ai_model", "unknown")
    with pytest.raises(ValueError, match="rates"):
        ai.request("chat/completions", {})
    with pytest.raises(RuntimeError, match="guard"):
        Provider().request("chat/completions", {})


def test_no_usage_keeps_reservation(ledger):
    with pytest.raises(RuntimeError, match="Usage unavailable"):
        with ledger.reserve("embeddings", {"input": ["hello"]}) as settle:
            settle({})
    assert ledger.summary()["unsettled"] == 1
