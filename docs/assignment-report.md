# TenderTrace · submission evidence

[Homepage](https://tendertrace.uditagarwal.tech) · [Open the public sample](https://tendertrace.uditagarwal.tech/workspace?demo) · [API health](https://tendertrace-api.onrender.com/health) · [API docs](https://tendertrace-api.onrender.com/docs) · [Three-minute script](demo-script.md) · [Submission checklist](submission-checklist.md)

**Review date** 18 December 2026. **Working name** TenderTrace, pending trademark and commercial clearance.

## Research and opportunity

[Unsiloed AI](https://www.unsiloed.ai/) helps developers convert visually complex enterprise records to machine-readable data. Tables, diagrams, scans and layout can make automated interpretation unreliable. Its public proposition combines developer APIs, page-metered pricing and enterprise adoption. [TechCrunch, 18 November 2026](https://techcrunch.com/2026/11/18/felicis-leads-7-5m-bet-on-unsiloed-ai-to-make-enterprise-documents-usable-by-ai-agents/) reports a $7.5 million seed round led by Felicis, inside the previous six months. [Business Standard](https://www.business-standard.com/amp/companies/start-ups/unsiloed-ai-secures-7-5-million-in-seed-funding-to-scale-document-models-126112000702_1.html) corroborates the round. [Research notes](startup-research.md) separate observations from interpretation. The inaccessible Notion page was replaced by the supplied rubric.

## Original workflow

For an Indian electrical contractor, a correct turnover number alone does not answer whether the bid can proceed. The contractor must check which year it covers, whether a revised threshold applies, whether other certificates are current and whether an exception is documented. The product uses paired citations, a reusable company vault, expiry and arithmetic checks, revision comparison and reviewable actions. [Competitor notes](competitor-analysis.md) and [design rationale](product-differentiation.md) explain the positioning. No independent claim of market uniqueness is made.

## Implementation

- Independent Next.js and FastAPI services. Supabase Auth verifies identity, PostgreSQL stores owner-scoped workspaces, projects, versioned source records and analysis snapshots. Private storage holds PDF objects. [Architecture and ER diagrams](architecture.md).
- [AI pipeline](ai-architecture.md) uses evidence retrieval, schema validation, semantic matching and deterministic checks. Missing evidence keeps the decision unresolved. Numeric ambiguity and exemptions go to review. Reanalysis preserves past runs unless associated files are deleted.
- [Dependencies and license attribution](../README.md#open-source-references-and-notices) include MIT Next.js and FastAPI, BSD PyPDF, PostgreSQL and LGPL psycopg. Docling and pgvector were considered but deferred. Original logo, diagram, user flow and synthetic training documents were created for this product.

![Dashboard](screenshots/dashboard.png)
![Cited review](screenshots/evidence.png)
![Revised bid](screenshots/amendments.png)
![Live production response on the fixed synthetic example](screenshots/demo-live.png)
![Recorded Gemini response](screenshots/demo-cached.png)

## Verification and release

Local tests passed for 33 Pytest cases and seven Chromium journeys. Production build, strict TypeScript, linting and selected automated accessibility checks passed. [Measured evaluation](evaluation.md) records 12/12 rule-based synthetic statuses, 2/2 changed categories and 4/4 recall on the original public regression set. On the expanded public excerpts, precision was 7/10 and recall was 7/12. The [audit](audit.md) identifies remaining coverage and operational risks. Six further synthetic examples exposed overlapping labels. Rules v2 found 7/14 requirements with 7/12 precision. Rules v3 removed two duplicate predictions on the same cases. It distinguishes certificate validity from bid deadlines and checks the requested ISO standard before ranking certificates.

Google Gemini 3.1 Flash-Lite and gemini-embedding-001 completed structured extraction, retrieval, evidence judgments and amendment comparison on approved data. On five fresh synthetic cases both 3.1 and 3.5 found 9/10 requirements at 9/9 precision. Rules found 7/10 at 7/8 precision. We selected 3.1 for its lower measured latency and more reliable completion. The 3.5 main run remained incomplete after service errors.

The first completed 3.1 evaluation matched 6/12 demo statuses. Correcting evidence labels and exact-source field handling raised this to 12/12 on a recheck with cached extraction and four new judgments. The recheck matched all four numerical thresholds and both modifications. Expanded public recall was 8/12 with 8/12 precision. The [evaluation report](evaluation.md) distinguishes fresh results from development regressions. The free project incurred an estimated $0 across 33 inference attempts. Private workspace processing stays rule-based.

[Public GitHub repository](https://github.com/Udit-Agarwal20/TenderTrace) and [deployment instructions](deployment.md) are provided. End-to-end Chromium checks passed against `https://tendertrace.uditagarwal.tech` (with `https://tendertrace-chi.vercel.app` preserved as fallback), covering homepage navigation, mobile layout, guest playback, confirmation and password recovery redirects, session persistence, six synthetic PDF uploads, evidence matching, two amendments, CSV export, cached Gemini replay and cross-account isolation (HTTP 404 on another user's files and reports). In the prior signed-in production test, Gemini retrieved the right statement for both thresholds and detected the revision, and subsequent requests reused the database cache. Missing currency prefixes kept both findings in review. Email confirmation is enabled. [Supabase’s default mail service](https://supabase.com/docs/guides/auth/auth-smtp) delivers only to project team addresses. External reviewers can use the public sample without an account. Public email signup and recovery require a configured mail service. The baseline is narrow, OCR is unavailable and layout extraction is limited. Before confidential use, strengthen the upload worker sandbox, review retention and expand the real tender sample. [Presentation outline](demo-script.md).

## Evaluation rubric

| Component | Available marks | Evidence and open items |
|---|---:|---|
| Problem and research | 20 | Funding corroboration, market study, official procurement references and evidence limitations |
| Originality | 10 | Bidder-specific proof review, corrections and amendment impact |
| UI, backend, database and functionality | 10 | Screenshots, local workflows, migrations, PostgreSQL integration. Managed isolation and signed-in workflow verified |
| AI | 10 | Extraction, retrieval, constrained judgment and semantic matching implemented. [Gemini evaluation](evaluation.md) completed on approved inputs |
| GitHub, code quality and documentation | 10 | Public source, lockfiles, workflow, tests, reproducible demo and runbooks |
| Total available | 60 | No self-awarded score |

### Completion checklist

- [x] Recent startup, cited research, original product, public code and documentation
- [x] Local signup, sign-in, profile, project and PDF processing with persistent PostgreSQL
- [x] Evidence review, history, comparison, synthetic examples, CSV and printable reports
- [x] Provider integration, deterministic evaluation, CI configuration and screenshots
- [x] Verify live Gemini inference on synthetic and licensed public data
- [x] Verify Supabase confirmation and recovery links, private bucket and hosted RLS
- [x] Verify hosted Render workflows
- [ ] Configure external SMTP and verify inbox delivery before opening registration to the public
- [x] Verify the custom domain (`https://tendertrace.uditagarwal.tech`), guest sample and fallback Vercel URL
