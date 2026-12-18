# Evaluation · 18 December 2026

**Rules v2 and v3 each caught 7 of 12 new public requirements under exact scoring.** The original four-clause regression set is now 4/4, but three of those four clauses describe insurance. That small result is a poor proxy for performance on a new tender.

**Live evaluation stopped before the first extraction completed.** Authenticated metadata checks for `gpt-4.1-mini` and `text-embedding-3-small` returned HTTP 200. The first chat request returned HTTP 429 with `insufficient_quota`. The evaluator stopped without a retry. No completion, embedding or token usage was returned. Consequently there is no measured AI precision, recall, citation accuracy, evidence match, amendment score, latency or billable cost to compare with the baseline. Mock tests verify contracts only.

## Reproduce

From backend run `PYTHONPATH=. uv run python ../evaluation/run.py` for the [original](../evaluation/gold.json) and [expanded](../evaluation/cases.json) benchmarks. Append `--heldout` to run only the [six additional synthetic excerpts](../evaluation/heldout.json). Neither command uses a provider by default.

The live path requires a funded AI_KEY and explicit approval for a cumulative dollar amount. Set EVALUATION_BUDGET_USD to that limit or a smaller amount in the evaluation environment. Keep AI_ENABLED=false. Use only the supplied synthetic and licensed inputs. The main run exercises extraction, embeddings, matching and amendment comparison. The second run tests extraction and embeddings on the additional cases.

~~~sh
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live
LIVE_EVALUATION=true PYTHONPATH=. uv run python ../evaluation/run.py --live --heldout
~~~

All runs and retries from this checkout share `backend/.local/evaluation.sqlite`. Keep the ledger intact. Each attempt reserves an estimated upper bound before the network call, using serialized bytes, a protocol allowance and the maximum completion length. Reported chat input, output and embedding tokens replace the reservation with a list-price estimate. Unresolved attempts retain the reservation. The command prints cumulative usage to stderr even after an interrupted evaluation. This guard covers this local evaluator only. Provider billing is authoritative. Check [chat](https://developers.openai.com/api/docs/models/gpt-4.1-mini) and [embedding](https://developers.openai.com/api/docs/models/text-embedding-3-small) rates against [deployment](deployment.md) before authorizing runs. Other endpoints and model configurations are refused.

## Findings

[V1](../evaluation/baseline-v1.json) and [v2](../evaluation/measured.json) used the same labels. [V3](../evaluation/rules-v3.json) reproduced all 20 v2 scores on these cases. Its median excerpt time was 0.093 ms and the full offline run took 12.4 ms. The table retains the original two timing samples.

| Metric | Rules v1 | Rules v2 | Live AI |
|---|---:|---:|---|
| Original public precision | 1/1 | 4/4 | Pending |
| Original public recall | 1/4 | 4/4 | Pending |
| Expanded public precision | 1/1 | 7/10 | Pending |
| Expanded public recall | 1/12 | 7/12 | Pending |
| Expanded public exact text recall ignoring category | 1/12 | 9/12 | Pending |
| Expanded synthetic precision | 4/8 | 15/16 | Pending |
| Expanded synthetic recall | 4/15 | 15/15 | Pending |
| Negative lines flagged, both expansions | 4/13 | 1/13 | Pending |
| Expanded outputs grounded on input page | 9/9 | 26/26 | Pending |
| Demo category precision and recall | 12/12 each | 12/12 each | Pending |
| Demo page and exact quotation | 12/12 | 12/12 | Pending |
| Demo threshold, duration or date text | 6/6 | 6/6 | Pending |
| Demo first evidence file or expected absence | 12/12 | 12/12 | Pending |
| Demo status | 12/12 | 12/12 | Pending |
| Modified categories, precision and recall | 2/2 each | 2/2 each | Pending |
| Median expanded excerpt latency | 0.020 ms | 0.094 ms | Pending |
| Whole offline benchmark wall time | 14.1 ms | 10.8 ms | Pending |
| Model calls and cost | 0 / $0 | 0 / $0 | Pending |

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

## Software verification

21 passing Pytest cases cover decimal conversion, threshold and date boundaries, blank page rejection, hash and schema checks, contradictory evidence, period selection, multiline clauses, revision alignment, CSV safety, mocked provider contracts, budget persistence, concurrent quota checks and two-account access. All three SQL migrations were applied locally to PostgreSQL with minimal platform table stand-ins. This does not validate Supabase Auth, object storage policies or an actual cloud project. Starlette emitted a deprecation warning for its httpx TestClient adapter.

Six passing Chromium journeys on the local production build exercised signup, login, onboarding, settings, project creation and archive, document uploads and corrections, duplicate errors, synthetic analysis, review, comparison, filtered gaps, citations, CSV download, printing to PDF, logout, reload and snapshot mode. Axe ran on selected states with WCAG 2.0/2.1 A and AA tags. Screens were inspected at desktop and mobile sizes. Overflow checks included 360, 390, 768, 820, 1280 and 1440 pixel widths across the suite. No claim of full accessibility compliance, screen reader coverage, live recovery email delivery or hosted verification.
