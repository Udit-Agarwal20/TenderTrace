# TenderTrace

**Know what you qualify for. Know what's missing.**

TenderTrace helps Indian MSMEs, contractors, government suppliers and tender consultants review a bid against their company records. A tender can scatter turnover, technical eligibility, certificates, exemptions and deadlines across many pages. TenderTrace keeps the requirement, the proof and the action together, with both source pages available for review.

[Repository](https://github.com/Udit-Agarwal20/TenderTrace) · [CI](https://github.com/Udit-Agarwal20/TenderTrace/actions) · [Assignment report](docs/assignment-report.md) · [Demo script](docs/demo-script.md) · [Deployment guide](docs/deployment.md)

**Live deployment** is pending Vercel, Render, Supabase and domain access. There is no verified public app URL yet. [Launch locally](http://localhost:3000/workspace?demo) after starting both servers below.

![TenderTrace home page](docs/screenshots/home.png)

## What a reviewer can do

- Create a company profile, upload text PDFs to a reusable vault, inspect extracted facts and record corrections.
- Create, search, rename and archive tender projects. Monitor deadlines, recent documents and gaps from PostgreSQL records.
- Upload a tender and inspect findings against exact pages and quotations. Filter missing, expired, conflicting or insufficient evidence and explain any exemption decision.
- Upload a revision, inspect side-by-side clause changes, compare previous results and rerun verification. Export all rows to CSV or print filtered findings to PDF.
- AI processing is disabled by default. Settings requires both server availability and workspace consent. The public sample contains synthetic data only.

![Evidence and turnover shortfall](docs/screenshots/evidence.png)
![Original and revised clauses](docs/screenshots/amendments.png)

[All application screenshots](docs/screenshots) · [Vault](docs/screenshots/vault.png) · [Report](docs/screenshots/report.png) · [Mobile review](docs/screenshots/mobile.png)

## Inspiration and original contribution

[TechCrunch reported](https://techcrunch.com/2026/11/18/felicis-leads-7-5m-bet-on-unsiloed-ai-to-make-enterprise-documents-usable-by-ai-agents/) on 18 November 2026 that Felicis led a $7.5 million seed round for [Unsiloed AI](https://www.unsiloed.ai/). Its developer-facing document processing inspired the emphasis on schema and source verification. TenderTrace independently implements a bidder workflow combining reusable proof, deterministic financial comparisons, missing evidence and revision impact. It uses no Unsiloed service or code. Read the [research](docs/startup-research.md), [competitor analysis](docs/competitor-analysis.md) and [differentiation](docs/product-differentiation.md). TenderTrace is a working name. Commercial and trademark availability have not been validated.

## Run locally

Use Node 24 with npm, Python 3.12 and [uv](https://github.com/astral-sh/uv). Use an ordinary non-root account on macOS or Linux x86-64 with a short writable checkout path. From the repository root, in separate terminals:

~~~sh
cd backend
uv sync --frozen
LOCAL=true uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

~~~sh
cd frontend
npm ci
npm run dev
~~~

Open [localhost:3000](http://localhost:3000), using localhost for the configured browser origin. Check [health](http://localhost:8000/health) and [API docs](http://localhost:8000/docs). Choose **Try live demo**. The local sandbox creates a new workspace and runs the six [synthetic PDFs](demo/) through the parser and rules. Run 1 tests ₹32 lakh against ₹25 lakh. Run 2 raises the minimum to ₹40 lakh and moves the deadline by one week. Use a local account for a persistent login. Local development uses bundled PostgreSQL via pgserver, private files under backend/.local and local password authentication. Keep it on loopback with sample data. Supabase handles production email verification and recovery.

The hosted demo uses a read-only snapshot built with `LOCAL=true uv run python static_demo.py` from backend. Regenerate synthetic originals with `uv run python ../demo/generate.py`. Regeneration preserves existing synthetic document and report URLs by filename. Remove obsolete generated sample assets before committing a replacement. Never add real business documents.

## Configuration

[Backend example](backend/.env.example) goes in backend/.env and [frontend example](frontend/.env.example) in frontend/.env.local. No secrets are needed for the local instructions. Restart after changing configuration.

| Scope | Variables |
|---|---|
| Backend mode | LOCAL defaults false. Set true only on a developer laptop. ORIGIN is the exact frontend origin. |
| Managed environment | DATABASE_URL, SUPABASE_URL and server-only SUPABASE_KEY. Apply all three [migrations](supabase/migrations/) in order. |
| Optional external AI | AI_ENABLED defaults to false. AI_KEY, AI_BASE, AI_MODEL, EMBED_MODEL, MAX_TOKENS and MAX_REQUESTS. Default models are gpt-4.1-mini and text-embedding-3-small. |
| AI limits | AI_DAILY_ATTEMPTS, AI_DAILY_TOKENS and AI_SERVICE_DAILY_TOKENS set UTC daily limits. See [deployment](docs/deployment.md). |
| Upload limits | MAX_MB and MAX_PAGES default to 25 and 100. Keep the UI and bucket limits aligned. |
| Browser | NEXT_PUBLIC_API, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY. Omit Supabase variables for local mode. |

**Privacy**. External processing requires a configured server key and workspace opt-in. Extracted text including existing vault data may then leave the service. Verify provider retention before enabling it. Deleting company evidence clears active runs and workspace analyses created or updated since upload. Deleting a tender PDF removes its version history and later comparisons for that project. Use the vault or Manage files and analysis. Keep exports private.

## Architecture and AI

Next.js App Router, React and strict TypeScript call FastAPI with bearer authentication. Supabase Auth identifies the workspace. PostgreSQL enforces row-level security and Storage holds private objects. FastAPI persists analysis phases and runs the work in process. PyPDF preserves each text page. An OpenAI-compatible provider returns schema-constrained requirements and facts. Pydantic checks fields against exact quotes. Embeddings retrieve candidate proof for a grounded assessment. Python checks normalized rupees, periods, dates and conflicts. Revisions use semantic or lexical alignment. See [system and ER diagrams](docs/architecture.md) and [AI design](docs/ai-architecture.md).

## Test and evaluate

~~~sh
cd backend
LOCAL=true uv run pytest -q
uv run ruff check app tests
PYTHONPATH=. uv run python ../evaluation/run.py
PYTHONPATH=. uv run python ../evaluation/run.py --heldout
~~~

From frontend with the dev frontend stopped for the production build:

~~~sh
npm run lint
npm run build
npm run check
PLAYWRIGHT_SKIP_BROWSER_GC=1 npx playwright install chromium --only-shell
npm start
~~~

With both servers running, use `npm test` from another frontend terminal. Use `SHOTS=1 npm test` to capture screenshots. The [CI workflow](.github/workflows/ci.yml) uses synthetic data without external AI.

Local results were 21 Pytest cases and six Chromium journeys passing, plus a successful production build, TypeScript, ESLint and Ruff checks. The updated rules matched 12/12 demo statuses and all four original public clauses. On seven additional public excerpts they recovered 7/12 requirements with 7/10 precision. See the [audit](docs/audit.md) for the starting gaps. On six new synthetic cases the first test found 7/14 requirements. Removing two duplicate findings improved precision from 7/12 to 7/10 on rerun. OpenAI returned `insufficient_quota` on the first inference request, so live performance remains unmeasured. See [evaluation](docs/evaluation.md) before interpreting these numbers.

## Open-source references and notices

| Components | License |
|---|---|
| [Next.js](https://github.com/vercel/next.js), [React](https://github.com/facebook/react), [Supabase JS](https://github.com/supabase/supabase-js), [FastAPI](https://github.com/fastapi/fastapi), [Pydantic](https://github.com/pydantic/pydantic) | MIT |
| [PyPDF](https://github.com/py-pdf/pypdf), [HTTPX](https://github.com/encode/httpx), [Uvicorn](https://github.com/Kludex/uvicorn), [ReportLab](https://pypi.org/project/reportlab/) | BSD family |
| [PostgreSQL](https://www.postgresql.org/), [psycopg](https://github.com/psycopg/psycopg) | PostgreSQL License and LGPL-3.0-only respectively |
| [pgserver](https://github.com/orm011/pgserver), [Playwright](https://github.com/microsoft/playwright), [TypeScript](https://github.com/microsoft/TypeScript) | Apache-2.0 |
| [Lucide](https://github.com/lucide-icons/lucide), [Inter](https://github.com/rsms/inter), [Manrope](https://github.com/sharanda/manrope) | ISC with upstream icon notices, SIL OFL 1.1 for fonts |
| [Docling](https://github.com/docling-project/docling) and [pgvector](https://github.com/pgvector/pgvector), evaluated for future use | MIT and PostgreSQL License respectively |

Preserve package licenses and included attribution on redistribution. Public benchmark snippets use the [Open Government Licence](docs/evaluation.md).

## Limitations and future scope

This is preparation support. It cannot certify eligibility or authenticate documents. No bid is submitted. Rules can miss implicit requirements and misclassify unusual clauses. OCR is unavailable. Even a passing text-layer check can miss image content or table semantics. Always check original pages and amendments. User notes and labelled model suggestions require human judgment. The app provides a single-owner workspace, browser PDF viewing and manual retry after an interruption. The local demo is unsuitable for confidential records. Planned work includes a broader Indian evaluation set, benchmarked OCR and table extraction, server pagination, stronger parser isolation and richer period and exemption logic.
