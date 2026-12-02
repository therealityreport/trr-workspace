# Screen Time Analysis plan

Measure how long each cast member appears. Check the method on a short clip, then prove that one full episode contributes the correct seconds to the staff totals.

**Source review** · 2026-12-02

On April 3, 2026, staff uploaded a 972 MB file and completed an analysis run. The admin page can display show and season totals. Accuracy on a hand-timed sample and a full episode still need a current check.

## First step

**ST02 · Choose a clip and time it by hand.** Choose an approved excerpt with known cast, people together, cuts and at least one hard-to-identify face. An independent reviewer marks who appears and for how long.

## Pilot acceptance

Accept the internal pilot when a reviewer verifies the timings on a whole episode and the show and season each count its approved version once. Hold publication for a bad count, an unresolved correction that changes the result, or a required measurement the tool cannot support.

- Use a short excerpt to test accuracy. Record it as a test asset and keep it out of episode totals. For the publication test, use the full episode, its actual length and its show, season and episode identifiers.
- Measure visible time per person. Two people on screen together can each earn those seconds. Check for repeated detections of the same person, missed faces, unknown identities and cuts between sampled frames.
- Agree on acceptable timing error and identification coverage before looking at the results. Keep the human time log, original output, corrections and approved version together.
- Start with a direct upload and the existing private staff view. A remote link, a public page and a larger season trial are separate choices.

## 1. Pick a clip and agree on accuracy

Choose an approved clip from a known episode. Decide what counts as an appearance and how much timing error is acceptable.

**Suggested lead** · Analysis operator and timing reviewer

- **ST01 · Record what the April test proved** · Recorded

  The maintained route goes from the TRR admin page to the TRR backend. The April test covered a real file upload and a completed backend run.

  - **Evidence** · The April 3 test record identifies the upload and run. The earlier Screenalytics report describes its own version. Neither establishes current timing accuracy.
  - [Phase 5 retained runtime handoff][phase-five] · [April backend-only acceptance receipt][april-uat] · [March Screenalytics acceptance report][donor-receipt] · [Admin screen-time operator workflow][operator]
- **ST02 · Choose a clip and time it by hand** · Ready

  Choose an approved excerpt with known cast, people together, cuts and at least one hard-to-identify face. An independent reviewer marks who appears and for how long.

  - **Check** · Record the source, cast, test environment, app and worker versions, frame sampling interval, allowed timing error and minimum coverage before comparing the machine result.
  - **After** · ST01
  - [TRR deployment target contract][deployment-targets] · [Retained analysis dispatch][analysis-dispatch] · [Retained cast analysis implementation][runtime] · [Operator continuity and live parity handoff][parity-backlog]

**Stage complete when** · The operator and reviewer have the source, the target version, a timed reference and a written pass or hold rule.

## 2. Check the footage and its labels

Upload the sample, verify its owner and duration, and record whether usable subtitles exist.

**Suggested lead** · Media operator

- **ST03 · Upload and identify the test clip** · Waiting

  Choose Extras in the uploader for the stand-alone excerpt. Verify duration, show, season and asset ID, and record the source episode. Reserve the Episode classification for the whole episode in this trial.

  - **Check** · The same file and identifiers survive a reload. A failed or repeated upload leaves no ambiguous asset selected for publication.
  - **After** · ST02
  - [Admin screen-time operator workflow][operator] · [Retained screen-time admin API][admin-api] · [Published versions and season totals][publications]
- **ST04 · Check whether subtitles can be used** · Waiting

  If a subtitle track exists, check its source, language and timestamps against the footage. Record an absent or unusable track.

  - **Check** · The operator knows which track belongs to the asset. Face timing can proceed without subtitles. Hold any measurement that relies on a missing or misaligned track.
  - **After** · ST03
  - [Admin screen-time operator workflow][operator] · [Retained subtitle dispatch][subtitle-dispatch] · [Retained screen-time admin API][admin-api]
- **ST05 · Make remote imports trackable** · Waiting. For a workflow that needs queued imports from remote links.

  The current remote import finishes copying and promoting the video before it returns. Plan 007 calls for a job that can be followed while it runs.

  - **Check** · A remote link returns a job ID promptly. Staff can follow progress, retry a failure and find a single finished asset after reopening the page.
  - **After** · ST02
  - [Plan 007 · Queue remote video import][plan-007] · [Retained screen-time admin API][admin-api] · [Admin screen-time operator workflow][operator]

**Stage complete when** · The right asset can be reopened. Staff know whether subtitle-dependent checks are possible.

## 3. Compare the machine’s timing with a person’s timing

Run one analysis and compare the seconds per person with the hand-timed reference.

**Suggested lead** · Analysis operator and timing reviewer

- **ST06 · Measure the sample on the intended worker** · Waiting

  Check the reference photos and cast coverage. Capture the file, run ID, settings, completed status and original output.

  - **Check** · Staff can reopen the correct result, see unmatched faces, and trace which worker and settings produced it.
  - **After** · ST04
  - [Retained analysis dispatch][analysis-dispatch] · [Retained cast analysis implementation][runtime] · [Admin screen-time operator workflow][operator] · [Deployed screen-time smoke procedure][deployed-smoke]
- **ST07 · Compare seconds person by person** · Waiting

  Compare the output to the hand log at cuts, during shared scenes and when a face is unknown. Check title cards, flashbacks and confessionals against labeled examples when those measures matter.

  - **Check** · Each required measure meets the agreed tolerance or has a documented hold. Empty detector lists mean coverage is unproven. Repeated detections of one person do not inflate that person’s time.
  - **After** · ST06
  - [Retained cast analysis implementation][runtime] · [Review and publication service][review-service] · [Operator continuity and live parity handoff][parity-backlog]
- **ST08 · Recover one interrupted test run** · Waiting

  In the test setting, check a failed or stalled run and its retry. Save both run IDs and the visible statuses.

  - **Check** · Staff can tell which run failed, reopen the retry and keep an earlier approved version traceable. A failed run cannot be published.
  - **After** · ST06
  - [Stale-run recovery drill][stale-drill] · [Retained screen-time admin API][admin-api] · [Retained analysis dispatch][analysis-dispatch]

**Stage complete when** · The reviewer records each difference, missed or unknown faces, and which measurements the sample supports.

## 4. Resolve errors and approve the full episode

Check corrections on the sample, then run and review the complete episode.

**Suggested lead** · Timing reviewer and approving editor

- **ST09 · Check corrections and all-excluded footage** · Waiting

  Compare original and reviewed totals. Test a partially excluded scene, two overlapping exclusions, and a fully excluded scene. An empty reviewed list can fall back to the original totals. Identity corrections require a new run before the numbers change.

  - **Check** · Fully excluded footage produces zero counted time. Any identity correction used for publication is visible in the new run and is reviewed again. Hold the result if raw seconds return or a correction is missing.
  - **After** · ST07
  - [Review and publication service][review-service] · [Examples of reviewed timing calculations][review-checks] · [Retained cast analysis implementation][runtime] · [Retained screen-time admin API][admin-api]
- **ST10 · Run and approve the complete episode** · Waiting

  Select the full, correctly classified episode. Verify its duration, repeat analysis and review, and compare representative intervals against the hand log. Check outstanding identities, exclusions and missing measurements.

  - **Check** · The reviewer signs the successful full-episode run ID, duration, checked intervals and version. A short excerpt or review of an earlier run cannot supply this approval.
  - **After** · ST08, ST09
  - [Retained screen-time admin API][admin-api] · [Admin screen-time operator workflow][operator] · [Review and publication service][review-service] · [Published versions and season totals][publications]

**Stage complete when** · One successful full-episode run meets the quality checks, has no outstanding timing corrections and has explicit reviewer approval.

## 5. Publish to staff and check the totals

Use the staff view to prove exactly which episode version contributes to each total.

**Suggested lead** · Publishing editor and report reviewer

- **ST11 · Publish one approved episode to the staff view** · Waiting

  In the agreed test environment, check that an unapproved run is refused. Publish the approved run, repeat the same action, then publish a different approved run for the same asset.

  - **Check** · Repeating the first publish keeps its version. Publishing the corrected run replaces the current version for that asset and preserves the earlier entry in history.
  - **After** · ST10
  - [Retained screen-time admin API][admin-api] · [Published versions and season totals][publications] · [Admin screen-time operator workflow][operator]
- **ST12 · Count the episode once in the season and show** · Waiting

  Use an isolated test show and season. Record the starting totals and how to restore them. Try a second file labeled as the same episode and a trailer or extra. Current totals can include both episode files because each has its own asset ID.

  - **Check** · Compare each person’s seconds in both totals. Only the accepted episode version counts. Extras and trailers contribute nothing. Restore the test totals and verify them. Hold sign-off if a duplicate still counts or a reset cannot be verified.
  - **After** · ST11
  - [Published versions and season totals][publications] · [Retained screen-time admin API][admin-api] · [Review and publication service][review-service] · [Admin screen-time operator workflow][operator]
- **ST13 · Decide whether anyone beyond staff should see totals** · Waiting

  The admin page already shows show and season totals. Decide whether another audience needs them and which measurements, coverage and withholding rules would apply.

  - **Check** · The product owner records staff-only use or the audience and release rules for an additional view.
  - **After** · ST12
  - [Admin screen-time operator workflow][operator] · [Retained screen-time admin API][admin-api] · [Published versions and season totals][publications]
- **ST14 · Check any additional results page** · Waiting. If an additional audience is approved.

  Compare the chosen view with the staff figures. Check missing, withheld and replaced results and which fields readers can see.

  - **Check** · The totals and version match the approved staff record and only permitted fields are visible.
  - **After** · ST13
  - [Retained screen-time admin API][admin-api] · [Published versions and season totals][publications] · [Admin screen-time operator workflow][operator]
- **ST15 · Try a small set of episodes** · Later

  Use several episodes with different cast overlap and subtitle quality. Continue with uploads and staff totals unless the trial specifically needs another route.

  - **Check** · The set meets the agreed accuracy, review time and cost allowance. Each full episode appears once in the total.
  - **After** · ST12
  - [Published versions and season totals][publications] · [Admin screen-time operator workflow][operator] · [Operator continuity and live parity handoff][parity-backlog]

**Stage complete when** · The approved version contributes once. A replacement changes the totals once, and sample clips, trailers and extras contribute nothing.

## Decisions

- **What timing error can we accept?** The reviewer sets the tolerance, coverage and required measurements before comparing the first clip. Decide before ST06.
- **Which file represents this episode?** Use one complete episode asset. If multiple files represent it, choose the accepted source and check both totals for double counting. Decide before ST11.
- **Who else should see the figures?** Use the existing staff view for the pilot. Agree on any additional audience and the fields it may see before building its page. Decide before ST14.

[phase-five]: https://github.com/therealityreport/trr-backend/blob/main/docs/ai/local-status/cast-screentime-phase5-runtime-retirement.md
[april-uat]: https://github.com/therealityreport/trr-workspace/blob/main/plans/archive/gsd-2026-04/workstreams/milestone/phases/05-runtime-retirement-cutover-cleanup/05-UAT.md
[donor-receipt]: https://github.com/therealityreport/trr-backend/blob/main/docs/cross-collab/TASK12/ACCEPTANCE_REPORT.md
[operator]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/admin/cast-screentime/CastScreentimePageClient.tsx
[admin-api]: https://github.com/therealityreport/trr-backend/blob/main/api/routers/admin_cast_screentime.py
[analysis-dispatch]: https://github.com/therealityreport/trr-backend/blob/main/trr_backend/services/retained_cast_screentime_dispatch.py
[subtitle-dispatch]: https://github.com/therealityreport/trr-backend/blob/main/trr_backend/services/retained_cast_screentime_subtitle_dispatch.py
[runtime]: https://github.com/therealityreport/trr-backend/blob/main/trr_backend/services/retained_cast_screentime_runtime.py
[review-service]: https://github.com/therealityreport/trr-backend/blob/main/trr_backend/services/retained_cast_screentime_review.py
[deployed-smoke]: https://github.com/therealityreport/trr-backend/blob/main/scripts/ops/cast_screentime_deployed_smoke.py
[stale-drill]: https://github.com/therealityreport/trr-backend/blob/main/scripts/ops/cast_screentime_stale_run_drill.py
[deployment-targets]: https://github.com/therealityreport/trr-workspace/blob/main/docs/workspace/deployment-targets.json
[plan-007]: https://github.com/therealityreport/trr-workspace/blob/main/plans/007-async-cast-screentime-video-import.md
[parity-backlog]: https://github.com/therealityreport/trr-app/blob/main/docs/ai/local-status/cast-screentime-phase5-operator-continuity.md
[publications]: https://github.com/therealityreport/trr-backend/blob/main/trr_backend/repositories/cast_screentime.py
[review-checks]: https://github.com/therealityreport/trr-backend/blob/main/tests/services/test_retained_cast_screentime_review.py
