# Plan 060 · Preserve season analytics when a refresh times out

> Archived December 4, 2026. App committed and verified locally. See the [implementation receipt](#implementation-receipt).

## Status

- **State**: Implemented and locally verified. Codex prepared and executed this plan for TRR-CODE-04 on 2026-12-04.
- **Priority**: P1 · **Effort**: M · **Risk**: MED · **Category**: correctness
- **Owner**: TRR-APP season social analytics. **Depends on**: none.
- **Planned at**: commit `f86fca9785910a88bcf62d23e68ee5997d206bb9` in TRR-APP.
- **Expects to modify**: `apps/web/src/components/admin/season-social-analytics-section.tsx`, `apps/web/src/components/admin/season-social-analytics/section-types.ts`, `apps/web/src/components/admin/season-social-analytics/SeasonSocialOverview.tsx`, and new `apps/web/tests/season-social-analytics-refresh.test.tsx`.

Execute source changes from the TRR-APP Git root. Compare the current commit and working diff for the scoped paths with the baseline. Read the direct analytics route and status helper as contract references. Preserve the existing route and snapshot response contracts, Section cache key structure, and backend timeout tiers.

## Why this matters

A direct season analytics timeout returns a 200 response that contains a degraded flag and placeholder zeros. The client currently accepts it as a fresh analytics snapshot, advances the success timestamps, and writes the zero payload into browser storage. In the offline audit the active response handler recorded success, cached zero posts, and left the analytics warning unset. A normal page bootstrap uses the separate snapshot route. Sync progress, finalization, and cancellation still call the affected direct route.

## Behavior at the audit baseline

| Path | Behavior to account for |
| --- | --- |
| `apps/web/src/app/api/admin/trr-api/shows/[showId]/seasons/[seasonNumber]/social/analytics/route.ts:35` and `:127` | The adapter returns `{ degraded: true, degraded_reason: "backend_timeout", summary: { … } }` and a diagnostic header. Real successful analytics can have zero totals with no degraded flag. |
| `apps/web/src/components/admin/season-social-analytics-section.tsx:410` and `:430` | Local storage uses the show, season, source scope, platform and week. The request key also includes the analytics view. The existing view guard cannot by itself distinguish a late response for a previous week or platform. |
| `season-social-analytics-section.tsx:716`, `:752` and `:807` | Cache hydration accepts any `analytics` payload at the current version. Persistence writes that value with `last_updated` and per-section success times. Direct success writes data and both timestamps before its caller sees the result. |
| `season-social-analytics-section.tsx:1538`, `:2015`, `:2323` and `:2693` | Snapshot bootstrap is a separate request. Direct fetch callers use it for refresh side effects. A thrown refresh error can enter the cancellation error handling. Maintain action outcomes on the new degraded branch. |
| `apps/web/src/components/admin/season-social-analytics/status-and-request-helpers.ts:242` and `:653` | The summary number formatter coalesces missing to zero. The existing section banner recognizes a bounded “timed out” warning and uses the prior per-section timestamp for stale data. The formatter is also used by genuine metrics elsewhere. |

## Implementation

### 1. Recognize a degraded direct refresh before applying it

Type the direct response flag at the analytics response boundary, next to the existing types. Treat `degraded === true` as an unavailable refresh, including the existing `backend_timeout` reason. Preserve the ordinary success branch for zero as well as positive values. Classify from the body so the marker survives the existing JSON adapter.

In `fetchAnalytics`, apply the analytics error only to the active request key and view. Retain the last analytics data for that scope, `lastUpdated`, and `sectionLastSuccessAt.analytics`. Supply a short “Social analytics refresh timed out” warning through the existing analytics section state. Resolve the degraded refresh as a handled outcome. The current sync or cancel action keeps its own result. Preserve existing non-OK and thrown request error handling. When the next valid direct response for the current scope succeeds, clear only the analytics warning, store the data, and advance timestamps.

Use the existing request map and current-view behavior. Tie the application of results, including the warning and timestamps, to the current request key and its request instance. A result that resolves after a filter change or view re-entry should have no effect on the current scope. Keep deduplication and cleanup keyed to the actual in-flight request.

**Check** with the focused component suite in Step 3. Drive the active direct path with a mocked timeout envelope after a real-shaped snapshot. Confirm that the stale warning is visible, the previously displayed numbers survive, and sync or cancellation finishes as before. Repeat with a response that is late for the previous scope.

### 2. Keep old cache entries and the empty state truthful

On readback, treat a stored explicit degraded payload as unavailable. Discard that payload and its analytics success time from the hydrated view. Avoid giving the old timeout a trustworthy aggregate `last_updated`. Preserve valid targets and runs and their per-section timestamps. Keep real, previously cached zeros valid. Associate in-memory analytics and its timestamp with the cache key that supplied them. On a key change, use the matching cached value or the unavailable state until the new scope has a good snapshot. Use the same ownership check before persisting analytics. Keep the existing independent section state for targets and runs.

Where the overview would render zero from an absent analytics object, use the current analytics failure and unavailable state to show an explicit “Analytics unavailable” or an equivalent existing accessible placeholder. Keep the scoped last-good numbers visible when they exist. Limit the display change to analytics-dependent totals. Keep independent panels and their timestamps intact.

**Check** in the same suite. Seed a stored degraded snapshot and reload. Its counts and success time must never appear as current. Targets and runs remain available. A valid 200 response with genuine zero metrics clears the warning, renders real zeros, and updates the scoped cache.

### 3. Add a regression at the rendered season boundary

Use Testing Library and the Vitest setup reflected in `tests/reddit-window-post-loading.test.tsx`. Use the network payload fixture conventions in `tests/e2e/admin-fixtures.ts`. Render the actual season component. Mock authentication, Next navigation, grouped snapshot responses, and the existing direct-refresh trigger. The sync path accepts a shared SSE update through `useSharedSseResource`. Starting the existing sync flow with a fake successful response and emitting its update exercises `fetchAnalytics`. An active run terminal transition or the existing cancel action is also a suitable trigger. Use one real entry point and fake timers for throttle or clock checks. Keep the test free of render-only production exports and real timers or services.

| Scenario | Observable result |
| --- | --- |
| Successful snapshot with nonzero totals, then direct degraded 200 | Old totals and old success time remain. Warning appears. Round-trip browser storage still contains the last good analytics. |
| First load has no successful analytics or has a legacy cached degraded result | Unavailable state appears. No fake zero or newly fresh analytics marker appears. |
| Direct response arrives for a previous filter/view | Current scope, cache and warnings are unaffected by the old response. |
| Valid zero response after a failure | Real zeros render and save. The analytics warning clears and the successful refresh time advances. |

**Commands** from TRR-APP. Run once against the buggy source when the new regression is ready, then after the fix.

~~~sh
pnpm -C apps/web exec vitest run -c vitest.config.mts --maxWorkers=2 \
  tests/season-social-analytics-refresh.test.tsx
pnpm -C apps/web run typecheck
~~~

Expect the first run with new assertions to fail because zero replaces the retained snapshot or the cache accepts degraded data. Expect the focused suite and typecheck to pass after the fix. Run the app's quick validation when the affected checks require it. Use the declared Portless admin route for the user-visible smoke, with mocked or authorized data.

## Acceptance and scope boundary

- Accept when all four scenarios pass, the active direct route still accepts real zero, and the diff preserves the snapshot API, cache scope boundaries, and sync/cancel action results.
- No producer contract change is needed for this design. If current source uses a different envelope, or an independently changed snapshot now also emits the same degraded placeholder, recheck the affected callers and update the plan before broadening it.
- If exercising the direct branch appears to require a test-only export or a real worker run, use the existing action or stream entry point with a controlled fixture. Escalate only an unresolved boundary or test-environment dependency.
- Record source checks separately from browser or deployed acceptance. Update the workspace index row after the evidence establishes the corresponding state.

## Implementation receipt

- TRR-APP committed `9306b36f`. The component keeps the last successful analytics and timestamps for the active cache key and rejects a late response for a previous scope.
- Three rendered component tests covered a timeout during cancellation, a legacy degraded cache followed by a valid zero, and a late response from a different season. App typecheck and `make app-validate-quick` passed.
- The app-only Portless run showed a valid count and then the unavailable state with a timeout warning after a legacy degraded cache entry was seeded on the named season social route. The cancellation and recovery cases use the rendered component fixtures.

- App delivery ended at local verification. The full production build and app deployment were skipped.

## Lifecycle evidence

```json
{
  "schema_version": 1,
  "findings": ["TRR-CODE-04"],
  "planned_at": "f86fca9785910a88bcf62d23e68ee5997d206bb9",
  "scope": [
    "apps/web/src/components/admin/season-social-analytics-section.tsx",
    "apps/web/src/components/admin/season-social-analytics/section-types.ts",
    "apps/web/src/components/admin/season-social-analytics/SeasonSocialOverview.tsx",
    "apps/web/tests/season-social-analytics-refresh.test.tsx"
  ]
}
```
