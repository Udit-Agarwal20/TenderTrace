"""Charge a conservative token allowance before every API attempt, including retries."""

from contextlib import contextmanager
from uuid import UUID

from fastapi import HTTPException

from .config import cfg
from .db import db
from .model import token_allowance


class WorkspaceQuota:
    def __init__(self, owner: UUID):
        self.owner = owner

    @contextmanager
    def reserve(self, path, payload):
        if not cfg.ai_enabled or not cfg.ai_key:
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
