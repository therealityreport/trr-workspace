# Plan 062 · Show when brand social metrics are unavailable

> Archived December 4, 2026. App committed and verified locally. See the [implementation receipt](#implementation-receipt).

## Status

- **State**: Implemented and locally verified. Codex prepared and executed this plan for TRR-CODE-06 on 2026-12-04.
- **Priority**: P2 · **Effort**: M · **Risk**: MED · **Category**: correctness
- **Owner**: TRR-APP brand profile API and cards. **Depends on**: none.
- **Planned at**: commit `f86fca9785910a88bcf62d23e68ee5997d206bb9` in TRR-APP.
- **Expects to modify**: `apps/web/src/lib/server/admin/brand-profile-repository.ts`, `apps/web/src/lib/admin/brand-profile.ts`, `apps/web/src/app/brands/[brandSlug]/page.tsx`, and new `apps/web/tests/brand-profile-social-metrics.test.tsx`.

Execute source changes from TRR-APP. Compare the scoped paths and local working diff with the baseline. The brand page already had local edits during planning. Preserve them and establish ownership if they overlap the metric card. Read the brand profile GET and cache owner as contract references.

## Why this matters

The brand repository returns null for an unavailable account summary and uses zero for all three missing account metrics. It also accepts valid summary objects whose individual metrics are missing and uses zero for those fields. A synthetic probe showed that a missing summary and a measured zero both reached the card as the same three values. The repair preserves a measured zero and gives unavailable metrics an explicit display while the account stays visible.

## Behavior at the audit baseline

| Owner | Evidence and contract |
| --- | --- |
| `apps/web/src/lib/server/admin/brand-profile-repository.ts:192` | `fetchBackendJson` returns null for non-OK responses, invalid JSON, or unavailable backend/auth configuration. A rejected fetch follows the existing route error path. |
| `brand-profile-repository.ts:217`, `:273` and `:321` | In the implementation baseline, the repository's `asNumber` had three callers, for posts, engagement, and views. It returned zero on invalid input. `loadBrandSocialProfiles` used `?? 0` for an entirely missing summary. Account identity and assigned shows were still present. |
| `apps/web/src/lib/admin/brand-profile.ts:110` | The `BrandProfileSocialProfile` wire type requires numeric totals. The brand page reads these three fields. Preserve the field names in the JSON shape. |
| `apps/web/src/app/api/admin/brands/profile/route.ts:36` and `:50` | The cached response is keyed by verified admin, slug, and normalized search. A `refresh` request bypasses reads and uses a separate in-flight key. Default cache duration is 10 seconds. |
| `apps/web/src/app/brands/[brandSlug]/page.tsx:53`, `:243` and `:329` | The real brand page loads the authenticated profile and formats all three numbers with `toLocaleString`. Other count call sites use the same numeric formatter. |

The new semantics apply to three fields in brand social profiles. Preserve account identity, sorting, source scope, assigned shows, links, existing auth isolation, and other brand numeric fields.

## Implementation

### 1. Carry unknown values through the brand response

Make `total_posts`, `total_engagement`, and `total_views` nullable in the private `SocialProfileSummary` DTO and the public TypeScript `BrandProfileSocialProfile` type. Keep keys present. Introduce a small metrics-only conversion next to the local numeric handling, or reuse a matching finite-value parser if one exists. Preserve finite numeric values and the currently accepted nonempty numeric strings, including zero. Use null for missing values, empty strings, malformed values, and nonfinite numbers. Leave the existing general `asNumber` users on their current contracts.

In `loadBrandSocialProfiles`, carry null for each metric where the per-account summary is unavailable or lacks that field. Keep the fallback handle and platform, profile and avatar URL handling, sorting, and assigned show links. Limit this repair to the existing nullable summary path. Preserve current route error handling for rejected requests and other profile loads.

**Check** the data boundary with a mixed fixture. Supply one unavailable summary, one successful summary with numeric zero, and one successful summary with a positive numeric string and an invalid or missing field. Assert the exact metric JSON values and the identity and assigned shows. Use offline stubs for requests and existing admin context. Verify that a genuine zero stays numeric through the GET payload.

### 2. Render unavailable counts in the brand social cards

Use a card-specific display branch for the three nullable metrics. Render “Unavailable” when the value is null, and retain the page's numeric formatting for real numbers. A legacy payload with an omitted field should also present “Unavailable.” Keep the account and canonical link visible. Continue rendering genuine zero and positive numbers as today. Scope changes to the social card metric rendering. Keep the page's numeric formatter and non-social uses on their current contract.

Keep the route's existing actor-scoped cache and TTL. A cached partial profile should carry null values, so a cache hit cannot transform them into measured zeros. The existing explicit refresh path should be able to replace a cached partial summary when upstream returns usable metrics. Preserve the shared promise/data cache and its scope. There is no need to bypass caching for all null metrics because a provider may legitimately leave a field unset.

**Check** the rendered boundary with a mixed response and the existing `fetchWithAuth` mock pattern in `tests/profile-flows.test.tsx`. Render the actual brand page using mocked Next navigation. Assert the labels and their values within the correct account cards, plus the canonical links. Reuse the mixed payload for a route test that reads the cached result and then uses explicit refresh to recover known values. Use fake timers if an assertion depends on TTL.

### 3. Run the focused checks

Extend the app's existing Vitest setup with `apps/web/tests/brand-profile-social-metrics.test.tsx`. Use existing mockable API, auth and route boundaries. Reach the repository through `getBrandProfileBySlug` or the brand GET with fake upstream responses, and render the brand page with the resulting fixture. Avoid a test-only export of the internal metric mapper. Verify an unavailable metric, a genuine zero, and positive counts alongside a missing field. If a simple negative check can assert the pre-fix state, run it before changing the mapper.

**Commands** from TRR-APP.

~~~sh
pnpm -C apps/web exec vitest run -c vitest.config.mts --maxWorkers=2 \
  tests/brand-profile-social-metrics.test.tsx
pnpm -C apps/web run typecheck
~~~

The new regression should fail before the fix on the unavailable account or field represented as zero. After the fix, the test and typecheck pass and the app's known consumers handle nullable metrics. Verify the visible card on the affected named local route with mocked or authorized data when implementation is ready. Follow the workspace app validation and full-build approval rules.

## Acceptance and scope boundary

- API, cached result, and UI preserve the same three states for each metric. A missing value is null and displayed as unavailable. A measured zero appears as zero and a known number displays as a formatted value.
- The whole card and linked profile remain available when a summary read returns no metrics. The successful account beside it remains complete. The cache remains user-scoped.
- If a caller requires the old numeric-only shape, identify it with a failing affected consumer check before changing the shared contract. Keep the fix within the brand profile surface. If diagnostics show the upstream API itself fabricates zeros, handle that separately with evidence from the owning backend.
- Record the source and app verification in the workspace plan index.

## Implementation receipt

- TRR-APP committed `89db2312`. The three metric keys carry null when unavailable. Existing finite values and measured zero travel through the admin profile response and actor-scoped cache.
- The regression reproduced the fabricated zeros before the repair. It passed after the change across the GET route, cache hit, separate actor, explicit refresh, and rendered cards. The named `/brands/bravo` smoke confirmed unavailable values, zero, and a formatted positive count with mocked data.

- App delivery ended at local verification. The full production build and app deployment were skipped.

## Lifecycle evidence

```json
{
  "schema_version": 1,
  "findings": ["TRR-CODE-06"],
  "planned_at": "f86fca9785910a88bcf62d23e68ee5997d206bb9",
  "scope": [
    "apps/web/src/lib/server/admin/brand-profile-repository.ts",
    "apps/web/src/lib/admin/brand-profile.ts",
    "apps/web/src/app/brands/[brandSlug]/page.tsx",
    "apps/web/tests/brand-profile-social-metrics.test.tsx"
  ]
}
```
