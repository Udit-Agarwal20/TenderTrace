# Assignment submission checklist

## Evaluator links

- [Public frontend](https://tendertrace.uditagarwal.tech) and [read-only sample](https://tendertrace.uditagarwal.tech/workspace?demo)
- [Sign in](https://tendertrace.uditagarwal.tech/workspace?signin) · [API health](https://tendertrace-api.onrender.com/health) · [API docs](https://tendertrace-api.onrender.com/docs)
- [Source](https://github.com/Udit-Agarwal20/TenderTrace) and [automated checks](https://github.com/Udit-Agarwal20/TenderTrace/actions)
- [Report](assignment-report.md), [research](startup-research.md), [system design](architecture.md), [AI design](ai-architecture.md), [evaluation](evaluation.md) and [screenshots](screenshots/)
- [Three-minute recording script](demo-script.md) and [synthetic PDFs](../demo/)

## Evidence

- [x] Exercise the public home page, sample PDF viewer, revision comparison and CSV download.
- [x] Verify the local production build, mobile layouts, profile, upload, review and logout flows.
- [x] Run a synthetic Gemini website request and verify that a second request uses the shared cache.
- [x] Confirm the anonymous sample shows a recorded result and cannot request inference.
- [x] Test quota enforcement, concurrent submissions, cross-user checks and migration order on local PostgreSQL.
- [x] Keep keys, private uploads, model responses and local ledgers out of Git. Publish only approved synthetic demo output and evaluation aggregates.
- [x] Verify managed Supabase Auth, storage isolation, hosted API, production uploads and [live demo](screenshots/demo-live.png).
- [x] Verify confirmation and password reset using generated links. External inbox delivery remains untested.
- [ ] Record the video, add the viewable recording link and check sharing in a signed-out window.
- [ ] Submit the links and report to the assignment portal.

Email confirmation is enabled. [Supabase’s default mail service](https://supabase.com/docs/guides/auth/auth-smtp) delivers only to project team addresses. External reviewers can use the public sample without an account. Public email signup and recovery require a configured mail service. The verified custom domain `https://tendertrace.uditagarwal.tech` is live, with `https://tendertrace-chi.vercel.app` retained as a fallback origin. The status of each hosted workflow is in the [deployment runbook](deployment.md).
