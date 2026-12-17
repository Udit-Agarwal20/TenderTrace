"""Build the read-only hosted demo from synthetic sources only."""

import json
import shutil

from fastapi.testclient import TestClient

from app.config import ROOT, cfg
from app.main import app

assert cfg.local
out = ROOT / "frontend/public/sample"
out.mkdir(parents=True, exist_ok=True)
with TestClient(app) as client:
    token = client.post("/sample").json()["token"]
    client.headers["Authorization"] = "Bearer " + token
    s = client.get("/state").json()
    for r in s["runs"]:
        print(r["phase"], [(x["category"], x["status"]) for x in r["results"] or []])
        assert r["phase"] == "Ready"
        (out / (r["id"] + ".csv")).write_bytes(
            client.get("/runs/" + r["id"] + "/report").content
        )
    for d in s["documents"]:
        shutil.copyfile(ROOT / "demo" / d["name"], out / (d["id"] + ".pdf"))
    (out / "state.json").write_text(json.dumps(s))
