# Anonymous FxTwitter integration — 2026-11-13

## Handoff Snapshot
```yaml
handoff:
  include: true
  state: blocked
  last_updated: 2026-11-13
  current_phase: "Anonymous backend deployed and verified; public persistence held"
  next_action: "Make stored-profile consumers null-safe before migration and persistence; build and release app separately"
  detail: self
```

Owner: chat 01a1d665-6617-77b2-8eb1-221992a58dd4. Existing checkouts retained;
unrelated changes preserved. Backend commit 1acbf51a; app commit 25e3811a.

Backend deployed as Modal v210, tag twitter-public-rhoslc-20261113, to
admin-56995/main/trr-backend-jobs. Guarded deploy completed; readiness and API
health passed. Remote RHOSLC search returned 10, BravoTV profile 10, long post 1;
source hashes matched tested code and auth/persistence sentinel counts were zero.
No X secrets are attached to the probe. Seven unrelated live modules were preserved.
Prior deployment v209 remains rollback. No new schedules or services were enabled.

Local live acceptance: RHOSLC Latest/Top, from:BravoTV, combined query, technical
list 78783491, conversation and BravoTV profile returned 40 posts over 2 pages, with
new IDs on page 2. Numeric profile id:15169907 separately returned 20 + 20 new IDs.
The fixed UTC window returned 16 valid posts and stopped at the page limit; this
is partial coverage. Long post 2121297625022365945 matched retained independent
X full text: 410 Unicode code points, SHA256
1d7e162c6b47fc4394501a08f1096ab5f7da51d86b71c80c1502151d7e5c663f.
Three sampled explicit parent IDs passed independent X-owned checks.

Affected checks passed: initial 73 backend tests, contract 50, cancellation/API 47,
final checkpoint/context 48, worker cancellation/job 9 (overlapping groups, not a
unique sum). App 27 focused tests and scoped lint passed; five isolated browser
fixture flows passed. Test pools stayed within 2 workers / 512 MiB Node heap and
shared heavy-work admission. Existing passing evidence was reused.

Persistence remains OFF in API/app. Candidate migration
20261113224500_twitter_public_nullable_observations.sql is NOT APPLIED. Internal
known-value merge passed real PostgreSQL checks in a rolled-back temporary copy
of the actual table: null/zero, JSONB, precise dates, field provenance and protection
of associated rows; zero production rows written. The claim-bound checkpoint
adapter is internal and gated; no live worker dispatch caller or ingestion schedule.

Remaining persistence prerequisites: profile_reads.py exposes standalone Twitter
rows, but social_season_analytics_impl.py profile metric mapper and summary SQL
still coerce missing counts to 0. Stored profile UI and comment joins also need
consumer acceptance before writes. Query-run required date bounds need an explicit
policy for unbounded queries. Do not set consumer_nulls=true or accept public
persist until these consumers, migration and end-to-end database reads pass.

App opt-in is committed and locally tested, NOT production-built or deployed.
No full app build was authorized. Existing local /admin/social returns 500 from
Next routeModule.ensureInstrumentation/runtime version drift; fixture success is
not live-page proof. No shared server or user browser session was restarted.

Evidence: /Users/thomashulihan/Documents/Codex/2026-11-13/mov/outputs/trr-x-acceptance.
Recovery: /Users/thomashulihan/.codex/tmp/trr-x-01a1d665. Retain the exact release
archive/manifest, original runtime module archive and deployment receipts until
v210 is superseded by a verified release. Expanded release copy is disposable
only after archive verification. Git commits retain task source separately.

Release source archive release-v210.tar.gz verified against all 1065 manifest
entries; expanded release and truncated diagnostic output moved to actual Trash.
Other evidence/recovery files retained. Full backend/app patches are redundant
with commits but retained as small release audit receipts; not runtime dependencies.

Workspace handoff index closeout was attempted. It is blocked by unrelated
reddit-anchor-recovery-2026-10-23.md missing its Handoff Snapshot. This task's
snapshot is valid; no other task record was changed. Remote fetch found backend
origin/main advanced to 8758b5eb during work (typing/integration fixes). Local
main is 1 ahead / 1 behind; its other active integration worktree is retained. Do not
push or reset it; reconcile task changes with that owner before publication.
App main is 1 ahead; all task commits remain local. No branch/worktree was deleted.
