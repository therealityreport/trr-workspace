# Instagram ingestion source profiles

## Instagram post engagement

The admin catalog detail returns independent `saved_metrics.reposts` and
`saved_metrics.shares`. They are nullable. Matching entries in
`post_details.metrics` identify the provider, source field, and observation time.
Post Details records native reposts in the private canonical observations.
An omitted field preserves the last observation. An explicit hidden count is
unknown in the admin detail. An observed zero is numeric.

Start with at most ten exact shortcodes. From `TRR-Backend`, preview saved evidence
with `.venv/bin/python -m scripts.socials.instagram.enrich_engagement_counts
--source retained --shortcode SHORTCODE`. For a Meta Business Discovery check,
use `--source meta_business_discovery --handle HANDLE` in place of `--source
retained`. Provide the authorized professional account ID and token through
`TRR_INSTAGRAM_GRAPH_USER_ID` and `TRR_INSTAGRAM_GRAPH_TOKEN`. The check reads up
to two pages. A stored provider export can be previewed with `--input` and the
original timezone-aware `--observed-at`. Use `--apply` on verified results to
save the observations. For Reel Actor exports, first check a Reel whose official
share and repost counts differ. Use `--confirmed-reel-shares` only when the
Actor count matches shares. Retrying the same saved snapshot is idempotent.

Post detail extraction uses exact like and comment counts from the public
`og:description` when the same permalink supplies them and its native detail
payload omits them. TRR retains the HTML provenance on the reported comment
observation. The comments worker uses that observed total when available.
The saved comment and reply counters still come from stored rows.

The durable ingestion worker freezes its source profile in each new run intent.
The profile forms part of the intent hash. Changing process configuration does
not change an existing run or convert its saved cursors to another source family.

## Profile selection

| Source mode | Additional setting | Comment family | New local placement |
| --- | --- | --- | --- |
| `public` | None | `instagram_public_relay` | Supported |
| `authenticated` | `TRR_INSTAGRAM_INGESTION_AUTH_COMMENTS_TRANSPORT=rest`, or unset | `instagram_comments_rest` | Rejected |
| `authenticated` | `TRR_INSTAGRAM_INGESTION_AUTH_COMMENTS_TRANSPORT=www_relay` | `instagram_authenticated_www_relay` | Supported as an explicit operator selection |

`SOCIAL_INSTAGRAM_SCRAPE_MODE` selects the source mode. Public runs use anonymous
source clients and do not obtain a credential snapshot or use an interactive
browser. Authenticated runs use the existing pinned credential mechanism.
Enabling a profile selects code; live source qualification remains a separate
acceptance requirement. Keep session credentials local when local execution is
selected.

Untagged older intents retain their authenticated REST interpretation and their
original serialized payload and hash. The external ingestion API response shape
does not expose the internal source-profile fields.

## Checkpoints and retained evidence

Authenticated Relay has separate initial parent, parent continuation, initial
child, and child continuation operations. Its checkpoint binds the operation,
media identity, provider flags, ordering, page size, and native cursor. The initial
container may have an unknown page size; only the documented transition to its
matching continuation operation is accepted. A checkpoint from another family
is rejected before source access.

The authenticated Relay transport retains a failed request fact for rejected,
malformed, or unsupported streamed query envelopes. These envelopes cannot
advance comment rows, page receipts, or checkpoints, including during offline
replay and interruption recovery.

`public_native_exhaustion` may settle a public count gap only after the required
native lanes are exhausted. The receipt reports the expected count, observed
count, and gap. This settlement does not apply to authenticated retrieval.
Unresolved authenticated gaps or child lanes remain incomplete.

## Request waits

Instagram does not create or enforce local penalty cooldowns after failures or
rejected replies. Old mixed cooldown timestamps and obsolete cooldown environment
settings do not hold a run. Only an actual source `Retry-After` response creates
a timed request hold, stored separately as `server_retry_after_until`. The stored
wait can extend but a later short response cannot shorten it. Explicit checkpoint
and authentication blockers, request spacing, finite attempts, budgets, ownership,
and cancellation checks still apply. A rejected or incomplete page does not prove
source exhaustion or completion.

## Local operation

Create a fresh local run through the production command service with an explicit
supported profile. Use the account policy for a bounded month; the separate
canary policy accepts only its configured calendar-year window. Keep the normal
capacity, request, server Retry-After, ownership, cancellation, and placement checks.

The local worker uses the same durable scheduler and activity implementation.
Modal and local consumers honor the stored execution placement. During a
coordinated maintenance window, stop the owned local worker, verify that its
lease and target owners have drained, and use fenced run control. Preserve the
intent hash and checkpoints when resuming.

The Bravo full-history and `resume_tail` gate remains enforced by
`TRR-Backend/trr_backend/ingestion/validation_gate.py`. Selecting local placement
or a different source profile does not open that gate.

Implementation owners are `domain.py`, `composition.py`, `command_service.py`,
`comments.py`, `authenticated_relay_contract.py`, and
`authenticated_comment_transport.py` under `TRR-Backend/trr_backend/ingestion/`.
