import os
import tempfile
from pathlib import Path

os.environ["LOCAL"] = "true"
from fastapi.testclient import TestClient

from app.config import ROOT, cfg
from app.main import app


def test_journey():
    with tempfile.TemporaryDirectory(dir="/tmp") as folder:
        cfg.data = Path(folder)
        from pgserver import get_server

        (cfg.data / "pg").mkdir()
        server = get_server((cfg.data / "pg").resolve())
        with TestClient(app) as client:
            assert client.get("/state").status_code in (401, 403)
            assert client.get("/health").json()["local"]

            def login(email):
                token = client.post(
                    "/local",
                    json={"email": email, "password": "long-example", "signup": True},
                ).json()["token"]
                return {"Authorization": "Bearer " + token}

            first = login("a@test.invalid")
            second = login("b@test.invalid")
            client.headers.update(first)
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
            assert client.delete("/documents/" + doc).status_code == 200
            assert not client.get("/state").json()["runs"]
            assert client.delete("/local").status_code == 200
            assert client.get("/state").status_code == 401
        server.cleanup()
