"""Unbilled Gemini project only. This ledger never opens the old dollar ledger."""

import hashlib
import json
import sqlite3
import time
import uuid
from contextlib import closing, contextmanager
from datetime import datetime
from zoneinfo import ZoneInfo

from app.config import cfg
from app.model import EMBEDDING, MODELS
from app.quota import require_free_project

PACIFIC = ZoneInfo("America/Los_Angeles")


def limits(model):
    if model == EMBEDDING:
        return (
            cfg.gemini_embedding_rpm,
            cfg.gemini_embedding_tpm,
            cfg.gemini_embedding_rpd,
        )
    if model not in MODELS:
        raise ValueError("Unsupported Gemini model")
    return cfg.gemini_rpm, cfg.gemini_tpm, cfg.gemini_rpd


def day(ts):
    return datetime.fromtimestamp(ts, PACIFIC).date().isoformat()


class Budget:
    def __init__(self, directory, pages, *, cache=True, replay=False):
        self.replay = replay

        self.cache_enabled = cache
        self.cache_hits = 0
        self.run = uuid.uuid4().hex
        self.pages = frozenset(pages)
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = directory / "gemini-free.sqlite"
        with closing(sqlite3.connect(self.path)) as c:
            c.execute("""create table if not exists calls(
                id integer primary key, run text, started real, day text, model text,
                reserved integer, items integer, status integer, latency_ms integer,
                input integer, output integer, thoughts integer, embedding integer,
                version text)""")

            c.execute("""create table if not exists fixture_cache(
                key text primary key, result text not null)""")

    def cached(self, engine, params, compute):
        if not self.cache_enabled:
            return compute()
        # Local synthetic/licensed results only, keyed by the complete engine and input.
        key = hashlib.sha256(
            json.dumps([engine, params], sort_keys=True).encode()
        ).hexdigest()
        with closing(sqlite3.connect(self.path)) as c:
            row = c.execute(
                "select result from fixture_cache where key=?", (key,)
            ).fetchone()
            if row:
                self.cache_hits += 1
                return json.loads(row[0])
            if self.replay:
                raise RuntimeError(
                    "No cached result for this engine and input. Offline replay stopped."
                )
            value = compute()
            with c:
                c.execute(
                    "insert or ignore into fixture_cache values(?,?)",
                    (key, json.dumps(value, allow_nan=False)),
                )
            return value

    def check(self, texts, quotes=False):
        for text in texts:
            if not text or not (
                text in self.pages or (quotes and any(text in p for p in self.pages))
            ):
                raise ValueError("Input outside approved benchmark corpus")

    def admit(self, c, model, allowance, items):
        rpm, tpm, rpd = limits(model)
        if allowance > tpm:
            raise RuntimeError("Request exceeds local Gemini TPM limit")
        with c:
            c.execute("begin immediate")
            now = time.time()
            today = day(now)
            if (
                c.execute(
                    "select count(*) from calls where run=?", (self.run,)
                ).fetchone()[0]
                >= cfg.max_requests
            ):
                raise RuntimeError("Evaluation request ceiling reached")
            if (
                c.execute(
                    "select count(*) from calls where model=? and day=?", (model, today)
                ).fetchone()[0]
                >= rpd
            ):
                raise RuntimeError(
                    "Local daily quota reached. Check AI Studio after midnight Pacific"
                )
            recent = c.execute(
                """select count(*), coalesce(sum(reserved),0),min(started)
             from calls where model=? and started>?""",
                (model, now - 60),
            ).fetchone()
            if recent[0] >= rpm or recent[1] + allowance > tpm:
                return None, max(0.1, recent[2] + 60.1 - now)
            ident = c.execute(
                """insert into calls(run,started,day,model,reserved,items)
                values(?,?,?,?,?,?)""",
                (self.run, now, today, model, allowance, items),
            ).lastrowid
            return ident, 0

    @contextmanager
    def reserve(self, model, allowance, items=0):
        if self.replay:
            raise RuntimeError("Offline replay cannot send requests")
        require_free_project()
        with closing(sqlite3.connect(self.path)) as c:
            while True:
                ident, wait = self.admit(c, model, allowance, items)
                if ident:
                    break
                time.sleep(wait)
            start = time.monotonic()

            def finish(status, response=None):
                usage = getattr(response, "usage_metadata", None)
                prompt = getattr(usage, "prompt_token_count", None)
                output = getattr(usage, "candidates_token_count", None)
                thoughts = getattr(usage, "thoughts_token_count", None)
                embedding = None
                if model == EMBEDDING:
                    embedding = prompt
                    prompt = None
                    stats = (
                        [
                            getattr(v.statistics, "token_count", None)
                            for v in response.embeddings or []
                        ]
                        if response
                        else []
                    )
                    if embedding is None and stats and None not in stats:
                        embedding = sum(stats)
                version = getattr(response, "model_version", None)
                with c:
                    c.execute(
                        """update calls set status=?, latency_ms=?,input=?,output=?,
                        thoughts=?,embedding=?,version=? where id=?""",
                        (
                            status,
                            round((time.monotonic() - start) * 1000),
                            prompt,
                            output,
                            thoughts,
                            embedding,
                            version,
                            ident,
                        ),
                    )

            yield finish

    def summary(self):
        with closing(sqlite3.connect(self.path)) as c:
            c.row_factory = sqlite3.Row
            today = day(time.time())
            data = {}
            for row in c.execute(
                """select model,count(*) as requests,
                sum(status is 200) as responses, sum(items) as embedding_inputs,
                sum(input) as input_tokens, sum(output) as output_tokens,
                sum(thoughts) as thinking_tokens,sum(embedding) as embedding_tokens,
                sum(case when coalesce(input,embedding) is null then 1 else 0 end) as requests_without_input_usage,
                sum(latency_ms) as response_ms,group_concat(distinct version) as versions
                from calls where run=? group by model""",
                (self.run,),
            ):
                model = row["model"]
                rpm, tpm, rpd = limits(model)
                used = c.execute(
                    "select count(*) from calls where model=? and day=?", (model, today)
                ).fetchone()[0]
                data[model] = dict(row) | dict(
                    local_rpm=rpm, local_tpm=tpm, local_rpd=rpd, used_today=used
                )
            return {
                "pacific_day": today,
                "automatic_retries": 0,
                "cached_batches": self.cache_hits,
                "models": data,
            }
