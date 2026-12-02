# TRR Roadmaps

Open [Surveys](https://trr-roadmaps.localhost/guide.html#surveys) or
[Screen Time Analysis](https://trr-roadmaps.localhost/guide.html#screen-time-analysis).
Start **Roadmaps** in Project Manager or Menu Bar. From the workspace root, the
terminal command is `make roadmaps`. The same [guide.html](guide.html) opens
directly from disk and supports both workstreams without a server.

The guide follows the THB-BBL Field Guide's **Do next**, ordered stages,
dependencies, decisions, and done-when checks. Recorded items state their
evidence scope. Planned items show **Waiting** until their dependencies have a
recorded outcome. The sequence is a proposal for the workstreams.

- [surveys.json](surveys.json) owns the survey work records and evidence.
- [screen-time-analysis.json](screen-time-analysis.json) owns the screen-time
  work records and evidence.

After editing the records or layout, run `node tools/trr-roadmaps/build.mjs` from
the workspace root. Run `node tools/trr-roadmaps/build.mjs --check` to verify the
export, source paths, and dependency order. These commands use Node and the
current TRR workspace, including the app and backend checkouts. The roadmap
opens source files from the workspace when opened from disk and links to
the repository when served over HTTPS.
