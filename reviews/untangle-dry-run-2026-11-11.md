# TRR Untangle Codebase — detailed dry run

Date: 2026-11-11 (America/New_York). Scope: workspace, TRR-APP, TRR-Backend; structure, comments, and tests (Both/All).

## Outcome and limits

This report records 29 findings and proposed fixes. No fixes were applied. No application source, tests, settings, database state, or deployments were changed by this audit. This Markdown report is the only project deliverable written by the lead.

The review used the installed Untangle Codebase 1.0.0 skill. The user's dry-run limit overrides the skill's implementation and fix-until-clean steps. The review covered hidden dependencies, unnecessary dependencies, surplus, and special cases. Comments and tests were included without removal.

This is a detailed, risk-focused audit across all three repositories, not proof that every source line or special case has been reviewed. The import check covered 686 backend modules and 1,185 app modules. Source review concentrated on surveys, admin access, game preferences, social ingestion, worker composition, API/worker boundaries, runtime reconciliation, cleanup, and architecture checks. Browser behavior, production state, complete SQL/RLS behavior, and all external integrations remain unverified. No application test suite or production build was run.

### Source state

The existing checkout was used. The lead owns only this new report; helpers had read-only assignments. No branch or worktree was created or changed.

| Repository | Branch at intake | HEAD at intake |
| --- | --- | --- |
| Workspace | `main` | `6265fa3a22333e84527f5f4bea9ff5f281883895` |
| TRR-APP | `chore/repo-hygiene-2026-09-25` | `d9429e0a2035df3fe38e412a007bd517f90bdda4` |
| TRR-Backend | `chore/repo-hygiene-2026-09-25` | `23ec221787dd33451734c362b992ca980ee0977c` |

All three checkouts already had changes. Findings describe the inspected working files, not a clean commit or a deployed revision. Existing edits were preserved. Line references may move as other work continues.

### Evidence classes and priority

- **Reproduced:** a bounded local check demonstrated the result.
- **Source defect:** the code shows a concrete incorrect path, but the user workflow was not run.
- **Structural risk:** dependencies are confirmed; a production failure is not claimed.
- **Conditional risk:** the result needs a stated condition or a product decision.
- **Cleanup proposal:** a maintainability improvement; not a correctness blocker.
- **P1:** address before relying on the affected safety or correctness behavior. **P2:** planned correction. **P3:** optional cleanup or product completion.

## Checks performed

| Check | Result | Meaning |
| --- | --- | --- |
| `python3 scripts/architecture/check-import-graph.py --check-zero --max-cycle-details 8` | Failed, exit 1 | Backend: 686 modules, 2,145 edges, 3 cyclic groups, 1 social cyclic group, 0 detected legacy social imports, 1 nonliteral dynamic import. App: 1,185 modules, 3,092 edges, 0 cycles. |
| `python3 -B scripts/architecture/check-durable-contracts.py --boundary working-tree` | Passed, exit 0 | All 46 required contracts are tracked. Commit content and live behavior were not checked. |
| `TRR-Backend/.venv/bin/python scripts/architecture/check-hotspots.py --fail-expired --as-of 2026-11-11` | Failed, exit 1 | Expired reviews and exceptions, unnecessary exceptions, line-limit increases, and new unregistered large modules. See UT-05. |
| In-memory runtime-reconcile probes, with backend helper calls replaced by a fake | Reproduced UT-01 and UT-02 | External helper failure returned overall `ok`; missing artifact returned `ok`. No backend helper or network call ran. |
| Targeted source review by lead plus app/backend investigators | Completed within stated scope | Source references and fixes below. No live acceptance claim. |

The graph and hotspot checks ran through `codex-heavy`, one process at a time. These were static checks, with no worker pool or build. The exact failed graph messages included:

```text
failure=backend nonliteral dynamic import: TRR-Backend/trr_backend/socials/social_season_analytics_impl.py:65391 __import__(_provider_path)
failure=backend.cycle_count must be zero; current=3
failure=backend.social_cycle_count must be zero; current=1
```

## Decision log: proposed fixes above the problems they solve

### A. Give runtime verification one explicit result contract

Use a typed result with `ok`, `advisory`, `blocked`, `unknown`, and `skipped` states. Validate helper output, return codes, and component presence before constructing a summary. Make the status readers share this interpretation.

**UT-01 — P1 — External verification failure becomes success. Reproduced; hidden error contract.**

- Evidence: [workspace_runtime_reconcile.py:196](/Users/thomashulihan/Development/Projects/TRR/scripts/workspace_runtime_reconcile.py:196) discards the external helper's return code. Lines 200–201 only consume a nested `decodo` object. `_run_backend_script` produces a top-level blocked result when JSON is invalid, at line 78. That result is ignored and the default component stays `ok`.
- Trigger/effect: the external verifier exits nonzero with a top-level failure, or emits malformed output. The workspace can report successful reconciliation.
- Reproduction: with DB and Modal fake helpers returning `(0, {"state":"ok"})`, and external verification returning `(1, {"state":"blocked","reason":"script_output_invalid"})`, `run_runtime_reconcile()` returned `overall_state=ok` and `decodo.state=ok`.
- Fix: preserve the external return code, validate required component results, and map helper failure to an explicit failed or unavailable result. Retain a safe diagnostic reason.
- Regression check: nonzero exit, malformed JSON, missing `decodo`, valid advisory, and valid success must each produce the intended overall state.

**UT-02 — P2 — Missing or invalid evidence defaults to verified success. Reproduced helper behavior; latent consumer risk.**

- Evidence: [workspace_runtime_reconcile.py:48](/Users/thomashulihan/Development/Projects/TRR/scripts/workspace_runtime_reconcile.py:48) returns the all-OK default for a missing file, invalid JSON, or a non-object. [test_workspace_runtime_reconcile.py:26](/Users/thomashulihan/Development/Projects/TRR/scripts/test_workspace_runtime_reconcile.py:26) explicitly expects `ok` for a missing artifact.
- Effect: a caller of this helper cannot distinguish missing evidence from successful verification. Current search found its direct uses in tests; the shell startup reader separately reports missing evidence as `n/a`. This is not evidence that the current shell reader shows false success for a missing file.
- Fix: return `unknown` with a reason and use one reader contract. Rewrite the test to assert truthful absence, rather than preserve the current default.
- Regression check: missing, truncated, non-object, partial, valid, and legacy-provider artifacts.

### B. Make cleanup use an approved candidate manifest and actual Trash

Separate discovery from disposal. A candidate needs known ownership, no active use, and no required recovery dependency. File names and age are insufficient. Dispose only candidates verified safe for immediate permanent loss.

**UT-03 — P1 — Cleanup selects active or stateful directories as disposable caches. Source-backed safety defect.**

- Evidence: [cleanup-workspace-disk.py:126](/Users/thomashulihan/Development/Projects/TRR/scripts/cleanup-workspace-disk.py:126) selects `.logs`, `.playwright-profiles`, `.playwright-mcp`, `.emulator-data`, and the current `.next` output by existence. The main path enables cache selection by default at line 404 and applies the candidate list at line 474. No active-use or recovery check exists on that path.
- Trigger/effect: an operator uses apply mode while a selected directory contains active runtime data, retained browser state, emulator data, or required evidence. Confirmation of broad deletion does not establish that each candidate is disposable.
- Fix: distinguish generated outputs from persistent local state. Require explicit candidate evidence and recheck active dependencies immediately before disposal. Preserve uncertain candidates.
- Regression check: active `.next`, browser profiles, emulator state, and retained logs are excluded; verified stale build output is included. Tests must assert candidate eligibility, not merely require an apply flag.

**UT-04 — P1 — Cleanup permanently deletes selected directories. Source-confirmed policy mismatch.**

- Evidence: [cleanup-workspace-disk.py:317](/Users/thomashulihan/Development/Projects/TRR/scripts/cleanup-workspace-disk.py:317) calls `shutil.rmtree` or `unlink`. The CLI requires `--apply --confirm-delete-local-artifacts`, so this is not an unguarded automatic deletion. It nevertheless conflicts with the current required Trash workflow for these workspace artifacts.
- Fix: use the supported actual-Trash operation after UT-03's eligibility check. Record source, destination, and result. Keep required recovery outside Trash. Do not report Trash moves as permanently freed disk space.
- Regression check: a disposable fixture moves to Trash; protected and active fixtures stay in place; a failed move is reported without falling back to permanent deletion.

### C. Restore useful architecture gates without hiding debt

**UT-05 — P2 — Hotspot governance no longer passes on the current source. Reproduced validation error.**

- Evidence: [check-hotspots.py:516](/Users/thomashulihan/Development/Projects/TRR/scripts/architecture/check-hotspots.py:516) failed with the audit date. Reported reviews expired on October 18, 23, and 25. Examples of measured growth: `modal_jobs.py` 2,745 lines against 2,358; Instagram comments `fetcher.py` 10,534 against 8,934; `catalog_ingest.py` 3,570 against 2,942. New unregistered hotspots include `ingestion/canonical.py`, `ingestion/composition.py`, `repositories/reddit_workflows.py`, and `socials/tiktok/transports/web_api.py`.
- Effect: the gate cannot currently establish compliance with its own debt limits. A line count is a review signal, not proof of a bug. Generated files also appear among the failures; generated output needs a different ownership decision from hand-written modules.
- Fix: review each current exception and owner; remove obsolete exceptions; register new modules with concrete extraction plans. Separate generated-output policy from source complexity. Do not simply increase all ceilings or extend dates.
- Regression check: the focused hotspot check passes for reviewed metadata and still fails a synthetic unregistered or over-limit source file. Check baseline comparison against the intended reviewed ref.

### D. Model survey eligibility and request identity together

Use explicit eligibility states, keyed by survey/run/user, with authoritative submission counts. One request lifecycle should reject stale responses. A successful submission should update eligibility from the server and expose a new-response action only when permitted.

**UT-06 — P2 — Old survey requests can overwrite current state. Source defect under out-of-order responses.**

- Evidence: [useNormalizedSurvey.ts:76](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/hooks/useNormalizedSurvey.ts:76) has no abort or request-generation check. Effects at lines 163 and 168 fetch on mount/slug and auth changes. Every completion writes the same state.
- Effect: a slower request for an earlier slug or user can overwrite a newer result, including `canSubmit` and submission counts.
- Fix/check: key the request by slug and user; discard stale success and failure results. Test reversed response order, sign-out, and slug changes.

**UT-07 — P2 — The UI treats every successful submission as the final allowed submission. Source contract mismatch.**

- Evidence: [useNormalizedSurvey.ts:144](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/hooks/useNormalizedSurvey.ts:144) always sets `canSubmit=false`. [NormalizedSurveyPlay.tsx:299](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/components/survey/NormalizedSurveyPlay.tsx:299) replaces the form after any success. The [active-run route:48](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/api/surveys/[surveySlug]/active-run/route.ts:48) supports `max_submissions_per_user` above one.
- Effect: the current view offers no second response even when the server permits one. Reloading may restore eligibility; the report does not claim the server rejects valid second submissions.
- Fix/check: refresh or return authoritative eligibility; provide a deliberate new-response flow. Test a limit of two and a final limit response.

**UT-08 — P2 — Signed-out visitors are told they already submitted. Source defect.**

- Evidence: the [active-run route:42](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/api/surveys/[surveySlug]/active-run/route.ts:42) returns `canSubmit=false` for signed-out visitors. The view at line 299 uses the same branch for all false values and displays “You have already submitted this survey.”
- Fix/check: distinguish sign-in required, unavailable run, allowed, and limit reached. Render and test each reason.

**UT-09 — P2 — Token acquisition can escape the survey error path. Source defect.**

- Evidence: [useNormalizedSurvey.ts:109](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/hooks/useNormalizedSurvey.ts:109) awaits `getIdToken()` before the `try` block.
- Effect: a rejected token promise rejects `submit()` instead of returning `false` and setting its error state.
- Fix/check: include authentication in the guarded submission lifecycle. Test a rejected token request, no user, server error, and success.

### E. Share preference loading and daily-puzzle time rules

**UT-10 — P2 — Late preference reads can overwrite newer choices or another user's state. Source race risk.**

- Evidence: [Realitease page:564](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/realitease/play/page.tsx:564) and [Bravodle page:340](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/bravodle/play/page.tsx:340) load preferences without an obsolete-request guard.
- Fix: share a controller that binds reads to user identity and tracks local edits made during loading.
- Regression check: delayed read, edit before read completion, account switch, and sign-out.

**UT-11 — P2 — Storage reads can break initial rendering and accept invalid values. Conditional source defect.**

- Evidence: [Realitease page:407](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/realitease/play/page.tsx:407) and [Bravodle page:336](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/bravodle/play/page.tsx:336) read `localStorage` without a guard and cast arbitrary stored strings to the desired type.
- Trigger/effect: storage access throws, or a retained value is no longer valid. Initial state can fail or become invalid.
- Fix/check: safe reads with an explicit allowed-value parser and default. Test throwing storage, invalid strings, and valid stored choices.

**UT-12 — P2 — An open page keeps the previous daily puzzle date. Conditional product defect.**

- Evidence: [Realitease page:403](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/realitease/play/page.tsx:403) and [Bravodle page:363](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/bravodle/play/page.tsx:363) memoize the date with no dependencies.
- Effect: a tab left open across the boundary retains its original key. Whether an in-progress game should continue is a product choice; a new-game flow should use the intended current date.
- Fix/check: define timezone and in-progress rollover policy once; refresh on the boundary or visibility event. Test before/after the boundary and a suspended tab.

### F. Make admin access policy and failure states explicit

**UT-13 — P2 — Local bypass rules disagree. Source-confirmed policy drift.**

- Evidence: [useAdminGuard.ts:43](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/lib/admin/useAdminGuard.ts:43) grants bypass when the helper permits it **or** the hostname is local. [dev-admin-bypass.ts:23](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/lib/admin/dev-admin-bypass.ts:23) requires an explicit flag in production. The second condition defeats that requirement in the hook. Server checks remain in [auth.ts:471](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/lib/server/auth.ts:471).
- Effect: a production-mode build on a local hostname may show an authorized UI while server requests fail. This is not evidence of a server authorization bypass.
- Fix/check: use the declared client policy consistently and test its contract with server enforcement for local/nonlocal hosts, development/production, and explicit true/false flags.

**UT-14 — P2 — Admin-check outages have no explicit recoverable state. Source risk.**

- Evidence: [useAdminGuard.ts:248](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/lib/admin/useAdminGuard.ts:248) ends loading when the check is unavailable without exposing an unavailable state and retry action.
- Effect: the initial failure leaves access false; recovery depends on another auth event or remount.
- Fix/check: return loading, allowed, denied, and unavailable separately; provide bounded retry. Test failure then recovery without page reload. Preserve denial on genuine authorization failure.

### G. Move backend capabilities below API adapters and compose them explicitly

**UT-15 — P1 structural priority — Extracted social modules still depend on monolith initialization. Confirmed structural risk and graph failure.**

- Evidence: [social_season_analytics_impl.py:65358](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/social_season_analytics_impl.py:65358) publishes provider state into many modules; line 65391 uses `__import__(_provider_path)`. [account_profile/common.py:345](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/read_models/account_profile/common.py:345) and line 374 depend on this provider publication.
- Effect: a module appears separated but relies on startup order and a roughly 65,000-line implementation. The graph gate rejects the dynamic import; no production import crash was reproduced.
- Fix: extract named, typed capabilities into stable domain modules. Make a composition root pass them to consumers. Do not widen the dynamic-import allowlist merely to clear the gate.
- Regression check: import and exercise each leaf with fake capabilities before importing the monolith; verify startup and missing-provider errors.

**UT-16 — P2 — Worker health and queue status depend on private mutable provider state. Structural risk.**

- Evidence: [worker_health.py:18](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/control_plane/worker_health.py:18), lines 28 and 62, and [queue_status.py:12](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/control_plane/queue_status.py:12) reach through provider namespaces for helpers, cache values, and locks.
- Fix: give heartbeat, auth, and cache invalidation explicit owners and public operations. Preserve concurrency semantics during extraction.
- Regression check: health behavior and concurrent cache invalidation through those public operations, without private-namespace mutation.

**UT-17 — P2 — Capacity defaults are copied across admission and execution. Hidden-link risk.**

- Evidence: [ingestion/admission.py:22](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/admission.py:22), [social_season_analytics_impl.py:2134](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/social_season_analytics_impl.py:2134), and [modal_jobs.py:399](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/modal_jobs.py:399).
- Effect: an unlinked change can make admission and execution disagree. Some Modal values intentionally override defaults; unequal values alone are not a bug.
- Fix/check: one stage/capacity specification with explicit runtime overrides. Test missing environment values, configured overrides, and agreement between admission and dispatch.

**UT-18 — P2 — Admin operation assembly depends on private HTTP-router members. Structural risk.**

- Evidence: [admin_operation_bootstrap.py:32](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/pipeline/admin_operation_bootstrap.py:32) imports ten routers; lines 76–106 bind private functions and request models by name.
- Effect: HTTP refactors can break background operations only when the affected path runs.
- Fix/check: put domain use cases and command contracts below routers. Bind both HTTP and worker adapters to them. Exercise every registered operation and fail missing bindings at startup.

**UT-19 — P2 — BravoTV and Modal workers import router implementations. Structural risk.**

- Evidence: [media/bravotv/run_service.py:194](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/media/bravotv/run_service.py:194), [modal_jobs.py:1342](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/modal_jobs.py:1342), and line 2238.
- Fix/check: extract people matching, news, and official-image use cases into domain services. Verify worker imports without API routers, then exercise HTTP and worker adapters with the same fixtures.

**UT-20 — P2 — Ingestion domain commands depend on HTTP schema ownership. Structural risk.**

- Evidence: [command_service.py:16](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/command_service.py:16) and [admission.py:18](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/admission.py:18) import command types owned by the API layer.
- Fix/check: define transport-independent commands in the ingestion domain; translate versioned API input at the edge. Check serialization compatibility and import domain code without `api`.

**UT-21 — P2 — Compatibility aliases and patch bridges preserve hidden test dependencies. Structural/test risk.**

- Evidence: [repositories/social_season_analytics.py:5](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/repositories/social_season_analytics.py:5) replaces its `sys.modules` entry. [provider_registry.py:69](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/provider_registry.py:69) propagates private mutations. [test_legacy_launch_admission.py:62](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/tests/ingestion/test_legacy_launch_admission.py:62) relies on the bridge.
- Fix: migrate real consumers to public contracts and inject test collaborators. Remove bridges only after proving callers are migrated.
- Regression check: retain the meaningful admission-rejection assertion at test line 81; rewrite setup without private patch propagation. Keep explicit compatibility coverage until retirement.

### H. Break the three actual backend dependency cycles

The checker reports strongly connected groups: modules that can reach one another through imports. Its printed alphabetical list is not a literal sequential call chain. These are architecture failures, not proof that Python currently crashes while importing them.

**UT-22 — P1 structural priority — Ingestion and Instagram transport form a large cyclic group. Reproduced graph failure.**

- Concrete back-edge: [comments_scrapling/fetcher.py:6501](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/instagram/comments_scrapling/fetcher.py:6501) imports `DispatchTurn`; [reply_dispatch_turn.py:46](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/instagram/comments_scrapling/reply_dispatch_turn.py:46) imports the fetcher and line 66 calls its private lock-key helper. [ingestion/comments.py:687](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/comments.py:687) also imports fetcher parsing behavior.
- Fix: put lock-key/pacing primitives and source reply-completeness rules below both transport and orchestration. Removing these edges is a starting slice; the full group must be checked for remaining cycles.
- Regression check: pacing concurrency/deadlines, reply-completeness fixtures, isolated imports, then the focused graph gate.

**UT-23 — P2 — Composition, runtime, and worker depend on each other. Reproduced graph failure.**

- Evidence: [composition.py:961](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/composition.py:961) constructs `Worker`; [worker.py:317](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/worker.py:317) imports `composition.build_worker`; composition line 1000 imports runtime reservation; [runtime.py:33](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/ingestion/runtime.py:33) imports composition configuration, and line 237 imports its scheduler builder.
- Fix/check: keep composition above runtime and worker; pass constructed dependencies down. Move the reservation protocol to a stable lower module. Test CLI entrypoints, scheduler construction, and local/Modal reservation behavior before rerunning the graph check.

**UT-24 — P2 — Reddit execution and legacy workflows form a cycle. Reproduced graph failure.**

- Evidence: [reddit_execution.py:17](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/repositories/reddit_execution.py:17) imports discovery, refresh, and workflows; [reddit_refresh.py:3506](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/repositories/reddit_refresh.py:3506) imports execution. [reddit_workflows.py:1307](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/repositories/reddit_workflows.py:1307) imports refresh; line 2032 imports runtime, while [reddit_runtime.py:9](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/repositories/reddit_runtime.py:9) imports workflows.
- Fix/check: extract matching helpers and scheduling interfaces from legacy refresh. Compose execution and runtime at entrypoints. Test discovery/classification, capture scheduling, and legacy/V2 routing, then check the graph.

### I. Give pause persistence an observable outcome; separate client and HTTP code

**UT-25 — P2 — A safety pause can fail silently. Operational risk, not a reproduced incident.**

- Evidence: [comments_scrapling/job_runner.py:1901](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/socials/instagram/comments_scrapling/job_runner.py:1901) treats safety-pause persistence as best-effort and catches any failure through line 1915.
- Effect: after repeated blocking, a database error may leave the pause unapplied. The intended preservation of completed shard work is valid and must remain.
- Fix/check: record pause persistence failure and retry through the durable control plane without discarding completed work. Test DB failure, later recovery, and successful pause enforcement. Keep the explanatory comment until its policy changes.

**UT-26 — P2 — The reusable computer-use client imports API/auth machinery. Unnecessary dependency.**

- Evidence: [clients/computer_use.py:1](/Users/thomashulihan/Development/Projects/TRR/TRR-Backend/trr_backend/clients/computer_use.py:1) mixes FastAPI/auth and client responsibilities; lines 41–58 continue the coupling.
- Fix/check: separate the HTTP adapter, shared data types, and reusable client. Test standalone client imports and endpoint authorization independently.

### J. Keep tests that prove behavior; remove false confidence and repeated prose

**UT-27 — P2 — A live smoke test can pass without either expected outcome. Source-confirmed test defect.**

- Evidence: [admin-cast-tabs-live-smoke.spec.ts:32](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/tests/e2e/admin-cast-tabs-live-smoke.spec.ts:32) converts both dialog/warning timeouts to `null`. The fallback branch then checks only that the URL stays pending; no visible warning is required when both waits fail.
- Fix/check: require a visible dialog or the visible pending warning. Add a negative fixture with neither outcome and prove the test fails. For cancellation, use a controlled long-running fixture; retain live smoke coverage as supplemental. An environment skip or a fast completed operation is not automatically a useless test.

**UT-28 — P3 — Some tests and comments follow code spelling rather than behavior. Cleanup proposal.**

- Evidence: [reddit-community-view-page.test.tsx:59](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/tests/reddit-community-view-page.test.tsx:59) checks source strings and layout. The [survey submit route:42](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/api/surveys/[surveySlug]/submit/route.ts:42) includes comments such as “Get active run”; similar labels repeat adjacent operations.
- Fix: replace behavior-oriented source-string checks with route behavior tests. Keep a separate static check only where source placement is the actual architecture contract. Remove comments that only restate implementation during an authorized edit; preserve external constraints and policy explanations.
- Regression check: a behavior-preserving rename should pass; a broken route should fail. Do not delete meaningful tests based on age, skips, slowness, or private setup alone. No broad dead-code deletion was justified by this review.

**UT-29 — P3 — New Survey is an unfinished visible action. Source-confirmed product gap.**

- Evidence: [admin/surveys/page.tsx:135](/Users/thomashulihan/Development/Projects/TRR/TRR-APP/apps/web/src/app/admin/surveys/page.tsx:135) presents a button whose action is a “coming soon” alert.
- Fix/check: connect the control to the intended creation flow or clearly present it as unavailable. The product choice must precede implementation. Test the chosen interaction and permissions.

## Proposed implementation order — not executed

1. Correct runtime result semantics (UT-01–02), cleanup eligibility and Trash behavior (UT-03–04), and the false-positive smoke assertion (UT-27).
2. Implement one survey request/eligibility model (UT-06–09). Add the targeted failing regressions first where practical.
3. Unify admin policy and recoverable access states (UT-13–14), then preferences and the agreed date policy (UT-10–12).
4. Extract stable backend primitives for the three cyclic groups (UT-22–24). Keep each coupled change with one owner. Do not combine all backend extractions into one uncontrolled rewrite.
5. Replace implicit social provider publication and API-owned worker contracts in bounded slices (UT-15–21, UT-26). Implement shared contracts backend-first, then verify app consumers.
6. Make safety-pause persistence observable (UT-25), review hotspot ownership (UT-05), and perform approved comment/test/product cleanup (UT-28–29) last.

For implementation, each slice needs its affected behavior tests and contract checks. Source checks do not establish deployed runtime behavior. Backend runtime changes would require the existing target-specific Modal procedure; this dry run does not deploy them. Full app builds retain the project's current-chat approval requirement. Do not widen scope to a full test suite merely to complete a local slice.

## Completion record

- Audit deliverable: findings, proposed fixes, evidence classes, and regression checks recorded.
- Application fixes: none applied; all findings remain open.
- Backend/API: static graph and source review only; no live API test.
- App: source review and static graph only. TRR-APP build: not applicable (audit/report only).
- SQL: no mutations or ownership changes; no live schema/RLS acceptance claim.
- Modal: no deployment needed or performed for this audit.
- Browser: not used; no startup target or visual acceptance claimed.
- Cleanup: no task build, worktree, installation, or temporary environment was created. No existing artifact was deleted or moved. This report is retained as the requested deliverable.
- Delegation: app and backend investigations used Jev-prepared native helpers. Exact instruction matching is unverified because native input is encrypted; host identity and selected model/effort were reconciled. The lead retained final judgment and report ownership.
