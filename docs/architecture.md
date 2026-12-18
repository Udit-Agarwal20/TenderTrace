# System and ownership

~~~mermaid
flowchart LR
  B[Browser] --> V[Next.js on Vercel]
  B -->|email and password| A[Supabase Auth]
  B -->|bearer token and PDF| F[FastAPI on Render]
  F -->|validate session| A
  F -->|owner scoped transactions| P[(PostgreSQL)]
  F -->|private objects| S[Supabase Storage]
  F --> T[PyPDF and background analysis]
  F -->|bodyless authenticated demo request| D[Four fixed synthetic excerpts]
  D -->|admission and shared result| P
  D -->|approved inputs only on cache miss| M
  E[Offline fixture runner] -->|explicit live mode and unbilled project| M[Gemini structured output and embeddings]
  M --> Q[Local evaluation metrics]
  E --> Q
  T --> R[Python checks and comparison]
  R --> P
  P --> F
  F -->|findings, CSV and source bytes| B
~~~

~~~mermaid
erDiagram
  AUTH_USER ||--o| WORKSPACE : owns
  WORKSPACE ||--o{ AI_USAGE : reserves
  WORKSPACE ||--o{ PROJECT : organizes
  WORKSPACE ||--o{ DOCUMENT : stores
  PROJECT o|--o{ DOCUMENT : versions
  PROJECT ||--o{ RUN : retains
  DOCUMENT ||--o{ RUN : analyzes
  WORKSPACE {
    uuid owner PK
    text company
    text category
    boolean ai
  }
  AI_USAGE {
    uuid owner PK,FK
    date day PK
    int attempts
    bigint reserved_tokens
  }
  PROJECT {
    uuid owner PK,FK
    uuid id PK
    text name
    boolean archived
  }
  DOCUMENT {
    uuid owner PK,FK
    uuid id PK
    uuid project FK
    text digest
    jsonb pages
    jsonb fields
    text engine
  }
  RUN {
    uuid owner PK,FK
    uuid id PK
    uuid project FK
    uuid document FK
    text phase
    jsonb results
    jsonb changes
    uuid previous
  }
~~~

One owner is one workspace. The absence of a project marks reusable evidence. Each tender PDF is a separate revision ordered by upload time. Identical bytes are rejected per workspace and project or vault. PostgreSQL stores page arrays, cached facts and embeddings together. Results include the original evidence, page and reason at analysis time. The run is also the processing job and the report source. Manual notes can amend that run. Reanalysis inserts another run. The previous identifier links a comparison to a prior completed revision. Composite foreign keys prevent cross-owner joins. The migration indexes hashes and project history.

All business queries switch to a non-login, non-bypass role with a transaction-local owner from authenticated identity. Only the server has privileged database and object credentials. Browser roles get no trace schema access. Owner policy checks use that local UUID. Object names are generated UUIDs. Reads require a matching document row. Local development substitutes isolated pgserver, private disk files and hashed seven-day bearer sessions with scrypt passwords. Keep it on loopback.

Queued jobs are claimed by conditional SQL update and run in the FastAPI process. A restart can interrupt one. Use Reanalyze latest after the 15-minute lock window. Failed runs and new runs are separate records. No unattended retry daemon. Deleting a tender purges runs for that project from that PDF onward. Deleting company evidence clears active runs and those created or updated since upload. This can include unrelated later runs. Earlier unaffected snapshots are retained. The UI warns before deletion. Raw objects and SQL transactions cannot commit atomically, so reconcile orphaned files before production use. Deleting an auth account externally also requires server-side object cleanup.

The signed-in POST /demo/turnover accepts no query or body. The handler uses only a server-defined sample. The demo event log has no document foreign keys. Only two restricted database functions grant access to its shared synthetic result and admission counters. Anonymous visitors can replay a reviewed static response. See [AI safeguards](ai-architecture.md#website-demo).

API discovery is available at /docs. GET /state returns owner-filtered data without vectors. GET /progress returns a small active-job map so repeated polling need not load every report. POST /documents accepts multipart pdf and optional project query. POST /projects/{id}/analyze starts extraction and verification. PATCH /runs/{id}/{index} stores review, GET /runs/{id}/report emits CSV. Protected PDFs are loaded only on demand. Lists are paged in the browser. Very large histories need server pagination.
