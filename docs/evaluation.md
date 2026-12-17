# Evaluation · 18 December 2026

[Manual labels](../evaluation/gold.json) and [captured run](../evaluation/measured.json). Run from backend with `PYTHONPATH=. uv run python ../evaluation/run.py`. Add `--live` only with an authorized AI_KEY and budget. It sends the synthetic pages and four short public notice excerpts for a separate run. Live evaluation was **not run**. No real-model performance is claimed.

| Metric | Deterministic keyword baseline |
|---|---|
| Synthetic requirement precision and recall | 12/12 and 12/12 |
| Synthetic numerical and date strings | 6/6 |
| Correct page and exact substring | 12/12 |
| Top company document or expected absence | 12/12 |
| Expected verification status | 12/12 |
| Modified-category precision and recall | 2/2 and 2/2 |
| Separate public excerpts, exact precision and recall | 1/1 and 1/4 |
| Offline run time, one local macOS run | 10.3 ms |
| Peak process RSS, including imports | 52,576,256 bytes |
| Model usage and charges | 0 requests, $0 |

Two versions of one synthetic bid share four supporting PDFs. The fixture was designed with the rule vocabulary. Matches use unique category per revision, independently annotated status, expected first file, and page plus substring for citations. Dates and thresholds use exact strings. Timing includes local parsing and evaluation, excluding application startup, network, storage and database. This is a regression benchmark. It cannot estimate field performance. The public control counts exact quoted clause plus category and deliberately includes unsupported insurance clauses. Three were missed. Its four excerpts test extraction only. Whitespace is normalized in the input by joining PDF lines. A larger independent Indian dataset, calibrated human agreement, false-support rate and provider-vs-baseline comparison are future work.

Public examples contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/), from UK Find a Tender [036970-2024, p.20](https://www.find-tender.service.gov.uk/Notice/036970-2024/PDF#page=20) and [032236-2024, p.9](https://www.find-tender.service.gov.uk/Notice/032236-2024/PDF#page=9). See [reuse statement](https://www.gov.uk/government/publications/procurement-act-2023-short-guides/buyers-and-suppliers-how-to-use-the-central-digital-platform-the-enhanced-find-a-tender-service-html). The Indian [DC MSME example](https://www.dcmsme.gov.in/electrical-tender.pdf#page=3) informed research only. No redistribution rights were assumed.

## Verification

13 passing Pytest cases cover decimal conversion, comparisons, rejection of blank pages, hash and schema checks, conflicting evidence, expiry boundary, additions/removals, CSV safety, a mocked chat/embedding provider and an end-to-end PostgreSQL API journey with two users. A Starlette TestClient deprecation warning concerns its httpx adapter. The live network provider and managed Supabase were not exercised.

Four Playwright Chromium tests passed against a Next production build, covering account creation, uploads, synthetic analysis, revisions, filtered gaps, citations, CSV, logout, snapshot mode and reload. Axe checks ran on landing, dashboard and evidence with WCAG 2.0/2.1 A and AA tags. Keyboard focus, reduced motion and responsive screenshots were checked at selected widths (390, 820, 1440). No claim of full accessibility compliance. No physical device, screen reader, actual PDF printer or email delivery test was performed.
