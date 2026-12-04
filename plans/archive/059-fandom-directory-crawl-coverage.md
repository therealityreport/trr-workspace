# Plan 059 · Protect Fandom directories from incomplete crawls

> Archived December 4, 2026. Backend deployed to Modal `main` as `v236` and verified. See the [implementation receipt](#implementation-receipt).

## Status

- **State**: Implemented and deployed. Codex prepared and executed this plan for TRR-CODE-03 on 2026-12-04.
- **Priority**: P1 · **Effort**: M · **Risk**: MED · **Category**: correctness
- **Owner**: TRR-Backend Fandom ingestion. **Depends on**: none.
- **Planned at**: commit `18945a36d409654fcd3c585b48153894f723738b` in TRR-Backend.
- **Implementation scope**: `trr_backend/integrations/fandom_discovery.py`, `trr_backend/integrations/fandom.py`, `trr_backend/repositories/fandom_page_directory.py`, `tests/integrations/fandom/test_fandom_discovery.py`, and `tests/api/routers/test_admin_fandom_sync.py`.

The TRR-Backend Git root owns the source and verification. The implementation added an opt-in redirect control in `fandom.py` so the directory crawler can establish where each response came from.

## Why this matters

The directory crawler returns an ordinary list when it loses an HTML or API page, follows a loop, or reaches its page cap. The forced refresh then deactivates unseen rows and records completion. In the dry run, two fake fetches returned one page and an HTTP 503. The actual runner issued a deactivation update to the fake database and recorded `completed`. The repair keeps newly observed entries while protecting the last complete directory.

## Behavior at the audit baseline

| Owner | Evidence and contract |
| --- | --- |
| `api/routers/admin_fandom_sync.py:85` and `api/routers/admin_show_links.py:6921` | The authenticated allowlisted backfill and the allowlist save can force a refresh. The existing-entry check only blocks a request without `force`. |
| `trr_backend/integrations/fandom_discovery.py:86` | The HTML parser reads the AllPages body and finds a forward link in its navigation. It returns entries and a next URL. An empty parse alone does not establish valid coverage. |
| `trr_backend/integrations/fandom_discovery.py:220` and `:307` | The directory API helper accumulates results and follows `apcontinue`. The HTML method returns entries it collected, or tries the API when it got none. Both currently return a plain list. The separate title-only discovery helpers have their own callers. |
| `trr_backend/repositories/fandom_page_directory.py:24`, `:204` and `:294` | A supplied review URL can include a starting cursor or range. The runner calls the crawler with `max_pages=200` and passes `mark_missing_inactive=True` unconditionally. The upsert first stores the observed rows, then deactivates unseen rows. With an empty set it deactivates every active row for the selected domain. |
| `trr_backend/repositories/admin_operations.py:463` | The existing operation API accepts `completed` and `failed`, plus independent result, progress, and error payloads. Its readers already recognize `complete` and `error` events. |

Keep the existing authenticated route, domain allowlist, request and response envelope, live-search fallback, and upsert identifier. The existing show-link search uses active directory rows when live verification is unavailable. Preserve the title-only crawler interfaces and the current page budget.

## Implementation

### 1. Preserve directory crawl evidence at the source

Use a small result type owned by `fandom_discovery.py`. Include the entries, transport, full-coverage flag, and a bounded stop reason. Record successful page count if it makes the operation receipt easier to interpret. Update the directory caller and its existing tests with the return type in the same patch. Keep both title-only methods on their existing return types.

Use the canonical unfiltered AllPages start as the basis for full-domain coverage. A source URL with a starting cursor, range, noncanonical path, or filter can still produce observed rows. Its result cannot authorize domain-wide retirement, even if an API fallback yields entries. Preserve the supplied review URL and the existing same-domain navigation limits.

| Stop condition | Result |
| --- | --- |
| Valid canonical HTML AllPages page sequence reaches its recognized terminal page | Full coverage. A recognizable AllPages body and applicable forward-link checks are required. |
| Canonical API returns a valid `query.allpages` list and valid continuations are exhausted | Full coverage. A valid exhausted empty list counts as an empty index. Missing result data, provider errors, or a malformed continuation are incomplete. |
| HTTP or parse failure, unexpected HTML layout, invalid or repeated continuation, or an outstanding cursor at the cap | Incomplete. Keep valid entries already seen and retain a stop reason such as `fetch_failed`, `invalid_page`, `invalid_continuation`, or `page_limit`. |
| Initial review URL narrows the crawl | Incomplete for the full directory. Use a stable reason such as `scoped_start` and keep observed entries. |

When HTML produces no usable information and coverage is unproven, preserve the API fallback. A valid empty API result can establish empty coverage for a canonical request. Distinguish the last allowed page with no remaining cursor from a cap that stops before the end. Use fixtures to verify the parser accepts an empty wiki only when positive source evidence supports it. Do not infer completeness from HTTP 200 or from the absence of an English “next page” link on an unrecognized page.

**Check** from TRR-Backend.

~~~sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  -m 'not browser and not vision and not live' tests/integrations/fandom/test_fandom_discovery.py
~~~

Expect the existing discovery assertions and added cases for a failed continuation, a repeated continuation, an outstanding cursor at the cap, exact-cap exhaustion, a scoped start, and valid empty versus invalid empty results to pass. Use existing pagination fixtures and fake fetches. A decoder-only test is sufficient for additional malformed-response cases.

### 2. Gate retirement and report the actual operation outcome

Change `enqueue_fandom_page_directory_backfill` so valid observed rows still pass to `upsert_page_directory_entries`. Pass `mark_missing_inactive=True` only for verified full-domain coverage. An empty incomplete run should leave all active rows alone. If any upsert raises, keep the existing exception path and avoid retirement.

Use the existing operation status enum and event pattern. With incomplete coverage, use the existing `failed` / `error` path. Include `coverage`, a bounded stop reason and the saved count in result/progress data, plus a short operator message in error data. The message should say that observed entries were saved and existing unseen entries were kept. Handle zero observations accurately. With full coverage, retain `completed` / `complete`. Reuse the existing generic admin operation payload and avoid schema or status enum changes.

**Check** from TRR-Backend.

~~~sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  -m 'not browser and not vision and not live' \
  tests/api/routers/test_admin_fandom_sync.py tests/integrations/fandom/test_fandom_discovery.py
~~~

Extend the existing enqueue tests with an inline thread stub and fake local persistence. Run the real crawler with a two-page fixture and an interrupted continuation. Assert the observed row is written, there is no update setting `is_active=false`, the terminal operation is failed, and the reason and save count reach the result. The complete control must retire only unseen rows for the same domain and emit completion. Preserve the existing forced and non-forced routing tests. Exercise the no-result and duplicate/attached paths with the existing fixtures where relevant. Repeating an incomplete attempt may upsert the same observed identities and must never schedule retirement.

## Safety boundary and acceptance

- Keep retirement reversible as the existing soft-deactivation operation. Keep the delete and schema surfaces outside this change. The owner must inspect affected caller behavior and the live target before any later activation authorized by the task.
- Use synthetic provider responses and a fake store for the regression. If any future acceptance step would mutate real Fandom directory rows, identify the intended domain, restore set, rollback check, and authority before running that step. The source acceptance probe does not require a forced production refresh.
- Follow the workspace's Modal deployment procedure for the exact backend candidate. Verify the resolved target and run `python3.11 scripts/modal/verify_modal_readiness.py --env <resolved-env>`, plus a targeted operation smoke. Directory state verification uses the synthetic store.
- Stop the retirement change if valid terminal HTML cannot be distinguished from malformed HTML with local fixtures, or if deployment requires changing unrelated operation schemas. Preserve observed qualifying rows and use the incomplete path while the missing evidence is resolved.
- Accept source when partial, full, empty, and scope-limited outcomes meet the matrix and tests pass. Require independent review of the coverage guard before it governs production deactivation.

## Implementation receipt

- TRR-Backend committed `ff16bd70`. Independent review checked the completeness guard and surfaced malformed navigation, redirects, and cursor edge cases. The implementation and regression fixtures cover those cases.
- The focused Fandom suite passed 47 tests. The final release source passed the combined 56-test Fandom and IMDb suite. The tests covered preserved rows and operation outcomes for incomplete and scope-limited crawls, plus retirement after confirmed exhaustion.
- Modal `admin-56995/main/trr-backend-jobs` deployed `v236`, tagged `fandom-imdb-dfa9e8da-on-v235`. The API canary, readiness check, and admin worker probe passed. A fresh deployed container matched the source hashes for all five changed backend files across plans 059 and 061. `v235` is the rollback target. Directory rows were exercised in a synthetic store.

## Lifecycle evidence

```json
{
  "schema_version": 1,
  "findings": ["TRR-CODE-03"],
  "planned_at": "18945a36d409654fcd3c585b48153894f723738b",
  "scope": [
    "trr_backend/integrations/fandom_discovery.py",
    "trr_backend/integrations/fandom.py",
    "trr_backend/repositories/fandom_page_directory.py",
    "tests/integrations/fandom/test_fandom_discovery.py",
    "tests/api/routers/test_admin_fandom_sync.py"
  ]
}
```
