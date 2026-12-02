# TRR Roadmaps

Open [Surveys](https://trr-roadmaps.localhost/guide.html#surveys) or
[Screen Time Analysis](https://trr-roadmaps.localhost/guide.html#screen-time-analysis).
Start **Roadmaps** in Project Manager or Menu Bar. From the workspace root, the
terminal command is `make roadmaps`. The same [guide.html](guide.html) opens
directly from disk and supports both workstreams without a server.

Read the [Surveys plan](surveys.md) or the [Screen Time Analysis plan](screen-time-analysis.md)
for a printable copy of the steps, suggested leads, acceptance checks and sources.
The guide offers the same files as downloads.

The guide follows the THB-BBL Field Guide's **Do next**, ordered stages,
dependencies, decisions, and completion checks. **Recorded** identifies an
existing source or dated result. **Do next** selects the first required action
or decision whose earlier steps are recorded. Conditional steps name when
they apply. **Later** identifies work proposed for a separate trial.

- [surveys.json](surveys.json) owns the survey work records and evidence.
- [screen-time-analysis.json](screen-time-analysis.json) owns the screen-time
  work records and evidence.

Edit the JSON records and update that workstream’s source review date when
its evidence is checked. Run `node tools/trr-roadmaps/build.mjs` from the
workspace root to generate both Markdown plans and the HTML guide. Run
`node tools/trr-roadmaps/build.mjs --check` to verify all three files, source
paths and dependency order. These commands use Node and the
current TRR workspace, including the app and backend checkouts. The roadmap
opens source files from the workspace when opened from disk and links to
the repository when served over HTTPS.
