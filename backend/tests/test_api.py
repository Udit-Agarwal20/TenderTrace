import os
import tempfile
from pathlib import Path

os.environ["LOCAL"] = "true"
from fastapi.testclient import TestClient

from app.config import ROOT, cfg
from app.main import app


def test_journey(monkeypatch):
    # A stale environment toggle or legacy opt-in must never expose the free API.
    from pydantic import SecretStr

    monkeypatch.setattr(cfg, "ai_enabled", True)
    monkeypatch.setattr(cfg, "gemini_api_key", SecretStr("test-only"))
    monkeypatch.setattr(cfg, "gemini_free_tier_confirmed", True)
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        cfg.data = Path(folder)
        from pgserver import get_server

        (cfg.data / "pg").mkdir()
        server = get_server((cfg.data / "pg").resolve())
        with TestClient(app) as client:
            assert client.get("/state").status_code in (401, 403)
            assert client.get("/health").json()["local"]
            assert not client.get("/health").json()["provider"]

            def login(email):
                token = client.post(
                    "/local",
                    json={"email": email, "password": "long-example", "signup": True},
                ).json()["token"]
                return {"Authorization": "Bearer " + token}

            invalid = client.post(
                "/local", json={"email": "a@test.invalid", "password": "private"}
            )
            assert invalid.status_code == 422 and "private" not in invalid.text
            first = login("a@test.invalid")
            second = login("b@test.invalid")
            client.headers.update(first)
            assert (
                client.patch(
                    "/profile", json={"company": "Test", "category": "C", "ai": True}
                ).status_code
                == 422
            )
            pid = client.post("/projects", json={"name": "AMC"}).json()["id"]

            def upload(name, tender=False):
                return client.post(
                    "/documents",
                    params={"project": pid} if tender else {},
                    files={
                        "pdf": (
                            name + ".pdf",
                            (ROOT / "demo" / (name + ".pdf")).read_bytes(),
                            "application/pdf",
                        )
                    },
                )

            assert (
                client.post(
                    "/documents", files={"pdf": ("fake.pdf", b"bad", "application/pdf")}
                ).status_code
                == 422
            )
            for name in ["ISO", "Experience", "Turnover", "GST"]:
                resp = upload(name)
                assert resp.status_code == 201
            doc = resp.json()["id"]
            assert upload("GST").status_code == 409
            assert client.get("/documents/" + doc).content.startswith(b"%PDF")
            for v in [1, 2]:
                assert upload("Electrical-AMC-v" + str(v), True).status_code == 201
            assert client.get("/progress").json() == {}
            new, old = client.get("/state").json()["runs"]
            assert new["phase"] == old["phase"] == "Ready"
            assert [x["status"] for x in old["results"]] == [
                "Supported",
                "Supported",
                "Supported",
                "Expired",
                "Missing",
                "Review",
            ]
            assert new["results"][0]["status"] == "Insufficient"
            assert {x["after"]["category"] for x in new["changes"]} == {
                "Deadline",
                "Turnover",
            }
            path = "/runs/" + new["id"]
            assert "Insufficient" in client.get(path + "/report").text
            assert (
                client.patch(
                    path + "/4", json={"note": "Documented exception", "exempt": True}
                ).status_code
                == 200
            )
            assert "Not applicable" in client.get(path + "/report").text
            assert client.post("/projects/" + pid + "/analyze").status_code == 202
            assert len(client.get("/state").json()["runs"]) == 3
            client.headers.update(second)
            assert client.get("/state").json()["projects"] == []
            assert client.get("/documents/" + doc).status_code == 404
            assert client.get(path + "/report").status_code == 404
            assert client.delete("/documents/" + doc).status_code == 404
            assert upload("GST", True).status_code == 404
            client.headers.update(first)
            assert client.delete("/documents/" + new["document"]).status_code == 200
            assert [r["id"] for r in client.get("/state").json()["runs"]] == [old["id"]]
            assert client.delete("/documents/" + doc).status_code == 200
            assert not client.get("/state").json()["runs"]
            assert client.delete("/local").status_code == 200
            assert client.get("/state").status_code == 401
        server.cleanup()


def test_hosted_schema_with_local_stubs(monkeypatch):
    """Run the actual migration against minimal equivalents of platform tables."""
    from uuid import uuid4

    import pytest
    from pgserver import get_server
    from psycopg import errors

    from app.db import connect, db

    with tempfile.TemporaryDirectory(dir="/tmp") as directory:
        server = get_server(Path(directory).resolve())
        try:
            monkeypatch.setattr(cfg, "database_url", server.get_uri())
            a, b = uuid4(), uuid4()
            with connect() as c:
                c.execute("""create schema auth;create table auth.users(id uuid primary key,email text);
                create schema storage;create table storage.buckets(id text primary key,name text,public bool,file_size_limit bigint,allowed_mime_types text[])""")
                for sql in sorted((ROOT / "supabase/migrations").glob("*.sql")):
                    c.execute(sql.read_text())
                assert c.execute(
                    "select public from storage.buckets where id='tendertrace'"
                ).fetchone() == {"public": False}
                c.execute("insert into auth.users(id) values(%s),(%s)", (a, b))
            with db(a) as c:
                c.execute("insert into workspaces(owner) values(%s)", (a,))
            with db(b) as c:
                assert c.execute("select * from workspaces").fetchall() == []
                assert (
                    c.execute("delete from workspaces where owner=%s", (a,)).rowcount
                    == 0
                )
            with pytest.raises(errors.InsufficientPrivilege), db(b) as c:
                c.execute(
                    "insert into projects(owner,name) values(%s,'forbidden')", (a,)
                )
            from concurrent.futures import ThreadPoolExecutor

            from fastapi import HTTPException
            from pydantic import SecretStr

            from app.quota import WorkspaceQuota, token_allowance

            monkeypatch.setattr(cfg, "ai_enabled", True)
            monkeypatch.setattr(cfg, "gemini_api_key", SecretStr("test-only"))
            monkeypatch.setattr(cfg, "ai_daily_attempts", 2)
            monkeypatch.setattr(cfg, "ai_daily_tokens", token_allowance({}) * 2)
            monkeypatch.setattr(cfg, "ai_service_daily_tokens", token_allowance({}) * 3)
            with db(a) as c:
                c.execute("update workspaces set ai=true")
            with db(b) as c:
                c.execute("insert into workspaces(owner) values(%s)", (b,))

            def attempt(owner):
                try:
                    with WorkspaceQuota(owner).reserve("embeddings", {}):
                        return True
                except HTTPException as e:
                    assert e.status_code == 429
                    return False

            assert not attempt(b)
            with ThreadPoolExecutor(max_workers=4) as workers:
                assert sum(workers.map(attempt, [a] * 6)) == 2
            with db(b) as c:
                assert c.execute("select * from ai_usage").fetchall() == []
                c.execute("update workspaces set ai=true")
            assert attempt(b) and not attempt(b)
            with db(a) as c:
                assert (
                    c.execute("select attempts from ai_usage").fetchone()["attempts"]
                    == 2
                )
        finally:
            server.cleanup()


def test_supabase_service_headers(monkeypatch):
    from app.db import headers

    monkeypatch.setattr(cfg, "supabase_key", "sb_secret_test")
    assert headers() == {"apikey": "sb_secret_test"}
    monkeypatch.setattr(cfg, "supabase_key", "legacy-test")
    assert headers()["Authorization"] == "Bearer legacy-test"


def test_cors_origin_allowlist():
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.testclient import TestClient

    from app.config import Settings

    settings = Settings(
        origin=" https://tendertrace.uditagarwal.tech/ , *, https://tendertrace-chi.vercel.app "
    )
    assert settings.origins == [
        "https://tendertrace.uditagarwal.tech",
        "https://tendertrace-chi.vercel.app",
    ]
    probe = FastAPI()
    probe.add_middleware(
        CORSMiddleware,
        allow_origins=settings.origins,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @probe.get("/health")
    def health():
        return {"ok": True}

    client = TestClient(probe)
    for allowed in settings.origins:
        res = client.get("/health", headers={"Origin": allowed})
        assert res.headers.get("access-control-allow-origin") == allowed
    disallowed = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in disallowed.headers
