import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from uuid import UUID, uuid4

import httpx
import psycopg
from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from .auth import digest, router, session, user
from .config import ROOT, cfg
from .db import connect, db, file, init
from .extraction import extract
from .jobs import engine, enqueue, process, provider
from .live_demo import run_demo
from .parser import parse_upload
from .reports import export
from .schemas import Workspace
from .verification import clean


@asynccontextmanager
async def lifespan(app):
    init()
    yield


app = FastAPI(title="TenderTrace", lifespan=lifespan)
Owner = Annotated[UUID, Depends(user)]
visits = defaultdict(deque)


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.url.path == "/health":
        return await call_next(request)
    ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    if len(visits) > 2048:
        for key in list(visits):
            if not visits[key] or visits[key][-1] < now - 60:
                del visits[key]
    queue = visits[ip]
    while queue and queue[0] < now - 60:
        queue.popleft()
    if len(queue) >= 180:
        return JSONResponse({"detail": "Too many requests. Retry shortly."}, 429)
    queue.append(now)
    if request.method in ("POST", "PUT", "PATCH"):
        size = request.headers.get("content-length", "")
        if not size.isdigit() or int(size) > cfg.max_mb * 1024**2 + 65536:
            return JSONResponse({"detail": "Check file size."}, 413)
    r = await call_next(request)
    r.headers.update(
        {"Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff"}
    )
    return r


app.add_middleware(
    CORSMiddleware,
    allow_origins=[cfg.origin],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, exc):
    # FastAPI's default detail includes the original input, including passwords.
    return JSONResponse(
        {"detail": "Invalid request. Check required fields, formats and length."}, 422
    )


@app.exception_handler(httpx.HTTPError)
@app.exception_handler(psycopg.Error)
def unavailable(request, exc):
    return JSONResponse(
        {"detail": "Service unavailable. Check connection and retry."}, 503
    )


@app.get("/health")
def health() -> dict:
    with connect() as c:
        c.execute("select 1")
    return {
        "ok": True,
        "local": cfg.local,
        "provider": False,
    }


@app.post("/demo/turnover")
async def turnover_demo(owner: Owner, request: Request) -> dict:
    from starlette.concurrency import run_in_threadpool

    if request.scope["query_string"] or await request.body():
        raise HTTPException(400, "This demo accepts no inputs.")
    return await run_in_threadpool(run_demo, owner)


def require(row):
    if not row:
        raise HTTPException(404, "Record not found")
    return row


def ensure(c, owner):
    c.execute(
        "insert into workspaces(owner) values(%s) on conflict do nothing", (owner,)
    )


def snapshot(owner):
    with db(owner) as c:
        ensure(c, owner)
        workspace = c.execute(
            "select company,category,false as ai from workspaces"
        ).fetchone()
        projects = c.execute(
            "select id,name,archived,created from projects order by created desc"
        ).fetchall()
        docs = c.execute(
            """select id,name,project,created,engine,jsonb_array_length(pages) as count,case when project is null then
            (select jsonb_agg(f - 'vector') from jsonb_array_elements(fields) as f) end as fields from documents order by created desc"""
        ).fetchall()
        for d in docs:
            d["fields"] = (
                [clean(x) for x in d["fields"] or []] if not d["project"] else []
            )
        runs = c.execute(
            """select id,project,document,created,phase,engine,previous,results,changes from runs order by created desc"""
        ).fetchall()
        with connect() as account_db:
            table = "trace.accounts" if cfg.local else "auth.users"
            account = account_db.execute(
                f"select email from {table} where id=%s", (owner,)
            ).fetchone()
        return dict(
            account=account and account["email"],
            profile=workspace,
            provider_available=False,
            projects=projects,
            documents=docs,
            runs=runs,
        )


@app.get("/progress")
def progress(owner: Owner) -> dict[UUID, str]:
    # Only return active job phases. Pollers fetch a snapshot when these change.
    with db(owner) as c:
        return {
            row["id"]: row["phase"]
            for row in c.execute(
                """select id,phase from runs where phase not in ('Ready','Failed')
              and updated>now()-interval '15 minutes'"""
            )
        }


@app.get("/state", response_model=Workspace)
def state(owner: Owner) -> dict:
    return snapshot(owner)


Name = Annotated[str, Field(min_length=1, max_length=125, pattern=r"\S")]


class Profile(BaseModel):
    company: Name
    category: Name
    ai: bool


@app.patch("/profile")
def profile(owner: Owner, p: Profile) -> dict:
    if p.ai:
        raise HTTPException(
            422, "Workspace AI is disabled. Uploads are processed locally."
        )
    with db(owner) as c:
        ensure(c, owner)
        c.execute(
            "update workspaces set company=%s,category=%s,ai=%s",
            (p.company, p.category, p.ai),
        )
    return {}


class Project(BaseModel):
    name: Name
    archived: bool = False


@app.post("/projects", status_code=201)
def create(owner: Owner, p: Project) -> dict:
    with db(owner) as c:
        ensure(c, owner)
        return c.execute(
            "insert into projects(owner,name) values(%s,%s) returning id",
            (owner, p.name),
        ).fetchone()


@app.patch("/projects/{pid}")
def update(owner: Owner, pid: UUID, p: Project) -> dict:
    with db(owner) as c:
        return require(
            c.execute(
                "update projects set name=%s,archived=%s where id=%s returning id",
                (p.name, p.archived, pid),
            ).fetchone()
        )


def available(c, project):
    require(
        c.execute(
            "select id from projects where id=%s for update", (project,)
        ).fetchone()
    )
    if c.execute(
        """select id from runs where project=%s and phase not in ('Ready','Failed')
      and updated>now()-interval '15 minutes'""",
        (project,),
    ).fetchone():
        raise HTTPException(
            409,
            "Wait for the active analysis to finish before submitting another version.",
        )
    c.execute(
        """update runs set phase='Failed',updated=now() where project=%s and phase not in ('Ready','Failed')""",
        (project,),
    )


def ingest(owner, name, raw, project=None, start=False):
    checksum = digest(raw)
    with db(owner) as c:
        ensure(c, owner)
        if project:
            available(c, project)
        if c.execute(
            "select 1 from documents where project is not distinct from %s and digest=%s",
            (project, checksum),
        ).fetchone():
            raise HTTPException(409, "This PDF already exists here.")
        ai = provider(c)
    try:
        pages = parse_upload(raw)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e
    doc = uuid4()
    if not project:
        try:
            fields = extract(
                dict(id=doc, project=None, name=name[:180], pages=pages), ai
            )
        except RuntimeError as exc:
            raise HTTPException(
                503, "AI processing unavailable. Check the provider account."
            ) from exc
        except (ValueError, TimeoutError) as exc:
            raise HTTPException(
                422, "Could not validate extracted fields. Check PDF and retry."
            ) from exc
    try:
        with db(owner) as c:
            if project:
                available(c, project)
            c.execute(
                "insert into documents(owner,id,project,name,digest,pages) values(%s,%s,%s,%s,%s,%s)",
                (owner, doc, project, name[:180], checksum, Jsonb(pages)),
            )
            if not project:
                c.execute(
                    "update documents set fields=%s,engine=%s where id=%s",
                    (Jsonb(fields), engine(ai), doc),
                )
            run = enqueue(c, project, doc) if project and start else None
            file(owner, doc, "POST", raw)
    except psycopg.errors.UniqueViolation as e:
        raise HTTPException(409, "This PDF already exists here.") from e
    return doc, run


@app.post("/documents", status_code=201)
def upload(
    owner: Owner, pdf: UploadFile, tasks: BackgroundTasks, project: UUID | None = None
) -> dict:
    if pdf.content_type != "application/pdf" or not (
        pdf.filename or ""
    ).lower().endswith(".pdf"):
        raise HTTPException(415, "PDF required")
    doc, run = ingest(
        owner,
        Path(pdf.filename).name,
        pdf.file.read(cfg.max_mb * 1024**2 + 1),
        project,
        start=True,
    )
    if run:
        tasks.add_task(process, owner, run)
    return {"id": doc}


@app.get("/documents/{doc}")
def preview(owner: Owner, doc: UUID):
    with db(owner) as c:
        require(c.execute("select id from documents where id=%s", (doc,)).fetchone())
    return Response(
        file(owner, doc),
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'inline; filename="source.pdf"',
            "Content-Security-Policy": "sandbox",
        },
    )


@app.delete("/documents/{doc}")
def remove(owner: Owner, doc: UUID) -> dict:
    with db(owner) as c:
        row = require(
            c.execute(
                "delete from documents where id=%s returning project,created", (doc,)
            ).fetchone()
        )
        # Snapshots contain source quotes and amendment history.
        if row["project"]:
            c.execute(
                "delete from runs where project=%s and created>=%s",
                (row["project"], row["created"]),
            )
        else:
            c.execute(
                "delete from runs where created>=%s or updated>=%s or phase not in ('Ready','Failed')",
                (row["created"], row["created"]),
            )
        file(owner, doc, "DELETE")
    return {}


class Correction(BaseModel):
    value: str = Field(max_length=200)
    expires: str = Field(max_length=40)
    category: Annotated[str, Field(min_length=1, max_length=60, pattern=r"\S")]


@app.patch("/documents/{doc}/{index}")
def correct(owner: Owner, doc: UUID, index: int, data: Correction) -> dict:
    with db(owner) as c:
        fields = require(
            c.execute(
                "select fields from documents where id=%s and project is null for update",
                (doc,),
            ).fetchone()
        )["fields"]
        if not 0 <= index < len(fields):
            raise HTTPException(404)
        if data.expires:
            from datetime import date

            try:
                date.fromisoformat(data.expires)
            except ValueError as exc:
                raise HTTPException(422, "Enter an ISO expiry date") from exc
        f = fields[index]
        f.setdefault("original", {k: f[k] for k in ("value", "expires", "category")})
        f.update(
            value=data.value or None,
            expires=data.expires or None,
            category=data.category,
            reviewed=True,
        )
        c.execute("update documents set fields=%s where id=%s", (Jsonb(fields), doc))
    return {}


@app.post("/projects/{pid}/analyze", status_code=202)
def analyze(owner: Owner, pid: UUID, tasks: BackgroundTasks) -> dict:
    with db(owner) as c:
        available(c, pid)
        run = enqueue(c, pid)
    tasks.add_task(process, owner, run)
    return {"id": run}


class Review(BaseModel):
    note: Name
    exempt: bool


@app.patch("/runs/{run}/{index}")
def review(owner: Owner, run: UUID, index: int, data: Review) -> dict:
    with db(owner) as c:
        results = require(
            c.execute(
                "select results from runs where id=%s and phase='Ready' for update",
                (run,),
            ).fetchone()
        )["results"]
        if not 0 <= index < len(results):
            raise HTTPException(404)
        r = results[index]
        r.setdefault("automatic", r["status"])
        r.setdefault("automatic_action", r["action"])
        r["action"] = (
            "Keep the exemption justification with the bid."
            if data.exempt
            else r["automatic_action"]
        )
        r.update(
            review=data.note, status="Not applicable" if data.exempt else r["automatic"]
        )
        c.execute("update runs set results=%s where id=%s", (Jsonb(results), run))
    return {}


@app.get("/runs/{run}/report")
def report(owner: Owner, run: UUID):
    with db(owner) as c:
        rows = require(
            c.execute(
                "select results from runs where id=%s and phase='Ready'", (run,)
            ).fetchone()
        )["results"]
    return Response(
        export(rows),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="requirements.csv"'},
    )


def sample():
    owner = uuid4()
    with connect() as c:
        c.execute("insert into trace.accounts(id) values(%s)", (owner,))
        token = session(c, owner)
    profile(
        owner,
        Profile(company="Aster Electricals", category="Electrical services", ai=False),
    )
    pid = create(owner, Project(name="Electrical maintenance contract"))["id"]
    for name in [
        "GST",
        "Experience",
        "ISO",
        "Turnover",
        "Electrical-AMC-v1",
        "Electrical-AMC-v2",
    ]:
        path = ROOT / "demo" / (name + ".pdf")
        is_bid = name.startswith("Electrical")
        ingest(owner, path.name, path.read_bytes(), pid if is_bid else None)
        if is_bid:
            with db(owner) as c:
                run = enqueue(c, pid)
            process(owner, run)
    return token


if cfg.local:
    app.include_router(router)
    app.post("/sample")(sample)
