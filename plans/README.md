# TRR plan status

Updated December 4, 2026. Next plan number is **063**.

## Open plans

| # | Plan | Priority | Status | Next action |
| --- | --- | --- | --- | --- |
| 007 | [Queue cast screentime video imports](007-async-cast-screentime-video-import.md) | P2 | Open | Verify that remote imports return promptly and a durable worker completes them. |
| 019 | [Clean up tracked scratch artifacts](019-clean-tracked-root-artifacts.md) | P3 | Open | Check ownership and references, then decide where useful material belongs. |
| 048 | [Instagram Post Details reliability](048-instagram-post-details-reliability.md) | P2 | Partial | Reconcile the remaining work with current source and verify integrated runtime behavior. |
| 056 | [Instagram date-range comment recovery](056-instagram-date-range-recovery.md) | — | Partial | Verify durable changed-source recovery and the six remaining recovery workflows. |
| 057 | [Decodo retirement and live smoke checks](057-runtime-status-and-live-smoke.md) | P1 | Partial | Verify the remaining feature parity while Decodo stays disabled and retained. |

## Unplanned audit findings

15 vetted findings from the December 4 audit await selection: 1 P1 (disk cleanup can remove active local state), 13 P2 and 1 P3. [Ordered list](BACKLOG.md#december-4-audit-findings)

## Drafts

| # | Plan | Status | Next action |
| --- | --- | --- | --- |
| 058 | [Searchable merch inspiration library](058-merch-inspiration-library.md) | Draft | Resolve the Phase 0 decisions before implementation approval. |

## Archived December 4

| # | Plan | Status | Verification and deployment |
| --- | --- | --- | --- |
| 059 | [Protect Fandom directories from incomplete crawls](archive/059-fandom-directory-crawl-coverage.md) | Backend deployed and verified | `ff16bd70` on Modal `main` `v236`. Focused checks, API readiness, and the admin worker probe passed. |
| 060 | [Preserve season analytics on timeout](archive/060-season-social-analytics-timeout.md) | App locally verified | `9306b36f`. Rendered regressions and the named local browser check passed. |
| 061 | [Report an interrupted IMDb gallery](archive/061-imdb-gallery-partial-refresh.md) | Backend deployed and app locally verified | Backend `dfa9e8da` on Modal `main` `v236`. App `dc681445` and `e26f0541` passed both local browser scenarios. |
| 062 | [Show when brand social metrics are unavailable](archive/062-brand-social-metric-availability.md) | App locally verified | `89db2312`. The API, cache, and named local browser checks passed. |

Modal `v235` is the rollback target for the December 4 backend deployment.

[Retained backlog](BACKLOG.md) · [Audit commands and context](recon.md) · [Archive and earlier audit history](archive/README.md)
