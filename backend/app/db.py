from contextlib import contextmanager
from uuid import UUID

import httpx
import psycopg
from psycopg.rows import dict_row

from .config import ROOT, cfg


def init():
    if cfg.local:
        from pgserver import get_server

        pg = (cfg.data / "pg").resolve()
        pg.mkdir(parents=True, exist_ok=True, mode=0o700)
        cfg.database_url = get_server(pg).get_uri()
        with connect() as c:
            for migration in ("001_core.sql", "003_ai_quota.sql", "004_live_demo.sql"):
                c.execute((ROOT / "supabase/migrations" / migration).read_text())
            c.execute("""create table if not exists trace.accounts(id uuid primary key, email text unique, password text);
   create table if not exists trace.sessions(token text primary key, owner uuid references trace.accounts(id), expires timestamptz default now()+interval '7 days')""")
    elif not all([cfg.database_url, cfg.supabase_url, cfg.supabase_key]):
        raise RuntimeError(
            "Configure Supabase or explicitly enable LOCAL for development"
        )


def connect():
    return psycopg.connect(
        cfg.database_url,
        connect_timeout=8,
        row_factory=dict_row,
        prepare_threshold=None,
    )


@contextmanager
def db(owner):
    with connect() as c:
        c.execute("set local role trace_api")
        c.execute("set local search_path=trace,pg_catalog")
        c.execute("select set_config('trace.owner',%s,true)", (str(UUID(str(owner))),))
        yield c


def headers():
    # New sb_secret keys are API keys, not user JWTs. Legacy service-role
    # JWTs still need the Authorization header for Storage.
    result = {"apikey": cfg.supabase_key}
    if not cfg.supabase_key.startswith("sb_secret_"):
        result["Authorization"] = f"Bearer {cfg.supabase_key}"
    return result


def file(owner, doc, method="GET", data=None):
    key = f"{UUID(str(owner))}/{UUID(str(doc))}.pdf"
    if cfg.local:
        path = cfg.data / "private" / key
        if method == "POST":
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(data)
        elif method == "DELETE":
            path.unlink(missing_ok=True)
        else:
            return path.read_bytes()
    else:
        r = httpx.request(
            method,
            f"{cfg.supabase_url}/storage/v1/object/tendertrace/{key}",
            headers={**headers(), "Content-Type": "application/pdf"},
            content=data,
            timeout=30,
        )
        r.raise_for_status()
        return r.content
