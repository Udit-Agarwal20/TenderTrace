"""The web demo has no access to a workspace, file system or request payload."""

import hashlib
from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .config import cfg
from .db import db
from .extraction import extract
from .model import EMBEDDING, Provider
from .quota import require_free_project
from .verification import compare, similarity, verify

MODEL = "gemini-3.1-flash-lite"
# Page one of the two synthetic Electrical-AMC revisions and sample evidence.
CLAUSES = (
    "Minimum annual turnover: INR 25 lakh for FY 2025-26.",
    "Minimum annual turnover: INR 40 lakh for FY 2025-26.",
)
PROOF = (
    "Annual turnover: INR 32 lakh for FY 2025-26.",
    "GST registration: active. GSTIN: DEMO-GST-001.",
)
APPROVED = CLAUSES + PROOF
REVISION = hashlib.sha256("\n".join(APPROVED).encode()).hexdigest()


class DemoGuard:
    """One pre-reserved generation and one batched embedding, in that order."""

    def __init__(self):
        self.calls = []
        self.exhausted = False

    def check(self, texts, quotes=False):
        if any(text not in APPROVED for text in texts):
            raise ValueError("Unapproved input")

    def cached(self, engine, params, compute):
        # Only the validated, reduced final result may be shared.
        return compute()

    @contextmanager
    def reserve(self, model, allowance, items):
        require_free_project(demo=True)
        expected = [(MODEL, 0), (EMBEDDING, len(APPROVED))]
        limit = cfg.gemini_tpm if model == MODEL else cfg.gemini_embedding_tpm
        if (
            len(self.calls) >= 2
            or (model, items) != expected[len(self.calls)]
            or allowance > limit
        ):
            raise RuntimeError("Demo request limit reached")
        self.calls.append(model)

        def finish(code, response=None):
            self.exhausted = code == 429

        yield finish


def analyze(ai):
    # The client cannot supply a file, a quote, a prompt or a model name.
    ai.prepare(CLAUSES, True)
    ai.embed(APPROVED)
    facts = []
    for name, text in zip(("Turnover.pdf", "GST.pdf"), PROOF, strict=True):
        rows = extract(dict(id=name, name=name, project=None, pages=[text]), None)
        facts.append({**rows[0], "vector": ai.vectors[text]})
    versions = []
    for i, text in enumerate(CLAUSES, 1):
        name = f"Electrical-AMC-v{i}.pdf"
        rows = extract(dict(id=name, name=name, project=True, pages=[text]), ai)
        if (
            len(rows) != 1
            or rows[0]["quote"] != text
            or rows[0]["category"] != "Turnover"
        ):
            raise ValueError("Unverified demo citation")
        row = rows[0]
        best = max(facts, key=lambda f: similarity(row, f))
        checked = verify(row, [best], None)
        versions.append(
            dict(
                row=row,
                status=checked["status"],
                reason=checked["reason"],
                source=best["name"],
                score=round(similarity(row, best), 4),
            )
        )
    changes = compare([versions[0]["row"]], [versions[1]["row"]])
    return dict(
        generated=datetime.now(UTC).isoformat(),
        modified=len(changes) == 1 and changes[0]["kind"] == "Modified",
        versions=[
            dict(
                quote=v["row"]["quote"],
                value=v["row"]["value"],
                name=v["row"]["name"],
                source=v["source"],
                status=v["status"],
                score=v["score"],
                reason=v["reason"]
                if v["status"] in ("Supported", "Insufficient")
                else "Review the cited clause and evidence.",
            )
            for v in versions
        ],
    )


def run_demo(owner):
    guard = DemoGuard()
    try:
        require_free_project(demo=True)
        if cfg.gemini_dimensions != 768 or cfg.max_requests < 2:
            raise RuntimeError()
    except RuntimeError:
        raise HTTPException(
            503, "Live demo unavailable. The rules example is still available."
        ) from None
    ai = Provider(guard, MODEL, demo=True)
    with db(owner) as c:
        decision = c.execute(
            "select trace.begin_demo(%s,%s) as admission",
            (
                "turnover-v1/" + REVISION + "/" + ai.engine,
                min(cfg.demo_daily_limit, cfg.gemini_rpd, cfg.gemini_embedding_rpd),
            ),
        ).fetchone()["admission"]
    mode = decision["mode"]
    if mode == "cached":
        return {"mode": "cached", **decision["result"]}
    if mode == "busy":
        raise HTTPException(
            409,
            "Another demo is running. Check again in a minute for its cached result.",
        )
    if mode != "live":
        raise HTTPException(
            429, "Demo limit reached. Use the rules example or try again later."
        )
    outcome = "failed"
    result = None
    try:
        result = analyze(ai)
        outcome = "done"
    except (ValueError, RuntimeError, KeyError, IndexError, TypeError):
        if guard.exhausted:
            outcome = "quota"
            raise HTTPException(
                429, "Gemini quota unavailable. Try after midnight Pacific time."
            ) from None
        raise HTTPException(
            503,
            "Gemini could not verify this example. The rules comparison remains available.",
        ) from None
    finally:
        ai.close()
        with db(owner) as c:
            saved = c.execute(
                "select trace.finish_demo(%s,%s,%s) as saved",
                (decision["ticket"], outcome, Jsonb(result) if result else None),
            ).fetchone()["saved"]
    if not saved:
        raise HTTPException(503, "The demo session expired. Try again later.")
    return {"mode": "live", **result}
