# Scrapling Transport Migration Guide

Use this guide when adding or changing Scrapling-backed social scrapers. The
shared adapter is `trr_backend.socials.scrapling_transport`.

The adapter owns cross-platform transport glue only. Platform modules still own
scrape policy, request construction, parsing, persistence, queue behavior, and
operator-facing semantics.

## Shared Adapter Owns

Keep these concerns in `trr_backend.socials.scrapling_transport`:

- lazy Scrapling fetcher construction:
  - `build_fetcher`
  - `build_dynamic_fetcher`
  - `build_stealthy_fetcher`
- lazy `ProxyRotator` construction through `build_proxy_rotator`
- simple cookie mapping to browser cookie records through `cookies_to_scrapling`
- response-cookie merge helpers through `merge_response_cookies`
- redaction-safe cookie diagnostics through `safe_cookie_metadata`
- redaction-safe runtime package metadata through `scrapling_runtime_metadata`
- early proxy conflict checks through `assert_no_conflicting_scrapling_proxies`
- Decodo username session shaping through `apply_decodo_session_affinity`
- shared default transport constants:
  - `DEFAULT_TIMEOUT_MS`
  - `DEFAULT_MAX_TRANSIENT_RETRIES`
  - `DEFAULT_BASE_BACKOFF_SECONDS`
  - `DEFAULT_TRANSPORT`
  - `SCRAPLING_BROWSER_LOCALE` (`en-US`) for deterministic browser-backed requests
- clear runtime errors when `scrapling[fetchers]` is missing
- a stable `scrapling_proxy_conflict` reason when callers mix session-level and
  per-request proxy modes
- helpers that can be reused by Instagram, TikTok, Threads, or future Scrapling
  lanes without importing platform modules

Migration status: TikTok and Threads proxy modules use the shared rotator/session helpers. Instagram posts and comments still construct `ProxyRotator` in their platform proxy modules and use `instagram/_proxy_sessions.py` for Decodo username shaping. Treat these as remaining migration seams; do not assume runtime parity from shared signatures.

The adapter must stay import-light. Importing it should not import Scrapling
until a builder function is called.

## Platform Modules Own

Keep these concerns in the platform package, not in the shared adapter:

- endpoint URLs, doc ids, request params, headers, and GraphQL variables
- platform-specific session resolution and auth validation
- platform-specific proxy env names and provider policy
- browser warmup strategy and page-token extraction
- retry budgets that differ from the shared default
- pacing, backoff escalation, and rate-limit policy
- parser behavior and response-shape compatibility
- persistence into social tables
- queue stages, worker lanes, cancellation, and active-run locks
- operator routes, API payloads, and progress response fields
- platform-specific runtime metadata beyond generic safe transport metadata

Examples of platform-owned packages today:

- `trr_backend.socials.instagram.posts_scrapling`
- `trr_backend.socials.instagram.comments_scrapling`
- `trr_backend.socials.tiktok.posts_scrapling`
- `trr_backend.socials.threads.posts_scrapling`
- `trr_backend.socials.instagram.runtimes.scrapling_runtime`

## Migration Steps

1. Identify duplicated transport glue in the platform module.

   Good candidates are direct Scrapling fetcher imports, cookie conversion,
   proxy rotator construction, response-cookie merging, and cookie metadata
   redaction.

2. Move only platform-neutral behavior into the shared adapter.

   Do not move URLs, env names, parser code, job-runner decisions, or DB writes.

3. Replace platform imports with shared adapter imports.

   Prefer:

   ```python
   from trr_backend.socials.scrapling_transport import (
       apply_decodo_session_affinity,
       assert_no_conflicting_scrapling_proxies,
       build_stealthy_fetcher,
       cookies_to_scrapling,
       safe_cookie_metadata,
       scrapling_runtime_metadata,
   )
   ```

   Avoid direct platform code importing Scrapling fetcher classes unless a
   feature is not yet represented by the shared adapter.

4. Preserve the existing public platform contract.

   Stage names, worker lanes, route payloads, metadata keys, and persistence
   fields should not change during a transport-only migration.

5. Keep metadata secret-safe.

   Store cookie names and counts, never cookie values. Store proxy fingerprints,
   never proxy credentials or full credential-bearing URLs. Store package
   versions under `scrapling_runtime` so Modal/local mismatches are visible.

   For Decodo, default to rotating/no-session usernames. Only add `session`
   and `sessionduration` username suffixes when a platform-owned sticky opt-in
   env var is explicitly enabled or the operator has already provided a
   session-scoped username. Never store the raw username or full proxy URL in
   metadata.

6. Add or update focused tests for the ownership boundary.

   Adapter tests belong near `tests/socials/test_scrapling_transport.py`.
   Platform behavior tests stay with that platform's existing tests.

## Decision Checklist

Move code into `scrapling_transport` only when all answers are yes:

- Can Instagram, TikTok, Threads, or another Scrapling lane reuse it unchanged?
- Does it avoid importing platform packages?
- Does it avoid route, queue, persistence, parser, and business policy choices?
- Does it keep secrets out of metadata and logs?
- Can it be tested without reaching Instagram, TikTok, Threads, Modal, or the DB?

Keep code platform-owned when any answer is yes:

- It names a platform env var such as `SOCIAL_INSTAGRAM_POSTS_PROXY_PROVIDER`.
- It decides whether a platform should opt into sticky Decodo sessions.
- It knows a platform URL, doc id, cursor, shortcode, handle, or request body.
- It decides whether to retry, stop, downgrade, or enqueue another job.
- It writes or reads social tables.
- It emits operator progress fields for a specific surface.
- It contains auth/session policy for one platform.

## Metadata Rules

Allowed shared transport metadata:

- cookie names
- cookie counts
- selected safe proxy fingerprint
- timeout and retry defaults
- transport error class or stable reason code

Forbidden shared transport metadata:

- cookie values
- `sessionid`, `csrftoken`, bearer tokens, or auth headers as values
- proxy usernames or passwords
- full proxy URLs with credentials
- raw response bodies that may contain account or session data
- database URLs

## Anti-Patterns

Do not turn `scrapling_transport` into:

- a platform dispatcher
- an Instagram/TikTok/Threads parser
- a DB persistence layer
- a queue or worker-lane registry
- an operator runbook surface
- a place for one-off env names
- a compatibility wrapper for legacy repository helpers

If a future platform needs a new Scrapling capability, add the smallest shared
builder or redaction helper first, then keep platform decisions in that
platform's package.

## Getty cloud prefetch (Plan 057)

`TRR_GETTY_CLOUD_PREFETCH_ENABLED` defaults to `1` in the app. New Getty jobs use
`POST /api/v1/admin/getty-prefetch` and poll `GET /api/v1/admin/getty-prefetch/{uuid}`.
The API creates `admin_getty_prefetch` operations on the dedicated, one-container `run_getty_prefetch` function in the existing Modal app.
Discovery and full enrichment return separate tokens; the enrichment handoff must use
its returned token. Completed cloud results remain in the operation store. Existing
local tokens remain readable. Cloud failure does not trigger a local or Decodo fallback.

Modal pins `TRR_GETTY_REMOTE_TRANSPORT_MODE=cloud_browser`,
`TRR_GETTY_REMOTE_TRANSPORT_ENABLED=1`, `TRR_GETTY_PROXY_PROVIDER=none`, and
`TRR_DECODO_ENABLED=0`. Browser limits are 8,000 requests and 600 seconds per session.
`TRR_GETTY_BROWSER_SOLVE_CLOUDFLARE=1` enables the qualified built-in handling;
Getty's separate `/bot-wall` stops the job. No paid solver is used.
`TRR_GETTY_BROWSER_COOKIES_FILE` is a private local preparation input, materialized as
`TRR_GETTY_BROWSER_COOKIES_JSON` in the existing cloud social-auth secret. Cloud jobs
read the inline secret, never the Mac file or relay. Packages and Decodo credentials
remain installed. An operator can set the app switch to `0` for the retained local
recovery path; this does not enable Decodo.

Getty checkpoints and terminal writes are fenced by the active operation claim and
lease. Cancellation prevents a completed result; resume reuses completed queries,
per-query provenance, saved details, and a completed grouped-event pair. An interrupted
search page sequence or incomplete grouped-event pair is retried from that phase's
start. Source access is checked by each job; configuration alone is not a parity claim.
No schema migration is required; the new fenced update uses `core.admin_operations`.

Qualification on 2026-11-12 passed four search pages and two detail records in
independent cloud sessions. Deployment v203 is integrated, but full parity is
blocked: the tested 324-result search redirected page6 to page1 after300 assets.
The API reports failed/truncated and invalidates earlier validated progress.
Partial checkpoints preserve diagnostic assets but cannot be consumed as a
completed import. Existing-account sign-in did not establish a session. See
Plan057 for evidence and the remaining complete-retrieval requirement.

November 12 continuation: v205 includes explicit Getty regional bot-wall and
premature-pagination failure handling, and terminal TikTok source-denial/empty-body
classification. These prevent incomplete success; they do not establish source access.
SocialBlade's actual cloud worker now passes with the provider selector explicitly
`none` in both attached secrets. Snapshot readback and all 123 prior chart points
were verified; the chart now contains 306 points. Preserve credentials and the
disabled Decodo guard. A runtime-only secret refresh does not remove stale duplicate
configuration keys from an older social-auth secret. Full secret regeneration
keeps provider settings in runtime configuration. See Plan057 for remaining checks.

### Getty cloud session lifecycle candidate (November 12)

`TRR_GETTY_BROWSER_AUTH_ENABLED=1` opts into authentication before cloud discovery.
It is off pending a verified Getty login; configured credentials alone are not proof.
The worker restores cookies, local storage and IndexedDB from authenticated-encrypted
state in the existing private video bucket under `private-auth/getty/v1/`. Session
storage is not captured by Scrapling. `TRR_GETTY_SESSION_ENCRYPTION_KEY` is a separate
Fernet key in the social-auth secret. Never put this key or plaintext browser state
in operation payloads, source, logs or public media objects.

A PostgreSQL session advisory lock serializes state use across workers. Contention
waits at most 20 seconds and then reports `getty_session_busy`; cancellation and the
overall deadline remain active. State older than seven days requires a new login.
Tampered state fails closed. A failed login never replaces saved state.
Only a visible sign-out control on the expected Getty origin can satisfy the
current login check; its behavior against a successful real login remains unverified.
Returning to sign-in during retrieval reports `getty_session_expired` without
continuing as an anonymous success. The next job validates and renews the session.
The ordinary no-auth cloud path remains unchanged while this candidate is off.
