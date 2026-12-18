"""Durable, prepaid per-attempt evaluation accounting. No keys or prompt text."""

import sqlite3
from contextlib import closing, contextmanager
from decimal import Decimal
from pathlib import Path

from app.config import cfg
from app.model import token_allowance


class Budget:
    def __init__(self, path: Path, limit_usd: str):
        self.limit = int(Decimal(limit_usd) * 1_000_000_000)
        if self.limit <= 0:
            raise ValueError("A positive evaluation budget is required")
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = path
        with closing(sqlite3.connect(path)) as c:
            c.execute("""create table if not exists attempts
            (id integer primary key, endpoint text, reserved integer, cost integer,
            input integer, output integer, model text, status integer)""")

    def summary(self):
        with closing(sqlite3.connect(self.path)) as c:
            total, count, unknown, settled, inputs, outputs, embeddings = c.execute("""
                select coalesce(sum(coalesce(cost,reserved)),0),
                       count(*),count(*)-count(cost),coalesce(sum(cost),0),
                       coalesce(sum(input) filter(where endpoint='chat/completions'),0),
                       coalesce(sum(output),0),
                       coalesce(sum(input) filter(where endpoint='embeddings'),0)
                from attempts""").fetchone()
        return {
            "cumulative_usd_including_reserves": total / 1e9,
            "estimated_usd_from_reported_usage": settled / 1e9,
            "reported_tokens": {
                "input": inputs,
                "output": outputs,
                "embedding": embeddings,
            },
            "attempts": count,
            "unsettled": unknown,
        }

    @contextmanager
    def reserve(self, path, payload):
        if (cfg.ai_base.rstrip("/"), cfg.ai_model, cfg.embed_model) != (
            "https://api.openai.com/v1",
            "gpt-4.1-mini",
            "text-embedding-3-small",
        ):
            raise ValueError("Verify rates before using other models")
        emb = path == "embeddings"
        rate = 20 if emb else 400  # nanodollars per token
        output = payload.get("max_completion_tokens", 0)
        bound = rate * (token_allowance(payload) - output) + 1600 * output
        with closing(sqlite3.connect(self.path)) as c:
            with c:
                c.execute("begin immediate")
                used = c.execute(
                    "select coalesce(sum(coalesce(cost,reserved)),0) from attempts"
                ).fetchone()[0]
                if used + bound > self.limit:
                    raise RuntimeError("Evaluation budget exhausted before request")
                ident = c.execute(
                    "insert into attempts(endpoint,reserved) values(?,?)", (path, bound)
                ).lastrowid

            def settle(response):
                usage = response.get("usage") or {}
                prompt = usage.get("prompt_tokens")
                completion = 0 if emb else usage.get("completion_tokens")
                if (
                    not isinstance(prompt, int)
                    or not isinstance(completion, int)
                    or min(prompt, completion) < 0
                ):
                    raise RuntimeError(
                        "Usage unavailable. Stopped with full reservation."
                    )
                actual = rate * prompt + 1600 * completion
                with c:
                    c.execute(
                        "update attempts set cost=?,input=?,output=?,model=?,status=200 where id=?",
                        (actual, prompt, completion, response.get("model"), ident),
                    )
                if actual > bound:
                    raise RuntimeError(
                        "Unexpected token count. Review the reservation."
                    )

            yield settle
