# Surveys plan

Open one episode-rating survey, let two test viewers answer it, and check the saved answers against the private staff report.

**Source review** · 2026-12-02

On November 13, 2026, test viewers saved two responses and returned to the survey hub. The current player holds unfinished answers on the page. It has no public results page.

## First step

**S03 · Choose the episode, test accounts and expected answers.** Choose a known season and episode in an isolated test setting. Write down the manual time window and two sets of made-up answers, including one skipped optional question.

## Pilot acceptance

Accept the two-viewer test when each viewer can submit only as many times as allowed, every intended response appears once, and staff can match each answer to the run the viewer opened. Hold release if an answer is lost, counted twice, saved to the wrong run, or shown to the wrong person.

- Use an isolated test setting with one manually timed episode-rating survey, two test accounts and made-up answers. A run is the period when people can answer. A play link checks sign-in and the account limit. It does not restrict access to invited people.
- Use the direct play link for the test. The survey hub has a fixed list of cards. Check any promised discovery link separately.
- An episode rating has one required overall score, an optional drama score and an optional comment. Add cast, matrix or weekly checks only when those features are in scope.
- Keep the staff download private. Older show-specific results and the separate backend survey system have their own answers and counting rules.

## 1. Choose one episode and two test viewers

Agree on the episode, the test window and the answers staff expect to see.

**Suggested lead** · Survey lead

- **S01 · Identify where answers are kept** · Recorded

  Sign-in identifies the viewer. The normalized player keeps unfinished answers on the page and saves submitted responses in PostgreSQL. A separate episode workflow uses Firestore for drafts.

  - **Evidence** · The player, storage rules and survey contract identify which workflow owns each record.
  - [Survey answer screen][player-state] · [Firestore profile and draft rules][firestore-rules] · [Survey and profile contract][profile-contract] · [TRR domain and storage ownership][domain-routing]
- **S02 · Record what the November release proved** · Recorded

  The November 13 production check covered two test submissions in the browser, repeat limits, staff access and a private export.

  - **Evidence** · The dated record identifies the tested release, the unavailable-results message and the return to the survey hub.
  - **After** · S01
  - [Survey and profile contract][profile-contract] · [Normalized survey play route][normalized-player]
- **S03 · Choose the episode, test accounts and expected answers** · Ready

  Choose a known season and episode in an isolated test setting. Write down the manual time window and two sets of made-up answers, including one skipped optional question.

  - **Check** · The survey lead has an expected answer sheet, the intended per-account limit and a place to record the survey and run IDs after setup.
  - **After** · S01, S02
  - [Create a survey from a show][show-template] · [Active window and saved answers][run-store]

**Stage complete when** · The survey lead names the show, season, episode, participants and expected counts before setup.

## 2. Create one survey and open a test window

Use the episode-rating template and a manually set opening and closing time.

**Suggested lead** · Survey administrator

- **S04 · Create the survey and its first run** · Waiting

  The template links a survey to a season. Put the episode name or number in the survey title that viewers see. Record the episode against the run ID and set explicit start and end times. Check an existing season survey before creating another.

  - **Check** · The preview names the right episode and the saved season and run match the plan. A repeat attempt leaves one survey. A missing season can pass creation, so stop and check the season and any partial records before retrying.
  - **After** · S03
  - [Create a survey from a show][show-template] · [Normalized survey repository][normalized-admin] · [Active window and saved answers][run-store] · [Normalized survey play route][normalized-player] · [Survey answer screen][player-state]
- **S05 · Check the cast shown in choices** · Waiting. For a survey with cast questions.

  Check selected season roles and the fallback based on episode appearances. Review empty and unexpected choices with the survey lead.

  - **Check** · The saved choices match the intended lineup, and every inclusion or omission can be explained.
  - **After** · S04
  - [Create a survey from a show][show-template] · [Season cast roles release packet][role-rollout]
- **S06 · Check which week opens automatically** · Waiting. For an automatically repeating survey.

  The weekly poll template creates questions. Weekly scheduling separately requires an active survey with automatic runs enabled. The configured Sunday job selects the Monday–Sunday week already in progress.

  - **Check** · Agree which week should open. Check the actual job schedule, the Sunday/Monday and year boundaries, repeat and simultaneous calls, and the job’s per-survey errors. One correct window opens.
  - **After** · S03
  - [Checked-in survey cron][cron] · [Weekly job report][cron-handler] · [Survey run scheduler][scheduler] · [Create a survey from a show][show-template]

**Stage complete when** · Staff can preview the right questions, open the direct play link and identify exactly one intended active run.

## 3. Test what viewers and staff can see

Follow each response from the answer screen to the private staff report.

**Suggested lead** · Two test viewers and a staff reviewer

- **S07 · Check who can answer and when** · Waiting

  Use two separate sessions. Check signed-out, closed, open and limit-reached states. Reload unfinished answers and check for carryover when accounts switch. On a shared release intended for invitees only, test that an uninvited third account is denied.

  - **Check** · Each test viewer sees the correct limit. Staff can explain what a reload clears. Hold an invite-only release until the audience restriction is enforced.
  - **After** · S04
  - [Active run and eligibility API][active-run] · [Survey answer screen][player-state] · [Active window and saved answers][run-store]
- **S08 · Send the answers and check repeat attempts** · Waiting

  Submit the answer sheet. Try a repeat click and a failed status refresh after a successful save. Then open one test run, start a second window and submit from the old page. The current service selects the active run at submission time.

  - **Check** · Saved rows match the intended account and the run the viewer opened. A changed window prompts a fresh start or a clear choice before any answer enters the next run. A refresh failure preserves the saved confirmation. Check an explicit repeat if the limit allows two.
  - **After** · S07
  - [Normalized response API][submit-route] · [Active window and saved answers][run-store] · [Survey answer screen][player-state] · [Survey and profile contract][profile-contract]
- **S09 · Compare the private download with the answer sheet** · Waiting

  Compare staff export rows, respondent counts, individual answers and blanks for this run. Check text that needs spreadsheet escaping. Include matrix answers only for a survey using them.

  - **Check** · The right staff account can export this run. Other accounts and a mismatched survey/run cannot. Stored text stays intact even when the spreadsheet adds quoting or a protective prefix.
  - **After** · S08
  - [Private staff download][run-export] · [Survey and profile contract][profile-contract]

**Stage complete when** · Both accounts see the right submission limit. Staff can match the expected ratings and comments to the saved answers.

## 4. Decide whether to release the pilot

Rehearse the full route and record the release or hold decision.

**Suggested lead** · Survey lead

- **S13 · Rehearse the two-viewer pilot from start to finish** · Waiting

  Use the intended invitation link and follow setup, play, confirmation, hub return and staff export. Include cast or weekly checks if those features will ship.

  - **Check** · The dated record names the tested version, survey, run, expected and actual counts, reviewer and how to close the run or withhold results.
  - **After** · S09
  - [Survey hub][survey-hub] · [Normalized survey play route][normalized-player] · [Active run and eligibility API][active-run] · [Private staff download][run-export] · [Survey and profile contract][profile-contract]
- **S14 · Verify an approved release with one survey** · Waiting. When a release is authorized.

  After release approval, repeat the small test on the intended version. Use only the approved test accounts and include changed access rules in the check.

  - **Check** · The lead records the version, audience controls where needed, release or hold decision, and what happened to the test accounts and answers.
  - **After** · S13
  - [Survey and profile contract][profile-contract] · [Firestore profile and draft rules][firestore-rules]

**Stage complete when** · The lead signs the dated test record or lists the failed check and the person responsible for a retest.

## 5. Decide whether to share results

Keep results private by default. Define and test a public summary if the product owner chooses one.

**Suggested lead** · Product owner and report reviewer

- **S10 · Choose who may see results** · Waiting

  Record whether results stay with staff or a public summary is wanted. Decide when results can open, who counts, the smallest group to show, and how to handle comments and repeat submissions.

  - **Check** · The product owner records the audience, counting and privacy rules, and what viewers see while results are withheld.
  - **After** · S03
  - [Survey and profile contract][profile-contract] · [Private staff download][run-export] · [Normalized survey play route][normalized-player]
- **S11 · Calculate the approved public counts** · Waiting. If a public summary is approved.

  Use the same saved run and answer definitions as the player. For each question, state what the percentage is based on and how skips, repeats and empty answers count.

  - **Check** · Counts match the staff check for known answers, an empty run and a small group. Any matrix question also matches its known cells.
  - **After** · S09, S10
  - [Private staff download][run-export] · [Active window and saved answers][run-store] · [Survey and profile contract][profile-contract]
- **S12 · Open results only when they can be shared** · Waiting. If a public summary is approved.

  Check the results link, the page and the data it sends. Preserve the hub route while results are withheld.

  - **Check** · Released totals match the approved counts. Withheld totals, account identifiers, private comments and drafts stay private.
  - **After** · S11
  - [Normalized survey play route][normalized-player] · [Survey answer screen][player-state] · [Survey and profile contract][profile-contract]
- **S15 · Review older survey results separately** · Later

  Inventory older links, owners and saved answers before proposing a move.

  - **Check** · The owners agree how each existing link and its historical answers would be preserved.
  - [TRR domain and storage ownership][domain-routing] · [Backend legacy submission routes][legacy-submissions] · [Backend survey result aggregates][backend-aggregates]

**Stage complete when** · The audience decision is recorded. Any approved public page passes its privacy and counting checks before it opens.

## Decisions

- **Which episode and test window?** Use an episode-rating survey with a manual opening and closing time for the first pilot. Decide before S04.
- **Which week should a recurring survey cover?** Choose the intended opening day and time zone before enabling weekly runs. Decide before S06.
- **May viewers see a results summary?** Keep the staff report private. Record the audience and minimum group size before publishing counts. Decide before S11.

[profile-contract]: https://github.com/therealityreport/trr-workspace/blob/main/docs/workspace/survey-profile-contract.md
[domain-routing]: https://github.com/therealityreport/trr-workspace/blob/main/docs/workspace/domain-routing.md
[show-template]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/lib/server/surveys/create-survey-from-show.ts
[normalized-admin]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/lib/server/surveys/normalized-survey-admin-repository.ts
[role-rollout]: https://github.com/therealityreport/trr-workspace/blob/main/docs/workspace/release-packets/local-season-survey-roles.json
[scheduler]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/lib/server/surveys/survey-run-scheduler.ts#L46
[cron]: https://github.com/therealityreport/trr-app/blob/main/apps/web/vercel.json#L10
[active-run]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/api/surveys/%5BsurveySlug%5D/active-run/route.ts
[submit-route]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/api/surveys/%5BsurveySlug%5D/submit/route.ts
[normalized-player]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/surveys/n/%5BsurveySlug%5D/play/page.tsx
[firestore-rules]: https://github.com/therealityreport/trr-app/blob/main/firestore.rules
[legacy-submissions]: https://github.com/therealityreport/trr-backend/blob/main/api/routers/v2/survey_submissions.py
[backend-aggregates]: https://github.com/therealityreport/trr-backend/blob/main/api/routers/surveys.py#L270
[player-state]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/components/survey/NormalizedSurveyPlay.tsx
[survey-hub]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/hub/surveys/page.tsx
[run-store]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/lib/server/surveys/survey-run-repository.ts
[run-export]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/api/admin/normalized-surveys/%5BsurveySlug%5D/runs/%5BrunId%5D/export/route.ts
[cron-handler]: https://github.com/therealityreport/trr-app/blob/main/apps/web/src/app/api/cron/create-survey-runs/route.ts
