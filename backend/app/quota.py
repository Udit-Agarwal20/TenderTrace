"""Charge a conservative token allowance before every API attempt, including retries."""

from contextlib import contextmanager
from uuid import UUID

from fastapi import HTTPException

from .config import cfg
from .db import db


def token_allowance(payload):
    import json

    return (
        len(json.dumps(payload, ensure_ascii=True).encode())
        + 1024
        + payload.get("max_output_tokens", 0)
    )


def require_free_project(*, demo=False):
    if not cfg.gemini_api_key.get_secret_value().strip():
        raise RuntimeError("Set GEMINI_API_KEY in backend/.env")
    if not cfg.gemini_free_tier_confirmed or not (
        cfg.live_demo if demo else cfg.live_evaluation
    ):
        raise RuntimeError(
            "Confirm an unbilled project and explicitly enable live evaluation"
        )
    if cfg.ai_enabled:
        raise RuntimeError("Keep AI_ENABLED=false for free-tier evaluation")


class WorkspaceQuota:
    def __init__(self, owner: UUID):
        self.owner = owner

    @contextmanager
    def reserve(self, path, payload):
        if not cfg.ai_enabled or not cfg.gemini_api_key.get_secret_value():
            raise HTTPException(503, "AI processing is disabled")
        with db(self.owner) as c:
            allowed = c.execute(
                "select trace.reserve_ai(%s,%s,%s,%s) as allowed",
                (
                    token_allowance(payload),
                    cfg.ai_daily_attempts,
                    cfg.ai_daily_tokens,
                    cfg.ai_service_daily_tokens,
                ),
            ).fetchone()["allowed"]
        if not allowed:
            raise HTTPException(
                429,
                "AI limit reached or consent withdrawn. Check settings or try after midnight UTC.",
            )
        # No refunds. An interrupted request may still be billed upstream.
        yield lambda _: None
