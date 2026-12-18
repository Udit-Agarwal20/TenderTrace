# TenderTrace

**Know what you qualify for. Know what's missing.**

TenderTrace helps Indian MSMEs, contractors, government suppliers and tender consultants review a bid against their company records. A tender can scatter turnover, technical eligibility, certificates, exemptions and deadlines across many pages. TenderTrace keeps the requirement, the proof and the action together, with both source pages available for review.

[Repository](https://github.com/Udit-Agarwal20/TenderTrace) · [CI](https://github.com/Udit-Agarwal20/TenderTrace/actions) · [Assignment report](docs/assignment-report.md) · [Demo script](docs/demo-script.md) · [Deployment guide](docs/deployment.md)

[Open the public sample](https://tendertrace.uditagarwal.tech/workspace?demo) · [Homepage](https://tendertrace.uditagarwal.tech) · [Sign in](https://tendertrace.uditagarwal.tech/workspace?signin) · [API health](https://tendertrace-api.onrender.com/health) · [API docs](https://tendertrace-api.onrender.com/docs) · [Submission checklist](docs/submission-checklist.md)

**Start without an account.** Compare the two tender versions, follow the citations and download the CSV. Open Dashboard → Live AI Demo → View recorded Gemini result for the saved synthetic example.

**Signed-in workflow.** Upload synthetic PDFs, run both tender revisions and open the fixed Gemini demo. A cold Render service may take time to wake. The first eligible demo runs on the server. Subsequent requests share the 24-hour result. [Live production screenshot](docs/screenshots/demo-live.png) · [Verification notes](docs/deployment.md).

Email confirmation is enabled. [Supabase’s default mail service](https://supabase.com/docs/guides/auth/auth-smtp) delivers only to project team addresses. External reviewers can use the public sample without an account. Public email signup and recovery require a configured mail service.

[Launch locally](http://localhost:3000/workspace?demo) after starting both servers below.

![TenderTrace home page](docs/screenshots/home.png)

## What a reviewer can do

- Create a company profile, upload text PDFs to a reusable vault, inspect extracted facts and record corrections.
- Create, search, rename and archive tender projects. Monitor deadlines, recent documents and gaps from PostgreSQL records.
- Upload a tender and inspect findings against exact pages and quotations. Filter missing, expired, conflicting or insufficient evidence and explain any exemption decision.
- Upload a revision, inspect side-by-side clause changes, compare previous results and rerun verification. Export all rows to CSV or print filtered findings to PDF.
- Workspace uploads use rules only. The signed-in Gemini demo uses four fixed synthetic excerpts. The separate evaluation CLI accepts reviewed synthetic and licensed public fixtures.

![Evidence and turnover shortfall](docs/screenshots/evidence.png)
![Original and revised clauses](docs/screenshots/amendments.png)

![Cached Gemini result for synthetic turnover clauses](docs/screenshots/demo-cached.png)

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
| Managed environment | DATABASE_URL, SUPABASE_URL and server-only SUPABASE_KEY. Apply all four [migrations](supabase/migrations/) in order. |
| Optional fixed demo | Set LIVE_DEMO=true only with a dedicated unbilled Gemini project, server-side GEMINI_API_KEY and GEMINI_FREE_TIER_CONFIRMED=true. Keep DEMO_DAILY_LIMIT=1, AI_ENABLED=false and LIVE_EVALUATION=false on the server. No key is needed for rules or guest playback. |
| Evaluation limits | GEMINI_RPM, GEMINI_TPM, GEMINI_RPD and the corresponding GEMINI_EMBEDDING_* limits are conservative local ceilings. Check [Google AI Studio](https://aistudio.google.com/rate-limit) first. |
| Upload limits | MAX_MB and MAX_PAGES default to 25 and 100. Keep the UI and bucket limits aligned. |
| Browser | NEXT_PUBLIC_API, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY. Omit Supabase variables for local mode. |

**Privacy**. Google may use unpaid API content for product improvement under its [terms](https://ai.google.dev/gemini-api/terms). No workspace uploads, private records or personal information may be sent to either Gemini path. Deleting company evidence clears active runs and workspace analyses created or updated since upload. Deleting a tender PDF removes its version history and later comparisons for that project. Use the vault or Manage files and analysis. Keep exports private.

## Architecture and AI

Next.js App Router, React and strict TypeScript call FastAPI with bearer authentication. Supabase Auth identifies the workspace. PostgreSQL enforces row-level security and Storage holds private objects. FastAPI persists analysis phases and runs the work in process. PyPDF preserves each text page. The isolated Gemini demo and evaluation use the official Google Gen AI SDK with schema-constrained generation and normalized 768-dimensional embeddings. Pydantic checks fields against exact quotes. Embeddings retrieve candidate proof for a grounded assessment. Python checks normalized rupees, periods, dates and conflicts. Revisions use semantic or lexical alignment. See [system and ER diagrams](docs/architecture.md) and [AI design](docs/ai-architecture.md).

## Test and evaluate

~~~sh
cd backend
LOCAL=true uv run pytest -q
uv run ruff check app tests
PYTHONPATH=. uv run python ../evaluation/run.py
PYTHONPATH=. uv run python ../evaluation/run.py --heldout
PYTHONPATH=. uv run python ../evaluation/run.py --fresh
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

The local suite passed 33 Pytest cases, seven Chromium journeys, the production build, TypeScript, ESLint and Ruff. The [evaluation report](docs/evaluation.md) covers free-tier setup, cache-only replay, the original rules baselines and [aggregate Gemini results](evaluation/gemini-results.json).

**Selected model**. Both Flash-Lite models found 9/10 fresh requirements with 9/9 precision. Rules v3 found 7/10 with 7/8 precision. Gemini 3.1 Flash-Lite finished in 5.25 seconds versus 9.93 seconds for 3.5, which repeatedly encountered HTTP 503 on other runs. The default is `gemini-3.1-flash-lite` with `gemini-embedding-001`. The corrected 3.1 pipeline matched 12/12 demo statuses on recheck. It recovered 8/12 expanded public clauses with 8/12 precision, compared with 7/12 recall and 7/10 precision for rules. The evaluations use small samples and do not establish production accuracy.

## Open-source references and notices

| Components | License |
|---|---|
| [Next.js](https://github.com/vercel/next.js), [React](https://github.com/facebook/react), [Supabase JS](https://github.com/supabase/supabase-js), [FastAPI](https://github.com/fastapi/fastapi), [Pydantic](https://github.com/pydantic/pydantic) | MIT |
| [PyPDF](https://github.com/py-pdf/pypdf), [HTTPX](https://github.com/encode/httpx), [Uvicorn](https://github.com/Kludex/uvicorn), [ReportLab](https://pypi.org/project/reportlab/) | BSD family |
| [PostgreSQL](https://www.postgresql.org/), [psycopg](https://github.com/psycopg/psycopg) | PostgreSQL License and LGPL-3.0-only respectively |
| [Google Gen AI SDK](https://github.com/googleapis/python-genai), [pgserver](https://github.com/orm011/pgserver), [Playwright](https://github.com/microsoft/playwright), [TypeScript](https://github.com/microsoft/TypeScript) | Apache-2.0 |
| [Lucide](https://github.com/lucide-icons/lucide), [Inter](https://github.com/rsms/inter), [Manrope](https://github.com/sharanda/manrope) | ISC with upstream icon notices, SIL OFL 1.1 for fonts |
| [Docling](https://github.com/docling-project/docling) and [pgvector](https://github.com/pgvector/pgvector), evaluated for future use | MIT and PostgreSQL License respectively |

Preserve package licenses and included attribution on redistribution. Public benchmark snippets use the [Open Government Licence](docs/evaluation.md).

## Limitations and future scope

This is preparation support. It cannot certify eligibility or authenticate documents. No bid is submitted. Rules can miss implicit requirements and misclassify unusual clauses. OCR is unavailable. Even a passing text-layer check can miss image content or table semantics. Always check original pages and amendments. User notes and labelled model suggestions require human judgment. The app provides a single-owner workspace, browser PDF viewing and manual retry after an interruption. The local demo is unsuitable for confidential records. Planned work includes a broader Indian evaluation set, benchmarked OCR and table extraction, server pagination, stronger parser isolation and richer period and exemption logic.
