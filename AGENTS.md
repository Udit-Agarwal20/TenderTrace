# TenderTrace contributor guide

Next.js App Router is in frontend/app. FastAPI is in backend/app. Keep SQL migrations in supabase/migrations. A workspace currently has one owner. Use db(owner) for every workspace query. Never take owner from request bodies or expose service keys. Keep synthetic PDFs separate from private uploads. Do not publish live credentials, customer data or evaluation payloads.

Use Node 24 and Python 3.12. From backend run `uv sync --frozen` then `LOCAL=true uv run uvicorn app.main:app`. From frontend run `npm ci && npm run dev`. Use localhost:3000. Local auth and pgserver are development only.

Format with Ruff and Prettier. Keep TypeScript strict. Source quotes must be contiguous on the cited page. Validate provider outputs and leave ambiguous conditions for review. Preserve historical runs. Clear impacted snapshots on deletion. Bump the engine version when changing extraction logic.

Run `LOCAL=true uv run pytest -q` and `uv run ruff check app tests` in backend. Use `PYTHONPATH=. uv run python ../evaluation/run.py` for the offline benchmark. In frontend run `npm run lint && npm run build && npm run check` and, with both servers running, `npm test`. Refresh screenshots with SHOTS=1. Never enable paid API tests by default.
