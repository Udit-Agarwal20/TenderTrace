1. Research and planning — verified funding, reviewed public workflows and adopted single-owner workspaces, private objects, Postgres job records and immutable analysis snapshots. See startup-research.md.
2. Foundation — private schema, RLS, auth adapters, storage, strict TS and design contract prepared. Navigation integrated during phase 4.
3. Intelligence — page-aware parsing, strict provider contracts, retrieval, cached extraction and deterministic checks implemented. See the Gemini evaluation below.
4. Product experience — landing, auth, setup, projects, dashboard, document management and evidence explorer connected to FastAPI.
5. Amendments and reports — synthetic PDF runs generated with PostgreSQL. Fixed false header matches. Comparison, historical results, printable report and CSV implemented.
6. Verification — 13 Pytest cases and 4 Playwright journeys passed locally. Next production build, strict type check, Ruff and ESLint passed. Chromium screenshots rechecked after layout revisions. Rule-based evaluation recorded separately. Real AI, Supabase and cloud verification remain open.
7. Submission — published https://github.com/Udit-Agarwal20/TenderTrace on main. [Linux CI](https://github.com/Udit-Agarwal20/TenderTrace/actions/runs/50168800991) passed all checks for the application commit. Screenshots, setup, diagrams, assessment, benchmark and demo script included. Vercel was signed out, Render's token expired and no managed Supabase project or owned domain was supplied. No cloud infrastructure provisioned. Follow deployment.md to complete hosted verification and add a verified URL.

## Submission audit follow-up

Rules v2 recovered 4/4 original and 7/12 additional public clauses. The expanded local suite passed 17 Pytest cases and six Chromium journeys. Both migrations ran against local platform table stand-ins. See [audit](audit.md) and [evaluation](evaluation.md).

## Release verification

Rules v3 preserved the existing scores and removed two duplicate findings in a rerun of the six new cases. All three migrations ran on local PostgreSQL with platform stand-ins. The local suite passed 21 Pytest cases and six browser journeys. Historical OpenAI metadata checks succeeded but the first inference request returned HTTP 429 for insufficient quota. Public AI is disabled. Managed Auth, Storage, deployment and DNS verification remain pending.

## Gemini evaluation

The official Google SDK replaced the old adapter. Both Flash-Lite candidates completed the fresh cases. The selected 3.1 model also completed the main and earlier six-case evaluations. The [report](evaluation.md) records errors, requests, missing embedding token counts, timing and offline rechecks. The updated local suite passed 29 backend tests and six Chromium journeys. Workspace uploads remain isolated from Gemini.

## Website release

[CI for the controlled demo](https://github.com/Udit-Agarwal20/TenderTrace/actions/runs/50344516774) passed. The local suite passed 33 backend and seven Chromium tests. The fourth migration adds persistent admission and cache records. [Public sample](https://tendertrace-chi.vercel.app/workspace?demo) passed three hosted journeys. The [checklist](submission-checklist.md) tracks remaining verification.

- Managed verification completed for [Supabase, Render and Vercel](deployment.md). Signed-in testing covered six uploads, comparison, reporting, isolation, a live fixed Gemini request and cache reuse. Generated auth links worked. External email delivery still needs SMTP. Use only synthetic records for the submission.
- Custom domain `https://tendertrace.uditagarwal.tech` attached to Vercel (`CNAME` + Let's Encrypt TLS), added comma-separated `ORIGIN` CORS allowlist on Render, updated Supabase Auth Site URL and redirect URLs, retained `https://tendertrace-chi.vercel.app` as fallback, and verified all guest, auth redirect, upload, report, cached Gemini and isolation workflows on the custom domain.
