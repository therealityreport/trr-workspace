# Plan 061 · Report an interrupted IMDb gallery in show photo refreshes

> Archived December 4, 2026. Backend deployed to Modal `main` as `v236`. App committed and verified locally. See the [implementation receipt](#implementation-receipt).

## Status

- **State**: Backend deployed and app locally verified. Codex prepared and executed this plan for TRR-CODE-05 on 2026-12-04.
- **Priority**: P2 · **Effort**: M · **Risk**: MED · **Category**: correctness
- **Owner**: TRR-Backend show photo refresh for the producer, then TRR-APP show assets for presentation. **Depends on**: no other plan.
- **Planned at**: commit `18945a36d409654fcd3c585b48153894f723738b` in TRR-Backend and `f86fca9785910a88bcf62d23e68ee5997d206bb9` in TRR-APP.
- **Implementation scope**: in TRR-Backend, `trr_backend/ingestion/imdb_show_mediaindex.py`, `api/routers/admin_show_sync.py`, `tests/ingestion/test_imdb_show_mediaindex_rows.py`, and `tests/api/routers/test_admin_show_sync_imdb_mediaindex_context.py`. In TRR-APP, `apps/web/src/app/admin/trr-shows/[showId]/page.tsx`, `apps/web/tests/e2e/admin-show-photo-refresh.spec.ts`, and generated source locations in `apps/web/src/lib/admin/api-references/generated/inventory.ts`.

Before editing, compare the current commits and scoped working diffs against both baselines. The show page already had a local edit during planning. The executor must preserve it and establish ownership if the target hunk now overlaps. Run commands in their named Git roots. Stage the backend contract before app integration.

## Why this matters

If the primary IMDb fetch fails, the show mediaindex helper tries HTML. If the first page succeeds and a later page fails, the helper exits the loop and returns ordinary rows. The backend saves those rows and emits normal success progress. The dry run reproduced the helper's output with one fallback row and an interrupted continuation. The show's photo-completion branch also ignores the terminal payload's error list, so an API warning alone would not reach that screen.

## Behavior at the audit baseline

| Owner | Behavior and preservation requirement |
| --- | --- |
| `TRR-Backend/trr_backend/ingestion/imdb_show_mediaindex.py:89` and `:118` | `fetch_imdb_show_mediaindex_rows` maps raw images to storage rows. Its primary helper call and the fallback loop share the requested page limit. A continuation fetch exception currently executes `break`. The CLI in `scripts/sync/sync_show_images.py:243` expects a list. |
| `TRR-Backend/api/routers/admin_show_sync.py:2457` and `:5307` | The request supplies distinct page and image bounds. The show-level mediaindex stage enriches and upserts rows, increments counts, and adds IMDb to sources used. A season-scoped refresh skips this show-level stage. |
| `TRR-Backend/api/routers/admin_show_sync.py:2473`, `:6458` and `:6496` | A terminal `complete` event already has `errors: list[str]` and photo counts. The worker producer uses the same stream source. Other sources can finish and save useful rows even with a source error. |
| `TRR-APP/apps/web/src/app/admin/trr-shows/[showId]/page.tsx:8491` and `:8558` | The photo completion handler builds notices and logs from counters. Its photo branch returns before a generic error-handling branch. It reads the normal 6-page quick or 25-page standard mode from the existing action. Keep the same counter and gallery reload behavior. |

Keep the current proxy and event schema, the CLI list interface, photo limits, row identity and tags, episode association, mirroring settings, and inherited authorization. Limit the app change to the show-level photo completion branch.

## Implementation

### 1. Return partial result information from the ingestion helper

In `imdb_show_mediaindex.py`, give the show photo caller an internal structured result containing mapped rows and a bounded continuation outcome. A small result type with `rows` and an optional issue code is sufficient. Keep `fetch_imdb_show_mediaindex_rows` as a rows-only adapter for its CLI caller. Reuse the mapping and deduplication path.

If the primary fetch fails and fallback has collected rows before a continuation fetch exception, preserve those rows and produce an IMDb interruption issue. Convert that expected upstream failure into a bounded status while leaving unrelated application errors to the existing handler. Preserve ordinary behavior when the primary result arrives or the fallback reaches natural exhaustion. Reaching a requested page bound is expected. Apply the established image cap to the mapped output, and do not warn that requested images are missing when the explicit image target was already satisfied. Keep primary mediaindex and viewer-tag behavior outside this fallback repair.

**Check** from TRR-Backend.

~~~sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  -m 'not browser and not vision and not live' tests/ingestion/test_imdb_show_mediaindex_rows.py
~~~

Add controls for primary success, natural fallback completion, capped pagination with a valid next cursor, and a first fallback page followed by a synthetic timeout. The timeout must retain the mapped row and report interruption. The others should behave as before. Check the list adapter still returns the same row type used by the CLI.

### 2. Put a usable warning in the existing terminal stream result

In the show gallery stage of `admin_show_sync.py`, accumulate the typed outcome and pass all usable rows through the current enrichment and upsert branch. When the outcome reports interruption, add one sanitized entry to the existing `errors` list with the stable prefix `imdb_mediaindex_incomplete:` and a short diagnosis. Keep raw upstream exception strings, URLs, and request details out of the new warning path. Preserve the terminal `complete` event and truthful source and row counts when other work succeeds. Report incomplete IMDb collection in the corresponding progress message.

**Check** from TRR-Backend.

~~~sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  -m 'not browser and not vision and not live' \
  tests/ingestion/test_imdb_show_mediaindex_rows.py \
  tests/api/routers/test_admin_show_sync_imdb_mediaindex_context.py
~~~

Extend the current API mediaindex suite. Drive `build_show_refresh_photos_operation_producer` with a fake database and a known show, stub external fetch and media dependencies, and read its emitted terminal event. Use the existing request skip flags for later stages. Assert that a partial source still upserts the one valid gallery row, `show_images_upserted` reflects successful writes, and the complete event includes exactly one IMDb continuation issue. The complete or bounded control should finish without that issue. Keep the existing episode-context mapping test.

### 3. Make the show photo completion view display that warning

In the existing `event === "complete"` photo branch, read `payloadObject.errors` as an optional array and recognize only string items with the `imdb_mediaindex_incomplete:` prefix. Render a fixed message that IMDb gallery results are incomplete and any available images were kept. Keep the useful counters and gallery reload. Retain the issue in the refresh log even when the caller suppresses a success notice. Treat an older producer without the marker as the current completed flow. Keep unclassified provider diagnostics under their existing display and logging behavior.

**Check** from TRR-APP.

~~~sh
pnpm -C apps/web run typecheck
~~~

Use `mockAdminApi` and `waitForAdminReady` from `apps/web/tests/e2e/admin-fixtures.ts` for a focused browser regression. Seed a show and an authenticated local fixture. On its Assets view, run the existing photo refresh control and intercept its POST with a synthetic SSE terminal event. Assert that a positive saved count and IMDb warning can appear together. Repeat without the issue to cover legacy payload compatibility. Register the intercept with precedence over generic API stubs. Prevent the fixture from issuing live refresh requests.

Run the one test against the workspace's named local admin app. Bootstrap through `make dev-hybrid` when needed. The existing config's `E2E_CAST_LIVE=1` switch disables its numbered development servers. The fixture still uses stubbed application requests on the named local URL.

~~~sh
E2E_CAST_LIVE=1 PLAYWRIGHT_BASE_URL=https://admin.trr.localhost \
  pnpm -C apps/web exec playwright test -c playwright.config.ts \
  --project=admin-chromium --workers=1 tests/e2e/admin-show-photo-refresh.spec.ts
~~~

## Acceptance and scope boundary

- Both the backend terminal-event fixture and named local app scenario must pass. They protect different contracts. One proves saved rows and reporting in the producer. The other proves the warning reaches the operator.
- Activate in backend-first order. Verify the precise Modal environment, source revision, readiness command, and dispatch wiring per workspace policy. Use a synthetic show refresh for app verification on the affected route.
- If the current worker or proxy drops `errors`, or if partial rows cannot use the existing upsert path, stop that dependent step and prove the contract before expanding the change. Preserve the existing terminal event and generated route inventory.
- Record backend and app acceptance at their own commits. The lifecycle block below is backend-scoped. Pair the app test receipt and app commit with the workspace index before declaring the cross-repo plan done.

## Implementation receipt

- TRR-Backend committed `dfa9e8da`. Nine focused tests passed before app work began. The worker-stream regression verifies the saved IMDb row, truthful counters, and a single sanitized `imdb_mediaindex_incomplete:` warning. Three existing photo-stream checks also passed.
- TRR-APP committed `dc681445` and updated three generated source locations in `e26f0541`. The affected photo refresh on `https://admin.trr.localhost` passed browser tests for partial and legacy results. The refresh center showed the warning beside the saved count, and the Assets panel showed it even when the caller suppressed routine success notices.
- Modal `admin-56995/main/trr-backend-jobs` deployed `v236`. API health, readiness, the admin worker probe, and dispatch function resolution passed. `v235` is the rollback target. App verification used the app-only Portless launcher and synthetic stream responses.

- App delivery ended at local verification. The full production build and app deployment were skipped.

## Lifecycle evidence

```json
{
  "schema_version": 1,
  "findings": ["TRR-CODE-05"],
  "planned_at": "18945a36d409654fcd3c585b48153894f723738b",
  "scope": [
    "trr_backend/ingestion/imdb_show_mediaindex.py",
    "api/routers/admin_show_sync.py",
    "tests/ingestion/test_imdb_show_mediaindex_rows.py",
    "tests/api/routers/test_admin_show_sync_imdb_mediaindex_context.py"
  ]
}
```
