# Submission audit · starting revision 6ce3041

Reviewed the original brief against the tracked source, migrations, dependency manifests, tests, research and release materials. This is a source and local behavior review. Managed infrastructure and third-party model behavior need separate verification.

| Brief area | Existing behavior | Starting gap or risk |
|---|---|---|
| Research, originality and rubric | Funding sources, market analysis, screenshots, workflow and assignment report present | Live link and observed model comparison missing |
| Ingestion | Type, size and page limits, hashes, text extraction and private object paths | PDF parsing precedes duplicate and ownership checks. Page text limits apply after full extraction. No OCR or complex table parsing |
| Requirements | Six keyword categories and optional schema-based provider | Line-first match, no general obligations, headings treated as facts, optional terms treated as mandatory |
| Evidence | Cached vectors, category shortlist and AI judgment | Category exclusion hides semantic candidates. A weak match can displace the relevant fiscal year. Clauses with multiple amounts, superseded or negative language can be unsafe |
| Amendments | Historical JSON snapshots, greedy matching | Same-category clauses can consume unchanged matches. A second upload can race a running analysis |
| Security | API identity, role isolation, private storage, file guards and request limits | Raw validation responses can echo inputs. Public app may fall back to localhost. Deleting a vault record erases even unrelated runs. PDF processing and external costs need limits |
| Dashboard and reports | Session-gated shell, search, manual review, native PDF preview, CSV and print | State transfers vectors to API worker, full history fetched during polling, report action stays stale on exemption, source files inaccessible when extraction fails |
| Evaluation and CI | 13 backend and four Chromium checks in prior release | Four positive excerpts with no negatives, category-only demo matching, no cloud integration checks |
| Hosting | Public GitHub, Render manifest, Vercel settings and SQL | Provider logins and selected Supabase project missing. No authorized domain or deployed end-to-end verification |

## Reproduction

The unchanged offline script returned one true positive from four public reference clauses. Three different kinds of liability cover made up all three misses. The parser iterated a closed vocabulary, emitted one field per physical line and used an unconditional mandatory flag. The benchmark required identical category and quotation, so even a semantically correct alternative label would be penalized. None of these observations measures live AI recall. See [evaluation](evaluation.md) for the expanded, separately labelled comparison.

## Remediation and remaining checks

- Implemented rule and prompt v2, optionality and negative-language checks, period-first retrieval and reservation of unchanged clauses. Reproduced the original benchmark, added manual labels and measured the expanded sets separately.
- Added an isolated PDF worker with wall timeout and Linux CPU and address-space limits. Reject unauthorized and duplicate uploads before parsing. Create the tender row and queued job in one PostgreSQL transaction. Serialize concurrent version submissions. Replaced validation echoes with generic input errors.
- Kept earlier unaffected analyses on deletion. Later workspace snapshots may still be purged conservatively. Trimmed vector transfers and replaced full-history polling with phase updates. The initial history load still needs server pagination at scale.
- Prevented public builds with missing credentials from posting to localhost. Corrected recent-item navigation, failed source previews, alert dismissal, review actions and provider availability. Refreshed the [screenshots](screenshots/). The local production dependency audit reported zero known npm vulnerabilities at check time.
- Added database-backed workspace and service quotas, a separate evaluation budget and a default-off server switch. Verified model metadata access. The first inference attempt stopped on insufficient quota. Rules v3 removes duplicate labels and scopes certificate matching by standard.
- Gemini evaluation subsequently completed on approved cases. [Measured results](evaluation.md) include service failures and the evidence validation recheck.
- Managed verification completed for [Supabase, Render and Vercel](deployment.md). Signed-in testing covered six uploads, comparison, reporting, isolation, a live fixed Gemini request and cache reuse. Generated auth links worked. External email delivery still needs SMTP. Use only synthetic records for the submission.
