from concurrent.futures import ThreadPoolExecutor
from threading import Event

import pytest
from fastapi.testclient import TestClient
from google.genai import types
from pydantic import SecretStr

from app.config import ROOT, cfg
from app.db import connect
from app.extraction import baseline
from app.live_demo import APPROVED, CLAUSES, MODEL, PROOF, DemoGuard
from app.main import app
from app.model import EMBEDDING, Batch, PageExtraction, Provider
from app.parser import parse


def test_approved_sources():
    for text, name in zip(
        APPROVED,
        ("Electrical-AMC-v1", "Electrical-AMC-v2", "Turnover", "GST"),
        strict=True,
    ):
        assert text in parse((ROOT / "demo" / (name + ".pdf")).read_bytes())[0]
    with pytest.raises(ValueError):
        DemoGuard().check([*CLAUSES, "Private file"], quotes=True)


@pytest.fixture
def website(monkeypatch):
    import tempfile

    from pgserver import get_server

    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        from pathlib import Path

        data = Path(folder)
        monkeypatch.setattr(cfg, "data", data)
        monkeypatch.setattr(cfg, "local", True)
        monkeypatch.setattr(cfg, "ai_enabled", False)
        monkeypatch.setattr(cfg, "live_demo", True)
        monkeypatch.setattr(cfg, "live_evaluation", False)
        monkeypatch.setattr(cfg, "gemini_free_tier_confirmed", True)
        monkeypatch.setattr(cfg, "gemini_api_key", SecretStr("test-only"))
        monkeypatch.setattr(cfg, "demo_daily_limit", 1)
        (data / "pg").mkdir()
        server = get_server((data / "pg").resolve())
        try:
            with TestClient(app) as client:

                def login(name):
                    token = client.post(
                        "/local",
                        json=dict(
                            email=name + "@example.invalid",
                            password="test-password",
                            signup=True,
                        ),
                    ).json()["token"]
                    return {"Authorization": "Bearer " + token}

                yield client, login("first"), login("second")
        finally:
            server.cleanup()


def test_demo_route(website, monkeypatch):
    client, a, b = website
    path = "/demo/turnover"
    calls = []
    started = Event()
    release = Event()

    class Models:
        def generate_content(self, model, contents, config):
            import json

            assert model == MODEL and [x["text"] for x in json.loads(contents)] == list(
                CLAUSES
            )
            calls.append(model)
            started.set()
            assert release.wait(8)
            batch = Batch(
                pages=[
                    PageExtraction(page_index=i, items=list(baseline(text, True)))
                    for i, text in enumerate(CLAUSES)
                ]
            )
            return types.GenerateContentResponse.model_validate(
                {
                    "candidates": [
                        {
                            "finishReason": "STOP",
                            "content": {"parts": [{"text": batch.model_dump_json()}]},
                        }
                    ]
                }
            )

        def embed_content(self, model, contents, config):
            assert model == EMBEDDING and tuple(contents) == APPROVED
            calls.append(model)
            return types.EmbedContentResponse(
                embeddings=[
                    types.ContentEmbedding(
                        values=([0, 1] if text == PROOF[1] else [1, 0]) + [0] * 766
                    )
                    for text in contents
                ]
            )

    monkeypatch.setattr(Provider, "_connect", lambda self: Models())
    assert client.post(path).status_code in (401, 403)
    assert client.post(path + "?text=private", headers=a).status_code == 400
    assert client.post(path, headers=a, json={"doc": "private"}).status_code == 400
    assert (
        client.post(
            path, headers=a, files={"pdf": ("test.pdf", b"private")}
        ).status_code
        == 400
    )
    monkeypatch.setattr(cfg, "gemini_free_tier_confirmed", False)
    assert client.post(path, headers=a).status_code == 503
    monkeypatch.setattr(cfg, "gemini_free_tier_confirmed", True)
    assert not calls
    with ThreadPoolExecutor() as pool:
        first = pool.submit(client.post, path, headers=a)
        assert started.wait(5)
        assert client.post(path, headers=b).status_code == 409
        release.set()
        live = first.result().json()
    assert live["mode"] == "live" and live["modified"]
    assert [v["status"] for v in live["versions"]] == ["Supported", "Insufficient"]
    assert client.post(path, headers=b).json() == {**live, "mode": "cached"}
    for _ in range(5):
        assert client.post(path, headers=b).status_code == 200
    assert client.post(path, headers=b).status_code == 429
    assert client.post(path, headers=a).status_code == 200
    assert calls == [MODEL, EMBEDDING]


def test_failed_demo_keeps_reservation(website, monkeypatch):
    client, a, b = website

    def fail(*args):
        raise RuntimeError("Private provider details")

    monkeypatch.setattr(Provider, "_connect", fail)
    resp = client.post("/demo/turnover", headers=a)
    assert resp.status_code == 503 and "Private" not in resp.text
    with connect() as c:
        c.execute(
            "update trace.demo_events set started=greatest(date_trunc('day',now(),'America/Los_Angeles'), now()-interval '6 minutes')"
        )
    assert client.post("/demo/turnover", headers=b).status_code == 429
