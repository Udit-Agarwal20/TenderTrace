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
    # Preserve public sample URLs across regenerations for the same source names.
    previous = out / "state.json"
    if previous.exists():
        from uuid import UUID

        old = json.loads(previous.read_text())
        ids = {d["name"]: str(UUID(d["id"])) for d in old["documents"]}
        reports = {r["document"]: str(UUID(r["id"])) for r in old["runs"]}
    else:
        ids, reports = {}, {}
    replacements = {d["id"]: ids.get(d["name"], d["id"]) for d in s["documents"]}
    for r in s["runs"]:
        print(r["phase"], [(x["category"], x["status"]) for x in r["results"] or []])
        assert r["phase"] == "Ready"
        public_id = reports.get(replacements[r["document"]], r["id"])
        replacements[r["id"]] = public_id
        (out / (public_id + ".csv")).write_bytes(
            client.get("/runs/" + r["id"] + "/report").content
        )
    for d in s["documents"]:
        shutil.copyfile(
            ROOT / "demo" / d["name"], out / (replacements[d["id"]] + ".pdf")
        )
    s["provider_available"] = False
    payload = json.dumps(s)
    for generated, public in replacements.items():
        payload = payload.replace(generated, public)
    previous.write_text(payload)
