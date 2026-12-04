# Plan 058: Searchable merch inspiration library with OCR and JEV

## Status, intent, and ownership

- **Status:** DRAFT (revision 5, 2026-11-30). Not approved for implementation. Phase 0 gates are open.
- **Intent:** Catalog graphic design and merch inspiration images in TRR. Tag them, read their printed text, and make them searchable.
- **First deliverable:** a pilot on a local folder that passes the four milestone searches.
- **Checkout:** `/Users/thomashulihan/Development/Projects/TRR`. Keep current branches.
- **Order:** backend first (schema, pipeline, API), then the app gallery.
- **Priority / effort:** priority not set. Effort is L.
- **History:**
  - Revision 1: the user's draft.
  - Revision 2: fixed audit findings F1 to F9 (2026-11-24).
  - Revision 3: added brands, logos, industries, people count, motifs, and the licensing-mark region.
  - Revision 4: one pipeline for a local folder or Cloudflare R2.
  - Revision 5: second audit against the repository and the cited sources. Fixed findings R1 to R14. Removed the Modal requirement from the local pilot.

### Evidence state

Verified on 2026-11-30:

- PaddleOCR 3.x result fields: `rec_texts`, `rec_scores`, `rec_polys`, `rec_boxes`, `dt_polys`, `textline_orientation_angles`. Polygons have four points. `return_word_box` gives word boxes. Source: [PaddleOCR pipeline document](https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/pipeline_usage/OCR.en.md).
- Pinterest API 5.32.0 reads Pins on owned boards and on group boards shared with the account. Scopes: `boards:read`, `pins:read`, and `boards:read_secret`, `pins:read_secret` for secret boards. Source: [Pinterest API specification](https://github.com/pinterest/api-description/blob/main/v5/openapi.yaml).
- Pinterest storage rule: see R1.
- JEV limits and outputs: the [JEV tools reference](/Users/thomashulihan/.codex/plugins/cache/local-plugins/typesafe-ai/2.2.1/skills/jev/references/upstream-tools.md) and the live tool schemas.
- `text_overlay.py` returns only `has_text_overlay` and `confidence`. Its default model is `gemini-2.5-flash` when no environment setting overrides it.
- `core.media_assets` has unique indexes on `sha256` and on `(source, source_url)`.
- `core.shows.id` is a `uuid` primary key. The `admin.brand_*` tables hold networks, streaming services, franchises, and publications. They do not hold consumer brands.
- The backend has trigram search (`pg_trgm` in schema `extensions`) and a private video bucket with timed signed URLs (`OBJECT_STORAGE_VIDEO_BUCKET`).
- The rollout statistics: 18 of 20 gives a 95% lower limit of 68% (two-sided) or 72% (one-sided).

Verified on 2026-11-24 and reused:

- Google limits the Photos Library API to app-created content and points apps to the Picker API: <https://developers.google.com/photos/support/updates>.
- Picker base URLs stay active for 60 minutes and need an OAuth header: <https://developers.google.com/photos/picker/guides/media-items>.
- R2 `object-create` events fire for new and overwritten objects, support prefix filters, and carry `key`, `size`, `eTag`, and `eventTime`: <https://developers.cloudflare.com/r2/buckets/event-notifications/>.

Not verified:

- Pinterest access level (Trial or Standard) and its limits. The page did not load.
- `jev_verify` input size limits. The reference does not list them.
- The color-clustering starting values in T5.
- The access-control convention for a new database schema. Read the current `social` migrations before T2.

## Decisions that need the user's confirmation

| ID | Decision | Proposed default |
|---|---|---|
| A | Where JEV runs in the pilot | An agent session runs JEV. No backend JEV call exists in the pilot. |
| B | Storage and schema | A private bucket and a separate `inspiration` schema. |
| C | Local-folder mode | Tags and text go to the TRR database. Only the image bytes stay on the local disk. |
| D | Pinterest intake (R1) | Do not copy Pin content through the API. Save the wanted images to the local folder and record the Pin URL as the source. |
| E | Vocabulary items from revision 1 (R12) | Restore them. They are marked "restored" in Phase 1. |

Decisions A, B, C, and E block the pilot. Decision D blocks only the Pinterest row in Phase 6.

## Milestone searches

The pilot passes when these searches give correct results on the user's own images.

1. "Film or TV designs that look like band tees, with grainy portraits and two dominant artwork colors."
2. "Food and beverage brand designs with no people and a sticker-style logo."
3. "Designs with three people in a heart frame."
4. An exact printed phrase, found even when the filename and source description omit it. Licensing lines and seller watermarks are excluded.

"Two dominant artwork colors" means an artwork color count of 2 after the T5 merge rules.

## Scope limits

- The scope is cataloging and search inside TRR.
- The pilot does not include automatic intake, a backend JEV call, or a full-library backfill.
- The pipeline does not name a person from a face.
- The source files are read-only. The pipeline does not move, rename, or delete them.

## Image locations: local folder or Cloudflare R2

The pipeline reads images through one storage interface with two backends. All later steps are the same for both.

| | Local folder | Cloudflare R2 |
|---|---|---|
| Input | A named root folder; subfolders included | A private bucket and prefix |
| Image identity | `sha256` of the bytes | `sha256` of the bytes |
| Change detection | File size and modified time, then `sha256` | Key plus `eTag`, then `sha256` |
| Crops and other derived files | A `.inspiration/` subfolder in the root | A `derived/` prefix below the same prefix |
| Where the pipeline runs | The local machine | The local machine in the pilot; Modal later |
| Gallery image display | Only while the local backend runs | Signed URLs, from any deployment |
| New images | Run the command again; it skips known files | Run the command again; events come in Phase 6 |

Rules:

- The same image in a folder and in R2 is one `images` row with two `image_sources` rows.
- A "send to R2" action copies a local image to the private bucket. Then the deployed gallery can show it.
- The database stores a root label and a relative path. It does not store an absolute local path. The local configuration maps each label to a folder.

## Audit findings

### Revision 2 findings (2026-11-24)

| ID | Severity | Finding | Answer |
|---|---|---|---|
| F1 | Blocker | JEV is a local tool for agent sessions. The TRR backend has no call path to it. | Decision A, T7, stop conditions |
| F2 | High | `jev_classify` gives one class per item and reads text only. | T6, T7 |
| F3 | High | "Locate the artwork" had no method and no score. | T3 |
| F4 | High | `core.media_assets` cannot hold many sources per image, and the default bucket is public. | G2, T2 |
| F5 | High | The sample was too small for the rollout rule. | T10, rollout rule. See R2. |
| F6 | Medium | Source intake prerequisites were missing. R2 events have no version field. | Phase 6 |
| F7 | Medium | No OCR runtime was planned. | T4 |
| F8 | Medium | Search and color rules were not defined. | T2, T5, T8 |
| F9 | Medium | No task IDs, gates, or stop conditions. | All phases |

### Revision 5 findings (2026-11-30)

| ID | Severity | Finding | Answer |
|---|---|---|---|
| R1 | High | The [Pinterest Developer Guidelines](https://policy.pinterest.com/en/developer-guidelines) say "you may not store any information accessed through any Pinterest Materials". The plan copied Pin images, ids, boards, and descriptions. | Decision D, G6, Phase 6 |
| R2 | High | The rollout rule could not pass. Ten held-out positives cannot give 18 correct predictions. | T10, rollout rule |
| R3 | High | The schema had no place for colors, crops, run state, tag definitions, design groups, or the sample split. T2a, T5, T8, and T10 need them. | T2 |
| R4 | High | Phrase search on one row per line misses a phrase that the design prints on two lines. | T2, T8 |
| R5 | Medium | `make schema-docs-check` documents only the `core` schema. It cannot prove an `inspiration` migration. | T2 |
| R6 | Medium | `object_storage.py` configures one main bucket with a public base URL. A private prefix in that bucket is not private. | G2, T2a |
| R7 | Medium | T4 required a Modal test, but the pilot can run fully on the local machine. | T4, Phase 6 |
| R8 | Medium | The 2,000-character limit is the `jev_classify` item limit only. An observation that does not mention a tag gives a false "absent". `jev_verify` gives three results and was not considered. | T6, T7 |
| R9 | Medium | Printed text and source descriptions are untrusted text. They enter an agent session in T7. | T7 |
| R10 | Medium | The local display path had no safety rule. Absolute local paths would go into the shared database. | T2, T2a |
| R11 | Medium | The repository is public. Example crops of third-party artwork must not go into it. | T1 |
| R12 | Low | Revision 1 items were dropped with no record: Riso-look, punk flyer, arched headline, documented ink count, the RISOTTO anchors, and tour-year matching. | Decision E, Phase 1 |
| R13 | Low | Stale records: the index named revision 3, PaddleOCR was listed as not verified, and the "open option" had no answer. | Evidence state, T2, index |
| R14 | Low | `sha256` finds identical bytes only. A re-encoded copy of one design is a different image. | T2 (`design_group`) |

## Phase 0. Gates before code

| ID | Gate | Done when |
|---|---|---|
| G1 | Decisions | The user confirms A, B, C, and E. |
| G2 | Storage | The pilot location is named: a local root folder, or a private R2 bucket and prefix. For R2: a separate private bucket, new settings recorded in `docs/workspace/env-contract.md`, and signed URLs only. |
| G3 | Vision model | The resolved model name and prompt version are recorded. Default: the route in `text_overlay.py`. If private photos are in scope, the data-use terms of the Gemini key are confirmed. |
| G4 | Pilot folder | A folder of at least 150 images exists. |
| G5 | Cost limit | A spend limit is set for Gemini and JEV calls. Estimate for 250 images: about 750 Gemini calls and 30 to 250 JEV calls, by method (T7). |
| G6 | Pinterest | Decision D is made. This gate blocks only the Pinterest row in Phase 6. |

## Phase 1. Vocabulary and reference cards

A design can have more than one value in each field.

| Field | Values |
|---|---|
| Object and placement | T-shirt, sweatshirt, poster; front chest, full front, full back. `unknown` is a normal result for tight crops. |
| Property type | Music artist or band, film, TV show, brand or company, sports, event or venue, game, original design |
| Industry (brands and companies) | Food and beverage, restaurant, automotive, tobacco and alcohol, fashion, technology, media, retail, other. The list is open. |
| Named entities | The specific property, brand, or company, each with a role |
| People | Count of people shown (0, 1, 2, 3, 4, 5 or more); depiction (photo, illustration, silhouette) |
| Style and layout | Band-tee-inspired, tour-date back, bootleg portrait collage, photo panel, sticker-style logo, punk flyer (restored), arched headline (restored) |
| Motifs and frames | Heart frame, star, animal print, flames, lightning, other free-text motifs |
| Image treatment | Halftone dots, grain, distress, duotone-look, offset color layers, airbrush glow, Riso-look (restored) |
| Color | Artwork swatches and count; garment or paper color stored separately; documented ink count when a source gives it (restored) |
| Print process | Recorded only when a production source confirms it, for example Risograph |
| Lettering and text | Exact OCR lines, region, lettering style |

"Riso-look" and "duotone-look" describe appearance. They do not claim a print process.

### Entity roles

One image can name several entities. The role prevents search errors.

| Role | Meaning | Example: a Cheetah Girls shirt |
|---|---|---|
| `subject` | What the design is about | The Cheetah Girls (film, and also music artist) |
| `licensor` | Owner named in a licensing line | Disney |
| `seller` | Shop named in a watermark | None |
| `garment maker` | Brand on the neck label | None |

### T1. Reference cards

- Write one card per scored visual tag: definition, example crops, close lookalikes, and an "unknown" rule.
- Write these first: grain versus fabric weave, duotone portrait versus two flat colors, real band merch versus a film or TV shirt with tour styling.
- Anchors:
  - [RISOTTO print examples](https://risottostudio.com/pages/printing-faq) for Riso-look, duotone-look, and offset color layers (restored).
  - [Grateful Dead Archive tour shirts](https://www.gdao.org/solr-search?limit%5Bitem_type%5D%5B0%5D=T-Shirt) for band merch.
  - The user's collection.
- Model for the vocabulary: [Letterform Archive field-based cataloging](https://letterformarchive.org/news/the-online-archive-describing-design/).
- Storage: card text goes in the `tags` table (T2). Example crops go in the pilot storage location. Do not commit crops to the repository.
- Each change to a card increases the vocabulary version.
- Done when: each scored tag has a card with at least three positive crops and two lookalike crops.

## Phase 2. Catalog and storage (backend first)

### T2. `inspiration` schema migration

Tables:

- `images`: one row per unique `sha256`; size; `people_count`; `people_depiction`; `artwork_color_count`; `garment_color`; `design_group`; `sample_split` (`development`, `held_out`, or empty).
- `image_sources`: many rows per image. Source type (`local`, `r2`, `google_photos`, `pinterest_link`), source id (root label plus relative path, R2 key plus `eTag`, Picker item id, or Pin URL), source description. Each row records where the bytes can be read now.
- `crops`: image, kind (`artwork` or `garment`), side (`front` or `back`), box, derived-file location, review status.
- `image_colors`: image, rank, CIELAB value, hex value, area share.
- `ocr_lines`: text, normalized text, four-point polygon, score, region, engine (`paddleocr` or `vision`). Region values: `artwork`, `licensing mark`, `watermark`, `interface`.
- `image_text`: one row per image and region. It holds the lines joined in reading order, and a normalized copy. Add a trigram index; `20260323175500_add_social_post_search_indexes.sql` is the pattern.
- `tags`: field, name, definition, "unknown" rule, vocabulary version, scored or not.
- `entities`: name, type, industry, other spellings, optional `show_id` that refers to `core.shows(id)`. There is no link to the `admin.brand_*` tables.
- `image_entities`: image, entity, role, evidence source (`ocr`, `logo`, `source description`, `human`).
- `tag_suggestions`: tag, probability, method, reason, crop reference, vocabulary version, prompt version, status.
- `tag_decisions`: human accept, remove, or correct. These rows always win on reruns. They are also the reference labels for T11.
- `stage_results`: image, stage, input hash, model and prompt version, status, time. A stage runs again only when its input hash or version changes.

Rules:

- Text normalization: Unicode NFKC, lower case, punctuation removed, spaces collapsed.
- `design_group` joins alternate photos and re-encoded copies of one design. A person sets it in the pilot.
- Do not add `inspiration` to the PostgREST `schemas` list in `supabase/config.toml`. The backend reads it through `trr_backend/db/pg.py`.
- Use a timestamp migration name, as current migrations do.

Done when:

- The migration replays on a disposable database. Use the flow in the `TRR-Backend/Makefile` comments.
- `inspiration` is added to `_SCHEMAS` in `scripts/supabase/generate_schema_docs.py`, and then `make schema-docs-check` passes.
- A duplicate upload from a second source adds one `image_sources` row and no `images` row.

### T2a. Storage interface and run command

- One interface with four operations: list images, read bytes, write a derived file, and give a display location.
- Two backends: a local root folder, and a private R2 bucket.
  - The R2 backend uses its own bucket setting and a signed-URL lifetime setting. The video bucket settings in `object_storage.py` are the pattern.
  - The main bucket with `OBJECT_STORAGE_PUBLIC_BASE_URL` is not permitted for this library.
- One command starts a run on a root label or on a bucket and prefix. A second run skips each stage that has a current `stage_results` row.
- Local display: the backend serves a file by image id only. It resolves the path below a configured root and refuses any path outside it. This endpoint is available only in local development.

Done when:

- On an empty database, a run on ten images completes all stages from a local folder. The same test passes from R2.
- A second run on the same location makes no new model calls.
- The same ten images run from the other location add ten `image_sources` rows, no `images` rows, and no model calls.
- A request for a path outside the root is refused. A test proves it.

## Phase 3. Image-to-tag pipeline

### T3. Locate the artwork

- The vision model returns boxes for the graphic and the garment, front and back separately.
- Store the full photo and each crop. Texture and palette analysis use the artwork crop.
- Done when: a reviewer accepts at least 90% of held-out crops.

### T4. Read the lettering

- Runtime: a separate Python environment for PaddleOCR. Do not add it to the vision requirements; that set pins `numpy==1.26.4` with PyTorch, TensorFlow, and ONNX.
- Run OCR on the full image and on enlarged artwork crops. Store each line's `rec_texts` value, `rec_polys` polygon, `rec_scores` value, and region.
- Region rule: small lines with ©, ®, ™, or a year go to `licensing mark`.
- Build the `image_text` rows from the lines in reading order: top to bottom, then left to right.
- Also ask the vision model for a transcription. Store it with engine `vision`. The pilot compares both on ornate lettering.
- Done when: a local test on ten images stores lines with all four values, each line has a region label, and a phrase printed on two lines is found by phrase search.

### T5. Measure color

- Cluster artwork-crop pixels in CIELAB. Remove the garment color.
- Merge clusters within a ΔE of 12 and drop clusters under 5% of the area. These are starting values to tune on the development set.
- Store the swatches in `image_colors` and the count in `images.artwork_color_count`.
- Keep uncertainty for gradients, lighting, and overlapping inks: store a count range when the count is not stable.
- Done when: the color-count score in T11 is reported on the development set.

### T6. Describe visual cues

- The vision model compares crops with the reference cards and writes one observation per image.
- The observation has one statement for each scored tag: seen, not seen, or cannot tell, with the visible cue. This prevents a false "absent" from a missing statement.
- Keep each observation below 2,000 characters. Then all three JEV methods in T7 can read it.
- **T6a. Identify entities.** Use evidence in this order:
  1. OCR text that matches a known name or another spelling of it. Also match tour years (restored).
  2. A logo that the vision model recognizes, with the crop saved as evidence.
  3. The source description or filename, marked as a weaker source.
  - A logo match with no text support stays a suggestion for review.
  - A new name creates a proposed entity. A person confirms its type and industry one time.
- **T6b. Count people.** The vision model returns the count and the depiction type.
  - A person's name comes only from printed text or the source description.

### T7. Assign labels with JEV

- Use one independent question per tag, so a design can get both `grain` and `halftone dots`.
- Compare three methods on the development set, then use one:

| Method | Question form | Calls for 250 images and 8 tags | Result |
|---|---|---|---|
| `jev_verify` | One claim per tag; the observation and artwork text are the evidence | About 250 | `verified`, `contradicted`, or `unsupported`. These map to present, absent, and unknown. |
| `jev_noul` | One proposition per tag; the observation is the context | About 250 | A probability per tag |
| `jev_classify` | One call per tag with classes `present`, `absent`, `manual_review` | About 32 (64 images per call) | A class and a review flag |

- Before any text enters the agent session, run `jev_screen` on the OCR text and the source descriptions. Hold `block` and `review` results for a person.
- All results are suggestions in the pilot. `review`, `unknown`, and `invalid_response` are never accepted labels.
- Save the method, supporting crop, reason, and vocabulary version with each suggestion.
- Comparison: also record labels taken directly from the vision model. JEV reads only the text that the vision model wrote, so it cannot correct a visual error. JEV stays only if it improves precision on the held-out set.
- Motifs are open free-text suggestions. They are searchable but are not scored in the pilot.
- Done when: the method is selected from development-set results, and each scored tag has suggestions for all pilot images.

## Phase 4. Search and admin gallery

- **T8. Backend API.** A new admin router with filters for property type, industry, entity and role, people count, tags, motifs, color count, and palette.
  - Phrase search reads `image_text` where region is `artwork` only. It matches the normalized phrase.
  - A "licensed by" filter reads the `licensing mark` region.
  - Palette search matches a swatch within a ΔE limit.
- **T9. Admin gallery** in TRR-APP at `https://admin.trr.localhost`. A result shows the original image, the artwork crop, OCR boxes, and controls to accept, remove, or correct a tag or entity.
- Contract records: add the new route to `docs/workspace/web-app-route-feature-inventory.md` and the new settings to `docs/workspace/env-contract.md`.
- Done when: all four milestone searches return correct results in the browser, and a phrase present only in a seller watermark returns nothing.

## Phase 5. Pilot check

### T10. Labeled sample

- Score at most eight visual tags. Select them when the sample is built, by the number of examples available.
- Add images until each scored tag has at least 20 development positives and 10 held-out positives. Expect 150 to 250 images.
- Include at least 15 brand or company designs across at least 3 industries, and at least 10 designs where one property has two types.
- Include ornate lettering, dark garments, noisy screenshots, real band shirts, and film or TV parody tees.
- Keep all images of one `design_group` in the same split.
- Two people label the held-out set, or one person labels it two times a week apart. Report agreement.
- Do not use held-out images to write cards or prompts.

### T11. Scores, reported separately

- Crop acceptance.
- Exact transcription of readable phrases, for `paddleocr` and for `vision`.
- Region labels: no licensing line or watermark counted as artwork text.
- Entity match: correct name and correct role, reported separately for `ocr` and `logo` evidence.
- People count: exact agreement.
- Color count: exact agreement, and agreement within one.
- Per tag: precision and missed positives, for the JEV method and for direct vision labels.

Inspect each error against the saved crops, so a bad crop, an OCR mistake, or a weak definition is fixed at its source.

### Rollout by tag

- The pilot gives a report. It does not turn on automatic acceptance. Ten held-out positives are too few for the rule below.
- Qualification uses reviewed images that were not used for development: the held-out set, and then the review queue of later images.
- A tag can change to automatic acceptance when both conditions are true:
  - At least 20 positive predictions are reviewed and at least 18 are correct.
  - At least 20 known positives are reviewed and the tag found at least 14 of them.
- 18 of 20 has a 95% lower limit near 70%. Thus an automatic tag keeps a spot check of one label in ten.
- If the reviewed precision of an automatic tag falls below 90%, the tag returns to review.
- Tags with too few examples stay in review.

## Phase 6. More sources and automatic intake (after the pilot passes)

| Source | Intake | Prerequisite |
|---|---|---|
| Local folder | Available from the pilot (T2a). Optional later step: watch the folder for new files. | None |
| Cloudflare R2 | Prefix runs are available from the pilot (T2a). Later: `object-create` events with a prefix filter. Use key plus `eTag` to stop duplicates. | For events: a Cloudflare Queue and a consumer. TRR has neither today. |
| R2 runs on Modal | A separate Modal image for PaddleOCR in app `trr-backend-jobs`. | A smoke test in the resolved Modal environment. The root `AGENTS.md` deployment rule applies. |
| Google Photos | Photos Picker sessions. Copy bytes immediately; the base URL expires in 60 minutes. | An OAuth client with scope `photospicker.mediaitems.readonly` and an admin UI flow. |
| Pinterest | Default (decision D): the user saves wanted images to the local folder. The catalog records the Pin URL as a `pinterest_link` source. No API copy of images, ids, boards, or descriptions. | G6. An API-based intake needs written permission from Pinterest, or a design that stores nothing and calls the API for each view. |

## Stop conditions

- Stop if crop acceptance is below 90% after two prompt revisions. All later steps depend on the crop.
- Stop before any backend JEV integration. That step needs a credential and a cost approval.
- Stop if pilot spend reaches the G5 limit.
- Stop before any Pinterest API intake while G6 is open.

## Risks

- One vision model writes the observation and JEV reads only that text. A shared visual error can pass. The direct-vision comparison in T7 measures this.
- Color count is sensitive to lighting and garment removal. The T5 values are not tuned.
- The gallery shows local-folder images only on the local machine until "send to R2" is used.
- This plan is in a public repository. Do not add example images, private folder names, or account details to it.

## Completion report

Report backend and API status, app build status, changed SQL, and Modal deployment identity with the smoke result when a Modal change is included.

## Recommended handoff

- Phases 1 to 3 are coupled through the schema and the crop. Run them in sequence with one owner for the migration.
- T9 can start in parallel after the T8 response shapes are fixed.
- T1 card writing needs the user's judgment on tag definitions.

## Ready for execution

No. G1, G2, G4, and G5 are open. After the user confirms decisions A, B, C, and E, names the pilot folder, and sets a cost limit, Phases 1 to 5 are ready.
