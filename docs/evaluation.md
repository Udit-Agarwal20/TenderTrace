# TenderTrace evaluation · 18 December 2026

**Gemini 3.1 Flash-Lite is the selected evaluation model.** Both candidates extracted 9 of 10 requirements with no false positives on [five fresh synthetic cases](../evaluation/fresh.json). On the same inputs 3.1 finished in 5.25 seconds and 3.5 took 9.93 seconds. Five HTTP 503 responses prevented 3.5 from completing the main and earlier held-out sets. This is a decision for this small workload, with no complete head-to-head quality comparison. Private uploads stay on Rules v3.

## Measured performance

[Aggregate Gemini measurements](../evaluation/gemini-results.json) · [Rules v3](../evaluation/rules-v3.json) · [Fresh rules run](../evaluation/fresh-rules.json). Counts below use exact category and quotation pairs for excerpts. Demo rows use category matching across two synthetic revisions. P and R mean precision and recall.

| Metric | Rules v3 | 3.1 first completed evaluation | 3.1 after validation fixes |
|---|---:|---:|---:|
| Fresh synthetic P, R | 7/8, 7/10 | 9/9, 9/10 | 9/9, 9/10 |
| Earlier six synthetic cases P, R | 7/10, 7/14 | 8/13, 8/14 | 9/13, 9/14 |
| Expanded public P, R | 7/10, 7/12 | 8/12, 8/12 | 8/12, 8/12 |
| Original public P, R | 4/4, 4/4 | 3/4, 3/4 | 3/4, 3/4 |
| Expanded synthetic P, R | 15/16, 15/15 | 11/15, 11/15 | 12/15, 12/15 |
| Demo category P and R | 12/12 each | 10/12 each | 12/12 each |
| Demo cited page and contiguous text | 12/12 | 10/12 | 12/12 |
| Demo threshold or duration with units | 4/4 | 4/4 | 4/4 |
| Demo threshold, duration or deadline | 6/6 | 6/6 | 6/6 |
| First evidence file or expected absence | 12/12 | 10/12 | 12/12 |
| Verification status | 12/12 | 6/12 | 12/12 |
| Modified categories P and R | 2/2 each | 2/2 each | 2/2 each |

The fresh cases were labelled before the first run and cover water testing, stationery, cold storage, digitisation and a closed notice. Neither model flagged any of the five negative lines. All nine accepted quotes for each candidate were literal source spans. The 3.1 run had no unsupported fields on these cases. One unsupported field from 3.5 was cleared for review. The labels lack independent human adjudication. No tuning used the fresh answers.

**Where verification failed.** 3.1 placed some fiscal periods in the condition field, used a generic label for ISO certificates and returned GST status with inconsistent casing or an identifier in its place. The validator now recovers unique literal spans and separates a sole financial year from other conditions. It recognizes a single explicitly named ISO standard and a literal GST status. It leaves ambiguous records for review and clears unsupported values. Seven unsupported fields remained across the main run, down from nine. Exact citation presence does not establish semantic correctness.

**How the rerun worked.** The first completed 3.1 main evaluation resumed after an HTTP 504, reused two successful batches and took 65.479 seconds after resumption. The validation recheck took 32.045 seconds, reusing ten batches and sending four new judgment requests. Separate offline replay reproduced the corrected main, six-case and both fresh scores without credentials. Rechecks use known examples. They cannot establish performance on another unseen tender. The evidence score includes expected absences and deterministic filters, so it measures the entire pipeline. The two revision differences are a small test of vector-assisted alignment.

## Actual usage and limits

The owner confirmed a dedicated, unbilled project. Estimated spend was **$0** under the [free tier](https://ai.google.dev/gemini-api/docs/pricing). No billing was enabled. The three model metadata lookups are separate from these 33 inference attempts, which include smoke tests, interrupted runs and resumed work.

| Model | HTTP 200 / attempts | Reported input | Reported output | Median successful request |
|---|---:|---:|---:|---:|
| gemini-3.1-flash-lite | 17/18 | 5,289 | 7,681 | 2.470 s |
| gemini-3.5-flash-lite | 4/9 | 1,409 | 1,129 | 7.330 s |
| gemini-embedding-001 | 6/6 | 75 text inputs | 768 dimensions per input | 1.463 s |

Gemini reported 6,698 generation input and 8,810 output tokens. Separate thinking and embedding token counts were unavailable. No usage was assumed for failed calls. An HTTP 200 counts a response even if validation later fails. The 3.5 smoke test verified structured generation and embeddings. The initial 3.1 smoke returned a non-verbatim field and failed validation. Subsequent live evaluations verified generation and embeddings together. There were zero SDK auto-retries. Three manual 3.5 main resumptions and one 3.1 main resumption are included above. No HTTP 429 was observed. The fresh timings include embedding and network time. Batched calls make per-excerpt live latency unavailable. The offline median for the five fresh cases was 0.185 ms.

## Reproduce from backend

~~~sh
PYTHONPATH=. uv run python ../evaluation/run.py
PYTHONPATH=. uv run python ../evaluation/run.py --heldout
PYTHONPATH=. uv run python ../evaluation/run.py --fresh
~~~

The CLI accepts only the [reviewed files](../evaluation/fixtures.sha256). Confirm that a dedicated project has no billing attached before setting GEMINI_API_KEY and GEMINI_FREE_TIER_CONFIRMED=true in the ignored backend/.env. Keep AI_ENABLED=false. Compare the [project limits](https://ai.google.dev/gemini-api/docs/rate-limits) with [local ceilings](../backend/.env.example) first. The confirmation is an operator assertion. The SDK cannot verify the billing state. Use an unbilled project throughout and stop if its status changes.

~~~sh
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live --smoke
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live --fresh
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live --heldout
~~~

Use `--model gemini-3.5-flash-lite` only with available quota. Smoke tests always call Google. Other runs can reuse successful batches. Use `--replay` instead of `--live` for cache-only verification on the original machine. A cache miss stops replay. CI runs offline. The Git-ignored `backend/.local/gemini-free.sqlite` tracks attempts across restarts and stores local benchmark results. Keep it private. Reservations count even if a call times out. Local limits are per checkout and model. They cannot see other project consumers. The API enforces project-wide limits. The earlier OpenAI HTTP 429 attempt and unresolved reservation remain separately in `backend/.local/evaluation.sqlite`. The Gemini runner never opens that file.

## Historical deterministic comparison

[V1](../evaluation/baseline-v1.json) and [v2](../evaluation/measured.json) used the same labels. [V3](../evaluation/rules-v3.json) reproduced all 20 v2 scores on these cases. Its median excerpt time was 0.093 ms and the full offline run took 12.4 ms. The table retains the original two timing samples.

| Metric | Rules v1 | Rules v2 |
|---|---:|---:|
| Original public precision | 1/1 | 4/4 |
| Original public recall | 1/4 | 4/4 |
| Expanded public precision | 1/1 | 7/10 |
| Expanded public recall | 1/12 | 7/12 |
| Expanded public exact text recall ignoring category | 1/12 | 9/12 |
| Expanded synthetic precision | 4/8 | 15/16 |
| Expanded synthetic recall | 4/15 | 15/15 |
| Negative lines flagged, both expansions | 4/13 | 1/13 |
| Expanded outputs grounded on input page | 9/9 | 26/26 |
| Demo category precision and recall | 12/12 each | 12/12 each |
| Demo page and exact quotation | 12/12 | 12/12 |
| Demo threshold, duration or date text | 6/6 | 6/6 |
| Demo first evidence file or expected absence | 12/12 | 12/12 |
| Demo status | 12/12 | 12/12 |
| Modified categories, precision and recall | 2/2 each | 2/2 each |
| Median expanded excerpt latency | 0.020 ms | 0.094 ms |
| Whole offline benchmark wall time | 14.1 ms | 10.8 ms |
| Model calls and cost | 0 / $0 | 0 / $0 |

### Six additional cases

The labels were set before running v2. They cover translation services, vehicle hire, catering, equipment, hosting and an archived notice with no current requirements. There are 14 labelled requirements and five negative lines. Only the input text is passed to extraction. The cases are synthetic, without independent human adjudication.

| Metric | [V2 first test](../evaluation/heldout-rules.json) | [V3 regression on the same text](../evaluation/heldout-recheck.json) |
|---|---:|---:|
| Exact precision | 7/12 (58.3%) | 7/10 (70%) |
| Exact recall | 7/14 (50%) | 7/14 (50%) |
| Exact text recall ignoring category | 9/14 | 9/14 |
| Quotations found on the cited page | 12/12 | 10/10 |
| Negative lines flagged | 1/5 | 1/5 |

One clause asking for valid ISO certification also produced generic certification and deadline rows. V3 suppresses the overlapping labels and checks the requested ISO number before matching evidence. Separate tests cover spacing differences, multiple standards and conflicting certificates. The rerun measures a fix on known examples. Only the first test was held out. Recall remains limited, even when all emitted quotations can be found on the page. These short excerpts do not test evidence selection or revision tracking.

### Interpretation

The original implementation recognized six topic patterns, discarded further matches on the same line and treated all hits as mandatory. The three original misses were distinct liability policies outside those patterns. V2 detects obligations, exceptions and supporting-document language across categories, preserves lower-case line wraps, and sends ambiguous cases for review. It can still miss implicit requirements, misclassify specialized labels and split sentences incorrectly. Matching a quotation proves it exists. It does not prove that the quotation supports the decision. The lower public precision reflects the trade-off of reviewing more candidates.

Five new synthetic text cases and seven public excerpts were manually labelled from source content before running the revised rules. Labels were not generated from model predictions. There was no second human annotator or blind external adjudication. The samples are small and serve as development regressions. Each excerpt is evaluated as one page. The public page numbers identify the original PDFs. Only the demo exercises PDF extraction across two revisions and four company documents. No claim is made about full public-document performance or the representativeness of these UK samples for India.

An exact true positive requires both the annotated category and contiguous source text. Repeated predictions increase the precision denominator. Negative flags count exact matches on designated context lines. The demo has one clause per category per version. It separately checks the page and substring, first evidence filename, status and exact expected value strings. The amendment score checks changed categories. Timing covers a single local macOS process, excluding network, database, server startup and the API's isolated upload worker. Small timing differences are noisy. Do not use them as service latency estimates.

## Public-source attribution

Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). See the [UK reuse statement](https://www.gov.uk/government/publications/procurement-act-2023-short-guides/buyers-and-suppliers-how-to-use-the-central-digital-platform-the-enhanced-find-a-tender-service-html). Short Find a Tender excerpts use normalized line breaks and omit unrelated formatting.

- The original controls use [036970-2024, p.20](https://www.find-tender.service.gov.uk/Notice/036970-2024/PDF#page=20) and [032236-2024, p.9](https://www.find-tender.service.gov.uk/Notice/032236-2024/PDF#page=9).
- Financial and insurance examples use [075392-2025, p.4](https://www.find-tender.service.gov.uk/Notice/075392-2025/PDF#page=4), [018118-2023, p.6](https://www.find-tender.service.gov.uk/Notice/018118-2023/PDF#page=6), [064066-2025, p.49](https://www.find-tender.service.gov.uk/Notice/064066-2025/PDF#page=49) and [044968-2025, p.3](https://www.find-tender.service.gov.uk/Notice/044968-2025/PDF#page=3).
- Submission and contract examples use [001926-2026, p.6](https://www.find-tender.service.gov.uk/Notice/001926-2026/PDF#page=6), [026506-2024, p.6](https://www.find-tender.service.gov.uk/Notice/026506-2024/PDF#page=6) and [014023-2026, p.4](https://www.find-tender.service.gov.uk/Notice/014023-2026/PDF#page=4).
- The Indian [DC MSME example](https://www.dcmsme.gov.in/electrical-tender.pdf#page=3) informed research only. No redistribution rights were assumed.

## Website demo verification

The separate local website run used one Gemini 3.1 Flash-Lite extraction call and one gemini-embedding-001 batch for four synthetic excerpts. Both tender quotes matched, the amendment was detected and Turnover.pdf ranked first twice (cosine 0.9323 and 0.9297). Both checks stayed in **Review** because the extracted thresholds omitted INR. This is a smaller workflow than the benchmark with different input batching. Its result is excluded from the historical totals above. One completed reservation and one cache hit were verified in PostgreSQL. [Recorded output](../frontend/public/sample/gemini.json) · [Hosted replay](screenshots/demo-cached.png).

A second live run on [Render](https://tendertrace-api.onrender.com/health) through the deployed Vercel UI returned the same two review flags and detected the turnover change. The [production screenshot](screenshots/demo-live.png) shows both source quotes and evidence scores. PostgreSQL recorded one completed run and one cache hit. Across the two website environments there were two generation calls and two embedding batches, in addition to the 33 historical CLI attempts. The website stores no token counts or inference timings. The project remained unbilled with estimated spend of $0.

The signed-in production browser workflow verified profile setup, six actual PDF uploads, the ₹8 lakh shortfall, two changed clauses, CSV export and logout. A second account failed to access the first user’s files or report. Confirmation and password reset succeeded using generated links. See [deployment limits](deployment.md).

Three Chromium journeys passed against the [public frontend](https://tendertrace-chi.vercel.app), covering keyboard navigation, citations, revision comparison, CSV export and guest replay. Anonymous replay makes no inference request.

## Software verification

33 passing Pytest cases cover decimal conversion, threshold and date boundaries, blank page rejection, hash and schema checks, contradictory evidence, period selection, multiline clauses, revision alignment, CSV safety, mocked provider contracts, budget persistence, concurrent quota checks and two-account access. All four SQL migrations were applied locally to PostgreSQL with minimal platform table stand-ins. This does not validate Supabase Auth, object storage policies or an actual cloud project.

Seven passing Chromium journeys on the local production build exercised signup, login, onboarding, settings, project creation and archive, document uploads and corrections, duplicate errors, synthetic analysis, review, comparison, filtered gaps, citations, CSV download, printing to PDF, logout, reload and snapshot mode. Axe ran on selected states with WCAG 2.0/2.1 A and AA tags. Screens were inspected at desktop and mobile sizes. Overflow checks included 360, 390, 768, 820, 1280 and 1440 pixel widths across the suite. No claim of full accessibility compliance, screen reader coverage, or live recovery email delivery.
