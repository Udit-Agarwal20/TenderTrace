from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from .model import FieldData


class ProfileOut(BaseModel):
    company: str
    category: str
    ai: bool


class ProjectOut(BaseModel):
    id: UUID
    name: str
    archived: bool
    created: datetime


class Fact(FieldData):
    id: str
    doc: UUID
    name: str
    page: int
    reviewed: bool
    original: dict | None = None


class Finding(Fact):
    status: str
    reason: str
    action: str
    sources: list[Fact]
    review: str | None = None
    advice: str | None = None
    automatic: str | None = None
    automatic_action: str | None = None


class Change(BaseModel):
    kind: str
    before: Finding | None
    after: Finding | None


class Document(BaseModel):
    id: UUID
    name: str
    project: UUID | None
    created: datetime
    engine: str | None
    count: int
    fields: list[Fact]


class Run(BaseModel):
    id: UUID
    project: UUID
    document: UUID
    created: datetime
    phase: str
    engine: str
    previous: UUID | None
    results: list[Finding] | None
    changes: list[Change] | None


class Workspace(BaseModel):
    provider_available: bool
    account: str | None
    profile: ProfileOut
    projects: list[ProjectOut]
    documents: list[Document]
    runs: list[Run]
