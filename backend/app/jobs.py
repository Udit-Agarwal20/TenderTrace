from fastapi import HTTPException
from psycopg.types.json import Jsonb

from .db import db
from .extraction import extract, refresh_vectors
from .verification import assess, compare


def provider(c):
    # Workspace consent, even a pre-migration opt-in, cannot authorize unpaid
    # processing of user uploads. Only approved synthetic examples use the web demo client.
    return None


def engine(ai):
    return ai.engine if ai else "Rules v3"


def enqueue(c, project, document=None):
    doc = c.execute(
        "select id from documents where project=%s order by created desc limit 1",
        (project,),
    ).fetchone()
    if not doc:
        raise HTTPException(404, "Upload a tender first")
    return c.execute(
        """insert into runs(owner,project,document,phase,engine)
 select owner,%s,%s,'Queued',%s from workspaces returning id""",
        (project, document or doc["id"], engine(provider(c))),
    ).fetchone()["id"]


def process(owner, run):
    def phase(name):
        with db(owner) as c:
            if (
                not c.execute(
                    "update runs set phase=%s,updated=now() where id=%s and phase not in ('Failed','Ready')",
                    (name, run),
                ).rowcount
                and name != "Failed"
            ):
                raise ValueError()

    try:
        with db(owner) as c:
            job = c.execute(
                "update runs set phase='Extracting',updated=now() where id=%s and phase='Queued' returning *",
                (run,),
            ).fetchone()
            if not job:
                return
            ai = provider(c)
            if engine(ai) != job["engine"]:
                raise ValueError()
            docs = c.execute(
                "select * from documents where project is null or id=%s order by created",
                (job["document"],),
            ).fetchall()
            previous = c.execute(
                """select r.id,d.fields,r.results,r.engine,d.engine as field_engine from runs r join documents d on r.document=d.id
   where r.project=%s and r.phase='Ready' and r.document<>%s and r.created<%s order by r.created desc limit 1""",
                (job["project"], job["document"], job["created"]),
            ).fetchone()
        facts = []
        for doc in docs:
            fields = doc["fields"]
            if fields is None or doc["engine"] != engine(ai):
                if fields and any(x["reviewed"] for x in fields):
                    fields = refresh_vectors(fields, ai)
                else:
                    fields = extract(doc, ai)
                with db(owner) as c:
                    c.execute(
                        "update documents set fields=%s,engine=%s where id=%s and fields is not distinct from %s",
                        (
                            Jsonb(fields),
                            engine(ai),
                            doc["id"],
                            Jsonb(doc["fields"]) if doc["fields"] is not None else None,
                        ),
                    )
            if doc["project"]:
                reqs = fields
            else:
                facts.extend(fields)
        phase("Verifying")
        results = assess(reqs, facts, ai)
        changes = []
        if previous:
            vectors = {
                x["id"]: x.get("vector")
                for x in previous["fields"] or []
                if ai and previous["engine"] == previous["field_engine"] == engine(ai)
            }
            before = [
                {**x, "vector": vectors.get(x["id"])} for x in previous["results"]
            ]
            changes = compare(
                before,
                [
                    {**r, "vector": x.get("vector")}
                    for r, x in zip(results, reqs, strict=True)
                ],
            )
        with db(owner) as c:
            c.execute(
                """update runs set phase='Ready',results=%s,changes=%s,previous=%s,updated=now() where id=%s and phase='Verifying'""",
                (Jsonb(results), Jsonb(changes), previous and previous["id"], run),
            )
    except Exception as exc:
        # No source text, identifiers, keys or model payloads in logs.
        import logging

        logging.getLogger(__name__).warning("Analysis failed (%s)", type(exc).__name__)
        phase("Failed")
