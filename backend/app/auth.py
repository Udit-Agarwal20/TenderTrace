import hashlib
import hmac
import secrets
from uuid import UUID, uuid4

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from .config import cfg
from .db import connect, headers

router = APIRouter()


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def user(auth: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> UUID:
    token = auth.credentials
    if cfg.local:
        with connect() as c:
            row = c.execute(
                "select owner from trace.sessions where token=%s and expires>now()",
                (digest(token.encode()),),
            ).fetchone()
            if row:
                return row["owner"]
    else:
        r = httpx.get(
            cfg.supabase_url + "/auth/v1/user",
            headers={**headers(), "Authorization": "Bearer " + token},
            timeout=10,
        )
        if r.status_code == 200:
            return UUID(r.json()["id"])
    raise HTTPException(401, "Please sign in again")


class Account(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^\S+@\S+$")
    password: str = Field(min_length=8, max_length=128)
    signup: bool = False


def session(c, owner):
    token = secrets.token_urlsafe(32)
    c.execute(
        "insert into trace.sessions(token,owner) values(%s,%s)",
        (digest(token.encode()), owner),
    )
    return {"token": token}


@router.post("/local")
def login(a: Account) -> dict[str, str]:
    with connect() as c:
        email = a.email.strip().lower()
        row = c.execute(
            "select * from trace.accounts where email=%s", (email,)
        ).fetchone()
        uid = row["id"] if row else uuid4()
        pw = hashlib.scrypt(
            a.password.encode(), salt=uid.bytes, n=16384, r=8, p=1
        ).hex()
        if a.signup and not row:
            c.execute("insert into trace.accounts values(%s,%s,%s)", (uid, email, pw))
        elif a.signup or not row or not hmac.compare_digest(pw, row["password"]):
            raise HTTPException(401, "Invalid credentials or existing account")
        return session(c, uid)


@router.delete("/local")
def logout(auth: HTTPAuthorizationCredentials = Depends(HTTPBearer())) -> dict:
    with connect() as c:
        c.execute(
            "delete from trace.sessions where token=%s",
            (digest(auth.credentials.encode()),),
        )
    return {}
