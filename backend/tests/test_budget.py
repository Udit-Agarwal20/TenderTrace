import json
import sqlite3
from pathlib import Path

import httpx2
import pytest
from google import genai
from google.genai import types
from pydantic import SecretStr

from app.config import cfg
from app.extraction import baseline, extract, refresh_vectors
from app.model import EMBEDDING, MODELS, Provider
from app.verification import verify

QUOTE = "Active GST registration required."
PROOF = "GST registration active"


@pytest.fixture
def ledger(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "evaluation"))
    from budget import Budget

    for key, value in dict(
        gemini_api_key=SecretStr("test-only"),
        gemini_model=MODELS[0],
        gemini_dimensions=768,
        gemini_free_tier_confirmed=True,
        live_evaluation=True,
        ai_enabled=False,
        gemini_rpm=5,
        gemini_tpm=30000,
        gemini_rpd=20,
    ).items():
        monkeypatch.setattr(cfg, key, value)
    return Budget(tmp_path, [QUOTE, PROOF])


def test_free_policy_and_corpus(ledger, monkeypatch):
    ai = Provider(ledger)
    with pytest.raises(ValueError, match="outside"):
        ai.prepare(["Private record"], False)
    with pytest.raises(ValueError, match="outside"):
        ai.embed([QUOTE, "private"])
    with pytest.raises(ValueError, match="outside"):
        ai.judge(QUOTE, ["private"])
    with pytest.raises(ValueError, match="Unsupported"):
        Provider(ledger, "other")
    monkeypatch.setattr(cfg, "gemini_free_tier_confirmed", False)
    with pytest.raises(RuntimeError, match="unbilled"):
        ai.extract(QUOTE, True)
    assert ledger.summary()["models"] == {}


def test_cumulative_limit(ledger, monkeypatch):
    from budget import Budget

    monkeypatch.setattr(cfg, "gemini_rpd", 1)
    with ledger.reserve(MODELS[0], 10) as finish:
        finish(429)
    again = Budget(ledger.path.parent, [QUOTE])
    with pytest.raises(RuntimeError, match="daily"):
        with again.reserve(MODELS[0], 10):
            pytest.fail()
    with pytest.raises(RuntimeError, match="TPM"):
        with again.reserve(MODELS[1], cfg.gemini_tpm + 1):
            pytest.fail()
    with again.reserve(EMBEDDING, 100, 1) as finish:
        finish(
            200,
            types.EmbedContentResponse(embeddings=[types.ContentEmbedding(values=[1])]),
        )
    usage = again.summary()["models"][EMBEDDING]
    assert usage["embedding_tokens"] is None and usage["embedding_inputs"] == 1
    assert not (ledger.path.parent / "evaluation.sqlite").exists()
    replay = Budget(ledger.path.parent, [QUOTE], replay=True)
    with pytest.raises(RuntimeError, match="Offline replay"):
        replay.cached(
            "engine", ["data"], lambda: pytest.fail("no network during replay")
        )


def test_window(ledger, monkeypatch):
    import budget

    monkeypatch.setattr(cfg, "gemini_rpm", 1)
    monkeypatch.setattr(budget.time, "time", lambda: 1000000000)
    with sqlite3.connect(ledger.path) as c:
        assert ledger.admit(c, MODELS[0], 100, 0)[0]
        assert ledger.admit(c, MODELS[0], 100, 0) == (
            None,
            60.1 + 1000000000 - 1000000000,
        )
    assert budget.day(1735718399) == "2024-12-31"
    assert budget.day(1735718400) == "2025-01-01"


def transport(monkeypatch, handler):
    # Exercise SDK serialization, including its built-in retry settings, entirely offline.
    client = genai.Client

    def mocked(**kwargs):
        options = kwargs["http_options"]
        assert options.retry_options.attempts == 1
        options.client_args["transport"] = httpx2.MockTransport(handler)
        return client(**kwargs)

    monkeypatch.setattr(genai, "Client", mocked)


def test_gemini_contract(monkeypatch, ledger):
    calls = []
    item = next(iter(baseline(QUOTE, True)))

    def handler(request):
        calls.append(request.url.path)
        body = json.loads(request.content)
        if "batchEmbedContents" in request.url.path:
            assert len(body["requests"]) == 1
            return httpx2.Response(
                200, json={"embeddings": [{"values": [3, 4] + [0] * 766}]}
            )
        assert body["generationConfig"]["responseMimeType"] == "application/json"
        assert "responseJsonSchema" in body["generationConfig"]
        reply = (
            {"pages": [{"page_index": 0, "items": [item.model_dump()]}]}
            if len(calls) == 1
            else dict(index=0, verdict="candidate", reason="Relevant", action="Confirm")
        )
        return httpx2.Response(
            200,
            json={
                "candidates": [
                    {
                        "finishReason": "STOP",
                        "content": {"parts": [{"text": json.dumps(reply)}]},
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 100,
                    "candidatesTokenCount": 12,
                    "thoughtsTokenCount": 3,
                },
            },
        )

    transport(monkeypatch, handler)
    ai = Provider(ledger)
    doc = {"id": "demo", "project": True, "name": "demo", "pages": [QUOTE]}
    try:
        row = extract(doc, ai)[0]
        assert row["vector"][:2] == [0.6, 0.8]
        assert extract(doc, ai)[0] == row
        assert ai.embed([QUOTE, QUOTE]) == [row["vector"]] * 2
        facts = extract({**doc, "pages": [PROOF], "project": False}, None)
        assert verify(row, facts, None, ai)["advice"] == "Relevant Confirm"
        assert len(calls) == 3
        usage = ledger.summary()["models"][ai.model]
        assert (
            usage["input_tokens"],
            usage["output_tokens"],
            usage["thinking_tokens"],
        ) == (200, 24, 6)
        assert extract(doc, Provider(ledger))[0] == row
        assert len(calls) == 3
        assert "vector" not in refresh_vectors([row], None)[0]
        monkeypatch.setattr(cfg, "gemini_dimensions", 1536)
        assert Provider(ledger).engine != ai.engine
    finally:
        ai.close()


@pytest.mark.parametrize("code", [403, 404, 429, 503])
def test_http_error_stops(monkeypatch, ledger, code):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx2.Response(
            code, json={"error": {"code": code, "message": "PRIVATE"}}
        )

    transport(monkeypatch, handler)
    ai = Provider(ledger)
    try:
        with pytest.raises(RuntimeError, match="Gemini") as error:
            ai.extract(QUOTE, True)
        assert "PRIVATE" not in str(error.value)
        assert len(calls) == 1
        assert ledger.summary()["models"][ai.model]["requests"] == 1
    finally:
        ai.close()


@pytest.mark.parametrize(
    "finish,content", [("MAX_TOKENS", "{}"), ("STOP", "bad"), ("STOP", '{"pages":[]}')]
)
def test_malformed_response(ledger, monkeypatch, finish, content):
    ai = Provider(ledger)
    response = types.GenerateContentResponse.model_validate(
        {
            "candidates": [
                {"finishReason": finish, "content": {"parts": [{"text": content}]}}
            ]
        }
    )
    monkeypatch.setattr(ai, "request", lambda *_: response)
    with pytest.raises(ValueError):
        ai.extract(QUOTE, True)


def test_guard_values_and_vectors(monkeypatch, ledger):
    from app.model import Batch, PageExtraction

    ai = Provider(ledger)
    item = next(iter(baseline(QUOTE, True)))
    bad = [
        item.model_copy(update={"quote": "invented quotation"}),
        item.model_copy(update={"value": "invented"}),
    ]
    monkeypatch.setattr(
        ai, "ask", lambda *_: Batch(pages=[PageExtraction(page_index=0, items=bad)])
    )
    with monkeypatch.context() as fake:
        fake.setattr(ai, "embed", lambda texts: [[1.0]] * len(texts))
        accepted = extract(
            {"id": "t", "name": "t", "pages": [QUOTE], "project": True}, ai
        )
    assert (
        len(accepted) == 1 and accepted[0]["warning"] and accepted[0]["value"] is None
    )
    assert ai.rejected_quotes == ai.invalid_fields == 1
    monkeypatch.setattr(
        ai,
        "request",
        lambda *_: types.EmbedContentResponse(
            embeddings=[types.ContentEmbedding(values=[1, 0])]
        ),
    )
    with pytest.raises(ValueError, match="embedding"):
        ai.embed([QUOTE])
