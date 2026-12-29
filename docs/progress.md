# Development progress

## IMDb shortlist expansion and release preparation

Resolved 501 further imported rows against the complete local TMDB v1121 source
using unique normalized title/original-title and exact release year. Added 454
movies with normal source IDs, language, runtime, images and source rating fields;
47 resolved rows already existed by ID. The catalog now contains 20,454 movies
and 5,000 series. IMDb snapshot values remain attributed supplemental metadata;
runtime ranking consumes the verified TMDB records through its existing loader.
143 imported rows remain unresolved, including ambiguous names and invalid years.

Generated heuristic features and rebuilt semantic artifacts: 454 encoded, 25,000
reused. Catalog validation and SQLite integrity checks passed; 17 preparation and
catalog tests passed; Ruff passed for both new scripts. A real English science
fiction request ran in semantic mode and returned eight results. This verifies
execution, not a measured relevance improvement.

Prepared .cache/cinemood-imdb-expanded.zip (outside Git). SHA256:
8f563759efb7155ce25c5f335fc15df512ec9d9a5b679226a9b3a965e8ef821d
Production data upload and Render checksum update remain blocked on authenticated
deployment access. No live deployment is claimed.

## IMDb supplemental metadata import

Added scripts/merge_imdb_metadata.py and executed it against the local catalog
in CineMood/backend/data. Imported 1,000 attributed rows: 356 matched, 642
unmatched, one ambiguous, one invalid year. Created a database backup and passed
SQLite integrity_check. This adds a supplemental table, not new recommendable
titles. Identity/language resolution, ranking integration, reuse-term validation,
and production artifact publication remain pending. No deployment performed.

## 2026-12-14 — Stitch frontend

Implemented the responsive homepage, results and native details dialog. The
homepage uses the supplied mood SVGs, a new film-frame logo and favicon, local
Manrope and Inter fonts, multiline input, eight mood toggles, expandable
preferences and Surprise me. Changing mood retains form values during navigation.

Run `npm run dev` in frontend and choose Find my picks. Show different picks
switches between two sets of eight samples. The dev-only import lives in
`src/preview/fixtures.ts`. Mood changes the heading and chips reflect preferences.
The situation and filters stay in memory. No ranking, inference or delay runs.
Production shows an availability message until the recommendation API exists.

The Stitch image links returned Google login HTML. Public JustWatch poster and
backdrop URLs replace those links. Decorative edge art also loads remotely on
the homepage. Confirm artwork permissions and hosting before release. Ratings
are from the supplied mockup where present. Missing values show “No rating”.

Captured and reviewed browser screenshots. Tested the homepage, expanded
preferences, results and modal at 360, 390, 768, 1024 and 1440 CSS pixels.
No horizontal overflow detected. Darkened the featured image behind copy,
reduced mobile artwork opacity and verified Escape restores trigger focus.
ESLint, Prettier, six Vitest tests, TypeScript and Vite build passed. Checked
dist for sample text, fixture links and chunks. No preview data module shipped.

Next, connect a real API and replace static sample explanations with evaluated
matches. The earlier Windows ML runtime limitation remains open.

## 2026-12-14 — Foundation milestone

### Completed implementation

- Inspected workspace and runtime availability before changes. The supplied
  workspace directory was absent; created it, then the requested `CineMood/` root.
  No existing source or repository was overwritten.
- Created all requested frontend, backend, data, scripts, tests, and docs modules.
- Added a responsive React/TypeScript mood-selection preview with Tailwind,
  Motion, Lucide, React Router, keyboard controls, and reduced-motion support.
- Added the real `GET /api/v1/health` API, Pydantic response contract, validated
  backend settings, exact development CORS origins, and API factory.
- Added frontend public API configuration, timeout/cancellation, response
  validation, and honest connection status/retry UI.
- Added safe environment examples, ignored local environment files, and ignore
  rules for secrets, datasets, models, SQLite files, and generated artifacts.
- Installed Python dependencies in an isolated virtual environment. Dependency
  lockfiles support repeatable installs. SQLite uses Python's standard library.
- Added pytest, Ruff, Vitest, Testing Library, ESLint, Prettier, TypeScript checks,
  and a live HTTP health smoke script.
- Documented Windows PowerShell setup, module boundaries, project conventions,
  commands, and the planned recommendation evaluation approach.

### Validation

Verified on Windows with Node 24.15.0, npm 11.12.1, and Python 3.12.10:

| Check | Result |
| --- | --- |
| Frontend `npm run build` | Passed; TypeScript and Vite production bundle |
| Frontend `npm run lint` | Passed; ESLint with zero warnings |
| Frontend `npm run format:check` | Passed after formatting |
| Frontend `npm test` | 7 tests passed across 2 files |
| Backend `python -m pytest` | 11 tests passed |
| Backend `python -m ruff check .` | Passed |
| Backend `python -m ruff format --check .` | Passed; 16 Python files |
| Live Uvicorn health smoke check | Passed over HTTP on an isolated server at port 8001 |
| Browser check | Live API connected; mood/feeling selections work; no console errors |
| Dependency install | npm and uv completed; both lockfiles generated |
| Python lock/dependency check | `uv lock --check --offline` and `uv pip check` passed; 64 installed packages compatible |
| npm installation audit | Reported zero known vulnerabilities at install time |

The health script was run with `--base-url http://127.0.0.1:8001` against a
temporary Uvicorn server outside the tool sandbox, then that server was stopped.
Earlier localhost attempts inside the sandbox timed out. Browser verification
used a temporary API at port 8002; the committed/default API configuration remains
port 8000. A narrow-screen check identified decorative orbit overflow, fixed by
clipping the illustration container. Rechecked at 390px and 320px widths with no
horizontal document overflow. Temporary preview servers were stopped after checks.

### Known environment limitation

All requested ML packages installed successfully, but an explicit scientific-stack
import smoke check could not finish: Windows Smart App Control blocked
`sklearn/utils/_isfinite.cp312-win_amd64.pyd`. Windows Code Integrity events 3077
and 3033 confirmed the signing-policy failure, including outside the tool sandbox.
This is not an API failure: the scaffold does not import ML packages on startup.
ML runtime readiness is **not verified**. Resolve this through an approved Python
runtime/environment or administrator-reviewed package approval before the ML
milestone. No system security policy was disabled or altered.

The application foundation is complete; production deployment, full accessibility
auditing, and ML runtime verification are not claimed.

### Remaining work

1. Select a licensed metadata source and document source/attribution requirements.
2. Add ingestion, deduplication, SQLite schema/repositories, and data validation.
3. Define emotional intent representation and an evaluation scenario set.
4. Implement a genuine baseline and semantic recommendation engine; measure
   relevance, diversity, coverage, and latency before choosing ranking weights.
5. Add recommendation contracts and real-life situation/preferences inputs,
   then connect evaluated results, explanations, loading, and empty/error states.
6. Validate deployment configuration, accessibility, security, performance, and
   production operational behavior when those features exist.

No recommendation engine, dataset download, provider credential, authentication,
admin dashboard, fake rating, or production recommendation was added.

## 2026-12-14 — Kaggle acquisition and profiling

The offline commands in backend/scripts acquire each requested KaggleHub source,
validate complete CSV rows, and switch current.json after validation. Acquired
movie version 1121 on December 14 UTC under the Kaggle-listed ODC Attribution
License. Verified reuse by SHA-256. The 684,998,108-byte CSV contains 1,557,505
rows and 24 columns. The chunked analysis found 385 repeated row fingerprints
and 1,408 repeated IDs. Overviews occur on 1,188,405 records, while keywords
occur on 374,146. The chart and JSON row count passed readback checks.

KaggleHub and Kaggle metadata access both returned HTTP 403 for
asaniczka/tmdb-tv-shows-dataset. Its version, license, schema and measurements
remain unknown. With access to that listing, run the download and analysis CLIs
again. The movie snapshot is reused. Authentication commands are in the README.

The [analysis](dataset-analysis.md) includes field coverage, distributions and
source links. The notebook in backend/notebooks uses the same chunked analyzer.
Backend pytest passed 18 tests, frontend Vitest passed 6, and Ruff lint and
format checks passed. Verified ignore patterns with git check-ignore against
the project rules in a temporary repository.

## 2026-12-15 — Data preparation and catalog build

Ran the full setup on movie snapshot 1121 with seed 42 and prior strength 25.
Of 1,557,505 input rows, 780,521 distinct IDs passed eligibility. Selected and
validated 20,000 movies spanning 15 release decades and all nine requested
languages plus other international languages. Gujarati contributed 235 titles.
5,649 selections had fewer than ten known votes or an unknown vote count.
The series download returned HTTP 403. The series target of 5,000 remains unmet.

The [quality report](data-quality.md) records cleaning outcomes, language counts,
metadata coverage and heuristic evidence counts. The [preparation guide](data-pipeline.md)
documents the deterministic selection, taxonomy and situation rules, CLI flags,
database schema and limitations. Family suitability stays unknown throughout.

Executed setup_data.py, rebuilt from the prepared artifact with build_database.py
and reran validate_catalog.py on the published database. Confirmed the movie CSV
checksum still matches its acquisition manifest. Backend pytest passed 28 tests,
frontend Vitest passed 6 tests and backend Ruff lint and formatting passed.
Series fixtures exercised episode runtime handling and overlapping movie/series
IDs. Live series verification awaits access to the requested Kaggle dataset.

## 2026-12-16 — Local natural language understanding

Added POST /api/v1/intent, a typed viewing-intent schema, configurable Hinglish mappings,
explicit requirement parsing, and emotional prototype matching. The model setup script
installed the pinned official all-MiniLM-L6-v2 ONNX graph and verified 384-dimensional
CPU embeddings. A second setup run reused the local model. The ONNX path works on
this Windows host where the earlier scikit-learn import was blocked.

Verified all ten supplied prompts, conflicting UI preferences, exclusions, fallback
and real semantic paraphrases. Backend pytest passed 84 tests, including 56 new
intent cases. Frontend Vitest passed 6 tests. Ruff lint and formatting passed.
See [NLP engine](nlp-engine.md) for the API, precedence and coverage limits.
Connecting the structured intent to catalog ranking and the frontend remains future work.

## 2026-12-17 — Hybrid recommendation engine

Implemented constraint-first SQLite retrieval, local MiniLM similarity, reference
title vectors, configurable hybrid scoring, MMR diversification, deterministic
discovery, grounded explanations and an explicitly reported sparse TF-IDF fallback.
POST /api/v1/recommendations returns real metadata and debug score components.
The frontend design and its separate development preview are unchanged.

Added offline embedding generation with pinned model/schema provenance, full
catalog fingerprints, per-text incremental reuse, atomic snapshot publication,
integrity checks and resumable batch checkpoints. Added interactive inspection
and CPU benchmark scripts. The [engine guide](recommendation-engine.md) documents
math, constraints, API usage, recovery behavior and limitations.

Validation: 105 backend tests passed; backend Ruff lint/format and frontend
lint/format checks passed. Six frontend tests and the production build passed.
Real TF-IDF retrieval respected Hindi/comedy/runtime constraints,
returning seven eligible titles under 100 minutes rather than relaxing filters.
Generated and verified a normalized float32 matrix of shape (20,000, 384),
using the pinned MiniLM revision. The second build encoded zero titles and
reused all 20,000. Catalog fingerprint:
`fa5e9b6d25b424533921330f2b2486096619bb06cb570455024afd86ef0ae25c`.
Completed batch checkpoints now survive interrupted builds; publication remains
atomic. The six-thread offline build followed a local two/six-thread batch
timing comparison; request inference retains its two-thread default.

A live Uvicorn health check and semantic recommendation requests passed. The
Hindi comedy/runtime request returned seven results, and excluding those IDs
returned none. A known-reference Lightyear CLI request returned eight titles,
excluded Lightyear, and reported semantic mode without warnings. Interstellar
is absent from this selected catalog: its request reports that limitation and
uses query text rather than pretending to have its content vector.

The [CPU benchmark](recommendation-benchmark.json) measured six requests per
mode on Windows/Python 3.12.10 with 10 physical CPU cores. Semantic request wall
times were 0.140–0.659 seconds (mean 0.414); TF-IDF was 0.099–0.922 seconds
(mean 0.481). All twelve requests returned eight results. Observed process RSS
was 375.2 MiB after semantic requests and 536.2 MiB after TF-IDF requests; the
latter includes the shared model cache. Initialization was measured with Python
allocation tracing, while request timing was untraced. These observations do
not establish production throughput or recommendation accuracy.

Remaining product work: connect the frontend to this API, obtain the unavailable
series dataset, and evaluate/tune relevance with human judgments. Emotional and
family suitability estimates must not be treated as verified certifications.

## 2026-12-17 — Full-stack frontend and ML backend integration

Connected the CineMood React + TypeScript frontend to the local FastAPI + SQLite +
MiniLM/TF-IDF recommendation backend and removed the separate preview fixtures module.
Documented the complete HTTP contract in [API contract](api-contract.md).

### Backend implementation

- Added `GET /api/v1/ready` (`app/api/ready.py`, `app/services/readiness.py`) to
  inspect SQLite catalog availability, MiniLM ONNX model files, and compatible
  embedding snapshots without triggering request-time model downloads or inference.
  Returns `200` (`ready` or `degraded` TF-IDF fallback) when the catalog is usable
  and `503` (`unavailable`) when the catalog is missing or empty.
- Added `GET /api/v1/content/{media_type}/{source_id}` (`app/api/content.py`) and
  `GET /api/v1/preferences/options` (`app/api/preferences.py`) backed by read-only
  parameterized SQLite queries (`app/database/catalog_repo.py`).
- Updated `POST /api/v1/recommendations` (`app/api/recommendations.py`,
  `app/models/recommendations.py`, `app/recommender/engine.py`) to support the
  flat request schema (`query`, `mood`, `watching_with`, `media_type`, `language`,
  `max_runtime`, `excluded_genres`, `exclude_ids`, `limit`, `surprise`) alongside
  compatibility fields, enforce unambiguous `^(movie|series):[1-9][0-9]*$`
  compound IDs, validate inputs safely (`422` for invalid values or empty signal),
  and return `parsed_preferences`, personalized `heading`, `mode`, `id`, `vote_count`,
  `release_year`, `poster` / `backdrop` image sets, grounded `reason`, and readable
  `warnings`.
- Inspected the SQLite catalog image fields: all 19,955 non-null posters and 19,647
  non-null backdrops store relative TMDB image paths (`^/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$`),
  with 45 null posters and 353 null backdrops. `app/services/images.py` builds
  responsive static CDN URL sets (`w185`, `w342`, `w500`, `w780` for posters;
  `w300`, `w780`, `w1280` for backdrops) without any TMDB API dependency, returning
  `null` when missing.
- Offloaded SQLite and CPU inference work from the FastAPI asyncio event loop via
  `run_in_threadpool` across `/ready`, `/preferences/options`, `/content`, `/intent`,
  and `/recommendations`.
- Added `CINEMOOD_LOG_MOOD_QUERIES` (`false` by default) so personal mood
  descriptions are omitted from server logs unless explicitly enabled in local
  development.

### Frontend implementation

- Removed `src/preview/fixtures.ts` and connected `App.tsx`, `HomePage.tsx`,
  `Results.tsx`, `ApiStatus.tsx`, and `lib/api.ts` to the live `/api/v1` endpoints.
- Preserved prompt, mood, and preference controls across navigation and `"Change mood"`,
  accumulated compound `exclude_ids` across `"Show different picks"` and session
  `"Surprise me"` requests to avoid repeated titles, and prevented duplicate
  submissions and stale response overwrites with `AbortController` + request
  sequence checks.
- Increased recommendation request timeout to 30 seconds after live browser testing
  observed a 15-second cold-start timeout during initial 20,000-row CPU catalog and
  ONNX warm-up.
- Implemented all UI states: initial, loading skeleton, successful results (featured
  card + grid + native `<dialog>` enriched via `/content/{media_type}/{source_id}`),
  empty results (with reset seen picks option), API unavailable, model unavailable
  (both header/banner TF-IDF fallback indication and 503 retryable error), invalid
  input (client and 422), missing/broken image fallbacks, timeout, and retry.
  Removed unsupported `Over 2 hours` filter option and verified no trailer buttons
  or streaming provider claims exist.

### Validation

- Backend: `pytest` (127 passed across `tests/test_api_integration.py`,
  `test_catalog.py`, `test_config.py`, `test_health.py`, `test_intent.py`,
  `test_preparation.py`, `test_recommender.py`), `ruff check .`, and
  `ruff format --check .` passed. Verified non-blocking event-loop behavior and
  privacy-safe logging.
- Frontend: `npm test` (12 tests across `src/lib/api.test.ts` and `src/App.test.tsx`),
  `npm run lint` (0 warnings), `npm run format:check`, and `npm run build` passed.
- Live E2E API verification: Tested `scripts/check_health.py`, `/ready`,
  `/preferences/options`, `/recommendations`, non-repeating `exclude_ids`,
  `/content/movie/{source_id}`, empty series filter, and `422` validation against
  live Uvicorn servers in both semantic mode (`http://127.0.0.1:8000`) and isolated
  TF-IDF fallback mode (`CINEMOOD_EMBEDDINGS_PATH=data/nonexistent_embeddings_dir`
  on port 8002).
- Live Browser E2E verification (Chromium against `http://127.0.0.1:5173` + cold
  `http://127.0.0.1:8000`): Verified initial API readiness, empty input validation,
  cold-start semantic recommendations, detail modal loading and close, non-repeating
  `"Show different picks"`, `"Change mood"` preference preservation, non-repeating
  `"Surprise me"`, zero console errors, zero HTTP >= 400 errors, and zero
  horizontal overflow at desktop (`1280x800`) and mobile (`375x812`).

### Remaining limitations

- The Kaggle TV series dataset remains unavailable (`HTTP 403` during earlier
  acquisition), so `titles` holds 20,000 movies and 0 series; selecting Series
  honestly returns empty results with a catalog notice.
- Cold-start initialization on the first semantic request takes ~8–15 seconds on
  CPU while loading and fingerprinting the 20,000-row SQLite catalog and ONNX
  model; subsequent requests complete in under a second.
- Human relevance evaluation and weight tuning remain separate work.

## 2026-12-17 — Licensed TV series catalog and live recommendations

Replaced the inaccessible Kaggle TV listing with the public
[TVMaze show index](https://www.tvmaze.com/api), licensed
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The source permits
reuse with attribution and ShareAlike. The adapter stores an ignored, checksummed
local CSV snapshot and manifest, validates rows before switching the active pointer,
and backs off on transient HTTP errors. Series records use TVMaze IDs under
`series:<id>`; movie records retain their TMDB IDs under `movie:<id>`. The two
source groups remain independently attributable. The frontend links series
results to TVMaze and its license, and the API returns a show `source_url`.

Ran `scripts/acquire_tvmaze.py`, `scripts/preprocess_dataset.py --as-of 2026-12-17`,
`scripts/build_database.py`, `scripts/validate_catalog.py`, and
`scripts/build_embeddings.py --batch-size 32 --threads 6`. TVMaze supplied 6,932
candidate rows over 33 show-index pages; 6,645 passed eligibility, and the
deterministic selection retained 5,000. The SQLite catalog validates at **20,000
movies + 5,000 series = 25,000 titles**. The movie portion of the processed
artifact kept its previous SHA-256
`144308ad6b7d750eb7cde1745a263f970e0c0dee455c6b9755e44d006daeb67d`.
There are 754 overlapping numeric IDs across the two media types, with no key
collision. The embedding build reused 20,000 movie vectors, encoded 5,000 series,
and published 25,000 normalized 384-dimensional vectors with catalog fingerprint
`c8fa478b30d2d8c8202eb14af13e74056975abd39552a1b3f67667516d0d302e`.

Live `/ready` returned `200`, `ready`, semantic mode, and both actual catalog
counts. `/preferences/options` returned Series with count 5,000 and one normalized
Science fiction option. A semantic Series request returned eight real TVMaze shows
from 457 eligible titles; `exclude_ids` returned eight different shows with no
overlap. `/content/series/1` returned the matching compound ID, episode runtime,
normalized genres and TVMaze source URL. During the offline embedding build, the
same Series request also returned eight results in the explicitly reported TF-IDF
fallback mode. Browser checks confirmed Series selection, result cards, episode
runtime, local semantic mode, details, poster rendering and license attribution;
there were no browser console errors. Backend pytest passed **129 tests**, Ruff
lint/format passed; frontend **12 tests**, ESLint, Prettier and production build
passed. `git check-ignore` confirmed the raw snapshot, SQLite database and
embedding pointer remain untracked. No downloaded data or credentials were added.

TVMaze's index provides no vote counts or adult/age certification. Series ratings
and Bayesian quality components are therefore null, and family suitability is
unknown. The selected series are language-skewed (4,006 English, 400 Japanese,
149 Korean, 9 Hindi and 436 undetermined); 4,987 have poster URLs, 4,999 have
episode runtimes and none have backdrops. Human relevance evaluation and broader
regional-language coverage remain open.

## 2026-12-17 — Homepage search button

Added a gradient, glow, hover and press feedback, and a 4.5-second light sweep
to Find my picks. The charcoal label has at least 7:1 contrast across the
gradient. Reduced motion keeps the brightness and glow feedback without movement.

Frontend `npm run lint`, `npm run format:check`, `npm test` (12 tests) and
`npm run build` passed. Headless Chrome checks covered six widths from 320 to
1440 px, keyboard focus, hover, press and reduced motion. Physical touchscreen
behavior remains unverified.

## 2026-12-17 — Recommendation evaluation

Added 92 authored scenarios across 23 categories, split into 69 development and
23 holdout queries. Compared vote-count popularity, genre, TF-IDF, sentence
embeddings and hybrid ranking on the same 25,000-title catalog. Saved individual
rankings, metrics, configuration trials, Matplotlib/Seaborn charts and a blank,
shuffled human relevance CSV. Added the evaluation notebook and report.

Development tuning retained the original weights. The final holdout hybrid
satisfied all tested metadata constraints, filled all eight slots, had zero
normalized-title duplicates and averaged 1.307 seconds per request. These are
automated observations, not human accuracy. The final experiment lives in
backend/evaluation/final; the earlier run is preserved in evaluation/results.

Fixed invalid-duration handling, breakup/exam situation variants and reference
title boundaries before regional-language qualifiers. Baseline comparisons skip
MMR pairwise computation when diversity weight is zero. No UI features changed.

Ran scripts/evaluate_model.py, scripts/summarize_evaluation.py, pytest
(143 passed), Ruff lint and formatting checks. Notebook code cells were also
validated against the saved final measurements. Human scoring remains pending;
Precision@8, pooled Recall@8 and pooled NDCG@8 are not reported. Tone safety,
true franchise membership and relevance gains require independent judgments.
Single-pass latency and shared-process RSS are limited performance observations.

## 2026-12-17 — Design, accessibility and CPU performance audit

The Stitch layout, original mood illustrations, fonts and dark palette remain.
The audit found undersized controls, a poster label mismatch, motion on hover
with reduced motion enabled, and repeated work across 25,000 catalog entries.
The results page now prioritizes the requested viewing tone, trims the featured
synopsis with full text in Details, and keeps long titles inside the grid.
The form and modal have stronger focus cues. The panel becomes inert when
collapsed. CSS handles 150–240 ms feedback without the recurring button shimmer.
The app skips decorative poster downloads on phones, preloads the two Latin
font files and uses readiness without an additional liveness request.

| Local measurement | Before | After |
| --- | ---: | ---: |
| First semantic POST after process start | 6.299 s | 3.641 s |
| Warm POST median, 15 requests | 612 ms | 237 ms |
| Warm POST range | 106–733 ms | 63–399 ms |
| Production entry JS, uncompressed | 389.95 kB | 295.61 kB |

Measured sequential HTTP requests through JSON parsing on the local CPU, after
readiness, using Uvicorn and the 20,000 movie / 5,000 series snapshot. The cold
query asked for comfort after a long day. The warm loop repeated that query,
sadness and laughter, an Interstellar reference, Hindi comedy under 100 minutes,
and inspiration three times with seed 42. All 16 responses matched exactly
after removing the heading, including scores and order. The model, parser,
weights, filters and artifact validation remain unchanged. The engine now hashes
the catalog in chunks, normalizes titles once, caches up to 64 query embeddings
per engine and batches diversity calculations. SQLite preference counts are
grouped and cached by file version. Cold times are single observations and
warm requests include repeated queries. No production traffic or peak RSS
measurement was used.

### Verification

- Frontend `npm test` passed 12 tests. `npm run lint`, `npm run format:check`
  and `npm run build` passed. The final JS entry is 93.50 kB gzip.
- Backend virtual environment `python -m pytest -q` passed 150 tests.
  `python -m ruff check .` and `python -m ruff format --check .` passed.
  Live health and readiness reported OK and semantic mode.
- Playwright 1.66.0 in headless Edge tested 360, 390, 430, 768, 1024, 1440
  and 1920 CSS pixels. All seven grid posters loaded at each width. No
  horizontal page overflow or clipped primary controls was observed. Phones
  used two columns, 768 used three and larger tested screens used four.
  Home layout shift stayed below 0.001. Checks included touch emulation,
  long unbroken titles, missing art and metadata, modal Tab wrapping, Escape,
  focus restoration and reduced motion at 430. Edge cases used intercepted
  responses only in the browser test.
- axe-core 4.14.1 found no automated A/AA violations across home, preferences,
  loading, results, dialog, empty and error states at 390 and 1440. Placeholder
  contrast against the composer measured 8.33:1 and primary button text 7.48:1.
  Physical devices, other engines and spoken screen reader output remain
  unverified. The Impeccable launcher could not initialize its cache, so
  verification used Playwright, axe and manual screenshot inspection.

[Desktop home](audit/1440-home.jpg) · [Desktop results](audit/1440-results.jpg) ·
[Mobile home](audit/390-home.jpg) · [Mobile results](audit/390-results.jpg) ·
[Mobile details](audit/390-modal.jpg) · [All captures](audit/)

## 2026-12-17 — Final production-readiness audit

Completed a repository-wide architecture, data, ML, API, frontend, deployment and documentation audit. The prepared catalog contains 20,000 movies and 5,000 TVMaze series with 25,000 compatible normalized 384-dimensional embedding vectors. Existing artifacts were reused during verification.

Added `setup.ps1`, a staged Windows setup coordinator that runs locked dependency installation, catalog preparation, pinned model setup and embedding generation only when required. Added the backend Dockerfile and dockerignore with an unprivileged runtime user, healthcheck and persistent `/app/data` strategy. Added Vercel configuration and a production environment example.

Added the final API smoke runner. It passed 16 production-path journeys covering mood, natural language, Hindi family comedy, runtime, series, exclusions, different picks, references, surprise, movie and series details, empty handling, missing-image contracts and conflicting preferences. Missing-model fallback and backend-unavailable behavior remain additionally covered by integration and frontend tests.

Replaced the stale root README and architecture document with production and academic documentation. Added the project report, abstract, deployment guide, viva questions, five-minute demo script, presentation outline and final audit status. Literature references link to verifiable content-based recommendation, Sentence-BERT, Bayesian ranking, FastAPI and TVMaze sources.

Final verification: backend pytest 150 passed, frontend Vitest 12 passed, Ruff lint and format passed, ESLint passed, Prettier passed and the Vite production build passed. The unused frontend Motion dependency was removed. No external deployment was performed. Human relevance labels, host load testing, monitoring, backups and TLS remain deployment-stage work.

## 2026-12-17 — Recommendation-engine quality audit

Audited the full request-to-ranking path, SQLite catalog, feature generation,
embedding manifest and live semantic outputs for all eight UI moods across movie,
series and both-media requests. Added `backend/scripts/audit_recommendations.py`
for repeatable measurements and documented the findings in
`docs/recommendation-audit.md`.

The principal confirmed limitation is the TVMaze series source: all 5,000
series lack keywords and source ratings, and series emotional evidence is much
sparser than movie evidence. The engine correctly uses composite IDs, validates
the 25,000-row 384-dimensional normalized artifact, enforces filters before
ranking and uses semantic mode. No stale artifact, media-ID collision or
filtering defect was found. No unverified ranking-weight change was applied.

The suspected emotion character-iteration bug was tested and disproven because
the active taxonomy stores term lists. Regression tests remain required after
any future catalog or ranking change.
# 2026-12-17 — Emotional intent expansion

Added configurable experience prototypes, expanded mood queries, positive text
preservation and contextual descriptions. Ranking now blends semantic prototype
similarity with existing multi-label catalog evidence. Existing catalog vectors
remain compatible because title text is unchanged. Added mood expansion and
current-versus-desired regression tests. Human relevance evaluation remains open.
# 2026-12-17 — Two-stage recommendation retrieval

Implemented bounded retrieval, relevance gating and optional CPU cross-encoding.
Final backend regression suite passed 168 tests, Ruff passed, and 16 API smoke
journeys passed.
Benchmarked 23 authored scenarios per configuration. The semantic hybrid had
the highest emotion proxy at 0.371 with 0.483 s mean latency. Cross-encoder
variants took 1.433–2.883 s and scored 0.313–0.317 on the same proxy.
Kept cross-encoding disabled by default. See
[v2 documentation](recommendation-engine-v2.md) for measurements and limitations.
# 2026-12-17 — TV series audit

Preserved TVMaze ratings with unknown vote counts, expanded language mapping,
added series premise and episode duration to semantic text, and introduced
series-specific scoring and duration explanations. Rebuilt the catalog and
embedding snapshot. The series-weight benchmark scored 0.3786 on the emotion
proxy versus 0.3740 with shared weights across 13 requests. All 169 backend
tests passed. Regional coverage and independent relevance review remain open.
See [series audit](series-recommendation-audit.md).

# 2026-12-18 — Engine V2 final evaluation

Created 140 authored queries (116 development, 24 newly frozen holdout) and
compared seven methods with the same catalog and hard filters. The comparison
produced 7,373 blank human judgment rows. On 24 holdout queries, improved hybrid
had 1.000 measured hard-constraint satisfaction, zero duplicate titles and
0.641 second mean engine latency; Cross-Encoder averaged 2.493 seconds.
Precision@5, Precision@8 and NDCG@8 remain unmeasured pending independent
judgments. Improved hybrid remains the provisional local default.

Added a configurable soft distressing-theme penalty after development review
found a poor happy-mood result. Generated 16 movie/series mood review lists,
112 ungraded manual rows and 11 development sensitivity trials. All 176 backend
tests, Ruff checks and 16 API smoke journeys passed. Notebook code cells ran
against the saved summary. Frontend lint, format check, 12 tests, type checking
and production build passed. See [final evaluation](final-evaluation-report.md).

# 2026-12-18 — Homepage popcorn sticker

Removed the background from the supplied popcorn illustration and added it as
a transparent 14.8 kB WebP beside the homepage search box. The decoration
loads from 900px up and sits outside the search controls. Playwright checked
seven widths from 360px to 1920px for overflow, image loading, and access to
the search and preference controls. Frontend lint, formatting, all 12 tests,
and the production build passed.

Follow-up: increased the desktop sticker to 54–72px and used a 24px version
in the search icon slot below 900px. Playwright verified the sticker and
controls at seven widths from 360px to 1920px. Formatting and build passed.

Added the transparent 3D glasses sticker opposite the popcorn at widths of
900px and above. Below that breakpoint only the popcorn loads. Playwright
verified image requests, control access, and no horizontal overflow at seven
widths. The production build passed.

Increased visibility of the desktop glasses with slightly brighter lenses and
a soft edge shadow. Playwright confirmed the glasses still load only from
900px up, with no horizontal overflow across all seven checked widths.

Widened the desktop glasses by about 13–15% to balance the popcorn. Playwright
rechecked all seven widths, including the 899px and 900px breakpoint edges.
Moved the desktop glasses 4–6px closer to the search box and rechecked the
spacing and mobile sticker behavior at the same seven widths.
Hooked the glasses over the lower-left corner of the desktop search box.
Playwright checked the placement and controls across the seven widths.
Hung the desktop popcorn from the lower-right corner to pair with the glasses.
Verified both stickers across the seven widths, with the small popcorn still
inside the search box on mobile.

## Homepage interaction refinements

Added five rotating examples, mood selection checkmarks and tints, shorter
connection labels and a single gentle swing for desktop stickers. Rotation
pauses during input and in hidden tabs. Reduced motion disables rotation and
the swing. Playwright checked rotation, typing, keyboard selection and layout
at five widths from 360px to 1440px. Frontend formatting, lint, all 12 tests
and the production build passed.

Reduced the desktop popcorn to 48–63px and lifted it 5px for more space
above the mood cards. Playwright verified seven widths from 360px to 1920px,
including the 24px popcorn inside the mobile search box.

Added a transparent clapperboard above the empty results heading. Checked
the 360px and 1440px layouts with a simulated empty response in Playwright,
verified navigation back to search, and passed the frontend production build.

Centered the empty results card at up to 640px, trimmed 16px from the mobile
textarea, and added a count to Preferences when filters are active. Playwright
verified filter changes and reset, the mobile button height, and both empty
card widths. All 12 frontend tests and the production build passed.

Updated the results page with a portrait poster for the featured pick and
shorter labels beneath grid posters. Ratings and full synopses are available
in the details dialog. Playwright verified movie and series results, the
two-column mobile grid, missing artwork, long titles, and keyboard focus
restoration. Lint, all 12 frontend tests, and the production build passed.

Simplified View details with a portrait poster, a separate rating and runtime
row, and a full-width synopsis on mobile. Moved secondary metadata into
Catalog details and kept series attribution visible. Playwright checked movie
and series layouts, long titles, missing posters, and keyboard focus.

Hidden the duplicate bottom Close button on mobile, retaining the pinned close
icon and desktop button. Focus trapping now skips hidden controls. Verified
with node .cache/cinemood-audit/results-polish.cjs at 360px, 390px and 1440px,
including scrolling, keyboard focus and closing. npm run build passed.

## 2026-12-18 — Preference and deployment follow-up

Limited the preference language menu to English and Hindi while retaining the full
read-only catalog and natural-language query parsing. Runtime choices now say
"Up to 45 min" and "Up to 90 min", consistent with the backend's inclusive
maximum-runtime filter. Replaced the Vercel SPA rewrite with the documented
catch-all pattern. Vercel must build from `frontend/` so it reads
`frontend/vercel.json`; a production redeploy and direct `/results` refresh are
still required to verify the hosted fix.

Reviewed the saved happy-series output in
`backend/evaluation/final-v2/manual_labels.csv`: *The Confession* (#6) concerns
a hit man and good versus evil; *EastEnders* (#7) describes hard-hitting issues
and tragedies. Both merit low-confidence human review for a joyful request.
Existing heuristic mood scores and the soft distressing-theme penalty did not
prevent these appearances in the recorded list. No ranking weights or title
exclusions were changed without comparative relevance labels. The saved
`human_labels.csv` still has blank ratings, so no accuracy improvement is
claimed. Next: grade a fresh, blind Hindi/English movie-and-series query pool,
then compare Precision@8 and NDCG@8 before tuning happy-mode ranking.

Checks: frontend lint, 12 tests and production build passed; backend API
integration tests passed (21 passed, 1 skipped because the release catalog and
embeddings are absent in this checkout). The frontend formatting check reports
three pre-existing files (`Results.tsx`, `config.ts`, `vite.config.ts`). Hosted
rewrite and real-catalog ranking were not verified in this checkout.

## 2026-12-18 — Quality-aware Surprise selection

Protected the featured Surprise result from random exploration and selected it
from nearby relevant candidates with credible rating evidence when possible.
Reduced random exploration for the other results from 15% to 5%. Movies use
weighted rating and known vote count; series use source rating because their
vote counts are absent. All hard filters and the existing mood/semantic scoring
still run before this selection. Added tests for weak movie rating evidence,
series without vote counts, reproducibility and Hindi language constraints.
Full backend suite: 176 passed, 3 skipped (release data/model unavailable in
this checkout). Ruff check and formatting passed for changed Python files.

The local release catalog and embeddings are absent from this Git checkout, so
real-catalog before/after accuracy and the photographed title's vote count were
not measured. These thresholds need blind human relevance evaluation before any
accuracy claim. No curated data or generated artifacts changed.

## 2026-12-18 — Metadata and intent follow-up

Added a read-only SQLite metadata audit (`python -m scripts.audit_metadata`)
and tested it with a temporary catalog. Ran it on the local ignored 25,000-title
release catalog. Movies: 894 missing/short overviews, 231 missing genres,
3,133 missing keywords, 3,153 missing ratings, 146 missing runtimes, and 14,938
with fewer than 100 votes or no vote count. Series: 244 missing/short overviews,
438 missing genres, all 5,000 missing keywords, 2,341 missing ratings, four
missing episode runtimes, and all 5,000 missing vote counts. "Short" means
fewer than 20 words; these counts identify review targets, not verified errors.

The intent parser now treats an explicit request for happy or cheerful content
as a feel-good target. Added regression cases for happy, sad-to-uplifting,
serious emotional, and family-movie requests. Family remains a genre preference;
age suitability is not certified.
Backend verification: 181 passed, 3 skipped (release assets are absent from this
checkout); Ruff lint and format checks passed for changed Python files.

The existing 140-query evaluation and 7,373 blank human-rating rows remain
available. No human grades were invented. The previous cross-encoder trial on a
30-title shortlist measured 2.493 seconds mean latency versus 0.641 seconds
for the improved hybrid on 24 holdout queries, with fewer returned titles;
independent relevance scores are still absent. Ranking weights and deployment
settings remain unchanged. Durable feedback storage requires an external store
because Render Free has no persistent local disk.

## 2026-12-19 — Sad mood seeks emotional stories

Changed the bare Sad preset from comforting/feel-good to emotional. Explicit
requests to feel uplifted or to laugh still take precedence. The results heading
now reflects the emotional request. For an emotional-only request without an
explicit genre, v2 applies soft penalties to non-drama titles and movies with
weak rating or vote evidence; user-selected genres and hard filters remain
unchanged. This is a ranking experiment, not a verified emotional-content label.

In the local 25,000-title release catalog with semantic artifacts, Sad + Hindi
returned eight titles. Before the ranking adjustment the selection included
*Housefull* and *Unpaused*. Afterward it returned *Lootera*, *Trapped*,
*Bajirao Mastani*, *Dear Zindagi*, *Sanam Re*, *Masaan*, *The Sky Is Pink*, and
*Mom*. Some choices, notably *Trapped* and *Sanam Re*, still warrant human
relevance review. The current catalog's emotional keyword score is zero for
many recognizable emotional films, so this change does not replace richer
metadata or human evaluation.

Verification: `python -m pytest -q` yielded 182 passed, 3 skipped in this
checkout; `python -m ruff check .` passed; `python -m ruff format --check` on
the four changed Python files passed. Whole-tree formatting still flags three
pre-existing files outside this change. No production response was measured.

## 2026-12-19 — Cinematic loading feedback

Added a subtle orange shimmer to recommendation placeholders, three animated
film-frame dots, and a gentle fade when the featured result appears. After
eight seconds the status says that matching is still in progress. Motion is
only enabled when reduced motion is not requested; timers clear on unmount.
Frontend production build, lint, and all 12 existing tests passed. Formatted
both changed frontend files with Prettier. Browser appearance and the hosted
Vercel deployment have not been verified in this change.

## 2026-12-19 — Prioritize scored CSV matches

Initial preset searches prioritize reviewed CSV title, year, media type and mood
matches with scores 3 then 2. Scores 0 and 1 receive no priority. Catalog filters
still apply. Show different picks uses normal catalog ranking and excludes seen
IDs. Free text and surprise searches retain normal ranking. Missing matches fall
back to catalog ranking. The derived score file comes from the supplied CSV;
its review_status field alone does not establish independent human review.

## Recommendation feedback

The results page accepts Good match, Poor match, Already watched, and Loved it
for each title. Viewers can change or clear their feedback. The browser stores
feedback locally. Future requests exclude watched and poorly matched titles and
send up to three genres from positive feedback. The engine gives those genres a
small ranking bonus, with reviewed picks and explicit filters taking precedence.

The frontend build and all 12 frontend tests passed. The backend suite passed
183 tests with three skipped because release assets were absent from the
checkout. Feedback currently supports personalization within one browser.
Shared feedback collection and model evaluation remain future work.

## 2026-12-19 — Durable recommendation feedback storage

Added an append-only feedback API and a Supabase-compatible `feedback_events`
table contract. Each feedback action includes the anonymous browser session,
title metadata, active query constraints, and whether the user set or cleared
the choice. The frontend sends events without blocking recommendations, while
the backend stores them only when the server-side feedback URL and key are
configured. No provider credential is exposed to the browser.

Verification: backend feedback endpoint tests, the full backend suite, frontend
lint, tests, and production build are required before publishing. The hosted
database table and Render environment variables must be configured separately;
Render Free local disk is not durable shared storage.

## 2026-12-19 — Use reviewed candidates for explicit emotions

Reviewed candidates are now eligible for explicit desired emotions as well as
the eight preset moods. Common intent aliases connect funny and feel-good to
the reviewed happy set, and emotional to the reviewed sad set. Hard language,
media-type, runtime, exclusion, and displayed-title filters still run first;
reference-title searches remain semantic so they are not overridden by the
review set.

Explicit `funny` requests now also require a Comedy catalog genre before
ranking. This prevents a semantically similar but non-comedy series from being
presented as the top match.

## 2026-12-22 — Recommendation form actions

Moved Find my picks below Preferences and placed Surprise me beside it at the
end of the form. The prompt still supports Ctrl+Enter or Command+Enter to submit.

`npm run lint`, `npm test` (12 tests), and `npm run build` passed. Prettier
passed for both edited frontend files. The full formatting check flagged three
existing files. Headless Edge verified action placement with Preferences open,
keyboard focus order with it closed, and no horizontal overflow at 320, 390,
and 1440 pixels.

## 2026-12-22 — Center the primary recommendation action

Centered Find my picks under the mood grid and gave it the full width of the
action group. Preferences and Surprise me share a quieter row above it.
Expanded filters still appear before the primary action.

`npm run lint`, `npm test` (12 tests), `npm run build`, and Prettier on both
edited frontend files passed. Headless Edge verified centered placement,
keyboard order, and no horizontal overflow with an active preference at 320,
390, and 1528 pixels.

## 2026-12-22 — From Film to Feeling

Added the three-second SVG film intro alongside the router. It uses the
existing navbar artwork, bypasses reduced motion, supports skipping and
keeps the homepage and API requests active during playback.

In frontend, npm test passed all 18 tests. npm run build, npm run lint
and Prettier on the changed files passed. npm run format:check still
flags the unchanged App.test.tsx, lib/config.ts and vite.config.ts.
Physical-device frame pacing remains unverified.

## Mood text input redesign

Updated only the homepage composer and its submit wiring. Both native
submit buttons use the existing form. Added a three-line field, a perimeter
light, seven examples, a sparkle, a loading state for the route transition
and smaller floating cinema decorations. The results route keeps its
loading state for the rest of the request. No new dependencies.

In both frontend directories, npm test, npm run lint and npm run build
passed (22 tests in the publishing checkout and 23 in development).
Local headless Edge scripts mood.cjs and mood-check.cjs covered both layouts
at 320, 360, 390, 768, 900, 1024 and 1440 pixels. Clipping the reflection
eliminated the mobile horizontal overflow. Checked reduced motion, keyboard
submission and both buttons with intercepted requests. mood-real.cjs verified
one real local request with the new arrow button, HTTP 200 and one result.
Physical phones and Safari remain untested. No public deployment performed.

## Homepage lighting and poster motion

Removed the glasses and popcorn assets, hover rules and floating animation.
The input now has a 7% radial glow with a 38px blur. Its color transitions
from the default orange to the selected card's accent over 600ms. The
existing border shine is unchanged. Mouse movement shifts the poster
grids by at most 5px. Reduced motion disables parallax and color transitions.

In the publishing frontend, `npm run lint`, `npm test` (22 tests) and
`npm run build` passed. Prettier passed on all three changed source files.
`npm run format:check` flagged six unchanged files in the intro, App tests,
API configuration and Vite configuration. The local API health check passed.

The local Edge audit (`node hero-verify.cjs before` and `node hero-verify.cjs`
in the workspace audit cache) found unchanged layout and font measurements
at 320, 360, 390, 640, 768, 900, 1024 and 1440px with no horizontal overflow.
It verified all eight accents, clearing a selection, the border shine,
the 5px diagonal limit, pointer exit, touch events and live reduced-motion
changes. Safari and physical mobile devices remain untested. No deployment.

## Homepage and results UI preview

Matched card borders and checkmarks to their mood colors, softened the poster
fade, reduced the Ready indicator and added a single reflection on button
hover. Preferences now open over 300ms. The loading placeholders follow the
responsive results layout. Posters zoom within their frames. The featured
pick shows its full reasons and each additional pick can reveal the API's
reasons inline. The recommendation engine and request payloads are unchanged.

In frontend, `npm test` passed all 22 tests including new assertions for
opening an explanation and omitting an empty one. `npm run lint`,
`npm run build`, Prettier on Results.tsx, HomePage.tsx and styles.css,
and `git diff --check` passed. Existing project formatting issues remain.

Ran `node ui-preview.cjs` in the workspace audit cache with local Vite,
FastAPI and headless Edge. Health, a semantic search with eight results
and movie details returned HTTP 200. The test held the request briefly
to capture loading screenshots. Checked the 2px hover lift, 300ms panel,
button reflection, inline reasons, reduced motion and overflow at eight
widths between 320 and 1440px. Physical phones and Safari remain untested.
Screenshots are ready for review before any push or deployment.

## 2026-12-23 — Simpler recommendation feedback

The featured pick and grid cards each show one feedback disclosure. Good fit
leans future mood-based picks toward the title's genres. Not for me and Already
seen exclude that title from future picks. Viewers can change or remove a
response. Old browser choices carry over, with Good match and Loved it merged
into Good fit. Reset browser feedback clears this browser's personalization.

Applied Supabase migration `20261223072255_add_feedback_reaction`. A readback
query found all 26 original events categorized and row-level security enabled.
The generated `reaction` column supports reporting while the API can keep
writing the original `choice` field.

In the publishing frontend, `npm test` passed all 22 tests. `npm run lint`,
`npm run build`, Prettier on the edited files, and `git diff --check` passed.
The two backend feedback tests and the live local API health check passed.
The local Playwright audit `node .cache/cinemood-audit/feedback-preview.cjs`
verified keyboard dismissal, focus return, a single open disclosure, set and
clear responses from FastAPI, and layout at 320, 390, 768, and 1440 pixels.
The audit used local feedback storage settings with Supabase writes disabled.
Deployed frontend commit `c008a83` through Vercel. The
`feedback-production.cjs` audit loaded the live results page, selected Already
seen, and removed the response in an isolated browser session. The production
API returned HTTP 202 with `stored: true` for both actions. A Supabase readback
confirmed the `set` and `clear` events under `already_seen`.

## 2026-12-23 — Live feedback effect check

Ran `node .cache/cinemood-audit/feedback-effects-production.cjs` against the
live Vercel site in an isolated browser session. Good fit on Inception and
Not for me on Interstellar each returned HTTP 202 with `stored: true`.
A Supabase readback confirmed `good_fit` and `not_for_me` event rows.
The next recommendation request included Inception's three genres in
`liked_genres` and Interstellar's ID in `exclude_ids`. The API returned HTTP
200 with two results, neither of which was the excluded title.

## V3.0 mood goals and results refinement

Added an optional desired experience after mood selection. The selected goal is
sent through the existing `desired_emotions` recommendation contract. Results
now offer tone refinements and a shorter runtime request. Refinement keeps the
original media, language, companion, and genre exclusions. It starts a fresh
search so earlier results can still qualify for the new goal.

Frontend checks in the publishing checkout: `npm test` passed 23 tests,
`npm run lint` passed, and `npm run build` passed. The new integration test
checks a sad-to-funny choice followed by shorter and lighter refinements.
`git diff --check` passed. Repository-wide `npm run format:check` still reports
five existing files outside this change.

Deployed frontend commit `cc7e265` with `git push origin main`. Vercel served
the new bundle on the production site. `node .cache/cinemood-audit/v3-production.cjs`
passed in headless Edge at 1440px and 390px. The six live requests each returned
HTTP 200 and eight semantic recommendations. The audit verified Sad → Make me
laugh, Shorter picks lowering the runtime cap from 120 to 90 minutes, and
Something lighter keeping the shorter cap. All results respected the English
movie filter and horror exclusion. Safari and physical phones were not tested.

### Mood goal layout

Moved the optional mood goal into the mood selection section. The heading and
choices share one row when space permits, and the choices wrap beneath the
heading on smaller screens. The selection uses the active mood color.

`npm test` passed all 23 tests. `npm run lint` and `npm run build` passed.
`node .cache/cinemood-audit/mood-goals-layout.cjs` verified the local layout,
keyboard selection, and clearing the mood in headless Edge at 320, 390, 768,
and 1440 pixels.

Deployed layout commit `7b58640` with `git push origin main`.
`node .cache/cinemood-audit/mood-goals-layout.cjs --production` confirmed the
new Vercel bundle and passed at 1440px desktop and 390px mobile emulation in
Edge. The choices sat beside the heading on desktop and wrapped below it on
mobile. Both widths passed the overflow and selection checks. The production
API returned eight semantic recommendations per run for Sad → Make me laugh.
Mobile verification used emulation.

## V3.1 watchlist and taste profile

Added browser storage for saved movies and series, a saved mood filter,
details and feedback on the watchlist. The profile counts current reactions
and uses the same top genres as the recommendation request. Older feedback
supports genre and format counts. New Good fit entries can also include the
search mood and original language. Clearing feedback preserves saved titles.

In the publishing frontend, `npm test` passed 24 tests including legacy
feedback and watchlist persistence. `npm run lint`, `npm run build` and
`git diff --check` passed. From the workspace root,
`node .cache/cinemood-audit/v31.cjs` checked FastAPI health and real local
recommendations with remote feedback storage disabled. Headless Edge verified
saving, reloading, mood filtering, details, feedback, reset and removal.
Layout checks passed at 320, 390, 768 and 1440px. Browser data stays on the
current device. Physical phones and Safari remain untested. Deployment awaits
the user's instruction.

### V3.1 library design review

The watchlist pairs posters with runtime, genres and feedback. Desktop cards
include a synopsis. Added format filters alongside the saved mood selector.
The profile groups feedback totals in a ring with labeled counts and places
genres beside it on wide screens. Mobile navigation uses a dedicated row.

npm test passed 24 tests. npm run lint and npm run build passed. The local
node .cache/cinemood-audit/v31.cjs run verified format and mood filtering,
saved details, reload, profile reset and removal with Edge and local FastAPI.
Both pages passed overflow checks at 320, 390, 768 and 1440px. The design
is local and awaits deployment approval.

### V3.1 production release

Pushed 35b9114 to main. The live Vercel site passed node
.cache/cinemood-audit/v31-live.cjs at 1440px and 390px in Edge.
Each isolated browser session received eight semantic picks. Verified saved
titles across reloads, format and mood filters, details, profile totals and
top genres, reset independent of saved titles, removal and horizontal fit.
The mobile run used touch emulation. Test feedback uploads were blocked.

## V3.2 discovery preview

More like this uses similar_to with a composite ID to retrieve the selected
title's stored vector or lexical document. It keeps hard filters, excludes
the seed and uses the configured similarity weights. Hidden gems filters
movies before ranking to ratings of at least 7 and 100–999 votes. Series
lack comparable vote counts. Replace requests one unseen result and keeps
the original list when none is available or the request fails.

Frontend npm test passed 25 tests, npm run lint and npm run build passed.
Backend Ruff checks passed on edited Python files. Python -m pytest
tests/test_recommender.py tests/test_api_integration.py -q passed 64 tests
and skipped one missing local artifact check. The workspace audit
node .cache/cinemood-audit/v32.cjs used the prepared development catalog
and publishing API. Health and real semantic requests passed, including
similarity from results and watchlist, return to original results, replacing
one pick, hidden gem thresholds, and simulated replacement network failure.
Checked overflow at 320, 390 and 1440px in Edge. Human relevance evaluation
remains open. Both backend and frontend await deployment instruction.

### V3.2 production deployment

Pushed b89bb2d to main. The frontend reached production first. Render briefly
rejected similar_to with 422, then accepted both V3.2 fields. Reran node
.cache/cinemood-audit/v32-live.cjs on cine-mood-iota.vercel.app. All 12
requests returned HTTP 200 in semantic mode across Edge desktop at 1440px
and mobile touch emulation at 390px. Verified one replacement with seven
picks preserved, similar titles from results and watchlist, original list
restoration, gem eligibility, toggle off and horizontal fit. Physical mobile
devices remain untested.

### Remove results refinement panel

Removed the Refine these picks panel and its unused handler, presets and
styles. Updated the existing mood goal test to retain its request assertions
and verify that the results refinement panel is absent. npm test passed all
25 tests and npm run lint passed. This change is local.
The frontend production build also passed.

### Panel removal production verification

Deployed 517baf5 with git push origin main. The public Vercel bundle omits
the refinement panel. node .cache/cinemood-audit/remove-refinement-live.cjs
passed in Edge at 1440px and 390px with mobile touch emulation. Each run
used Sad and Make me laugh, received eight semantic results with HTTP 200,
and verified no refinement panel or Shorter picks button, visible discovery
actions and no horizontal overflow. Physical phones were not tested.

### Remove reasons from recommendation grid cards

Removed the Why this pick disclosures from the grid cards and their unused
CSS. The top match component and its rendered explanation are preserved.
The existing integration test now verifies the grid reason is absent and
the top match reason is visible. All 25 frontend tests, lint and build
passed. git diff --check passed. This update is local.

### Card explanation removal deployment

Published 57fb973 through GitHub main. The public Vercel bundle and
node .cache/cinemood-audit/remove-card-reasons-live.cjs passed at 1440px
desktop and 390px mobile touch emulation in Edge. Both real searches
returned eight semantic recommendations with HTTP 200. Verified no grid
reason disclosures and confirmed the top match still displays Why this fits
with the full API reason. No horizontal overflow was observed.

## CineMood v4.0 local group viewing and sharing

Couple supports two people and Friends supports two to six on one device.
Each distinct choice contributes once through the existing desired_emotions
control. Shared links carry up to eight ordered catalog IDs. Recipients can
open available titles even if a lookup fails. No API or model changes.

- Frontend npm test passed 28 tests. npm run lint and npm run build passed.
- Prettier --check passed for all nine changed frontend files. npm run
  format:check flagged six untouched files in intro, API, config and Vite.
- node .cache/cinemood-audit/v40.cjs from the workspace passed the local
  API health check, real recommendations, copy action, nested dialog dismissal,
  fresh-session ordered lists and single-title links in Edge at 1440px and
  touch emulation at 390px and 320px. No horizontal overflow observed.
- Native OS sharing was not sent. Remote group voting is outside this version.
  Deployment and production verification await user instruction.

## CineMood v4.0 production verification

git push origin main published d49a8c4. Production served index-KU9QaudC.js.
node .cache/cinemood-audit/v40-live.cjs passed both Couple and Friends
in Edge at 1440px desktop and 390px mobile touch emulation. All four requests
sent the selected emotions and viewing context and returned HTTP 200 with
eight semantic recommendations. Copy link succeeded. Fresh sessions showed
the same ordered titles and the correct single title. No horizontal overflow.
Native OS sharing to third parties and physical devices were not tested.

## Rollback of CineMood v4.0

git revert --no-edit d49a8c4 and git push origin main published e1ab725.
git diff 57fb973 HEAD showed identical committed trees. The local progress
notes remain separate. node .cache/cinemood-audit/rollback40.cjs passed
against production index-BNHycrKA.js on 1440px Edge and 390px touch
emulation. Both returned eight semantic picks and retained the top match
reason. Group and sharing controls are gone. No further deployment pending.

## Compact mood follow-up (local)

Centered the question and options inline from 768px and stacked them into
two rows on smaller screens. Short labels preserve the existing emotion
values. Icons hide below 480px. Selected options use the mood color.

- `npm run lint`, `npm test` (25 tests), and `npm run build` passed.
- `npm run format:check` flagged nine existing files. The original
  `src/App.test.tsx` also failed Prettier before the label change.
- `node goals-layout.cjs` from the workspace's local .cache/cinemood-audit
  directory checked the built frontend in headless Edge with reduced motion
  and external requests blocked. All eight moods passed layout and selection
  checks at 320, 360, 375, 390, 480, 640, 767, 768, 1024 and 1440px.
- Safari and physical phones remain untested. No deployment performed.

### Compact mood follow-up in production

`git push origin main` published 9d01ecb. The live site served index-D95nkhu6.js.
`node goals-live.cjs` in .cache/cinemood-audit passed all eight moods at
1440, 768, 767, 390 and 320px in Edge. Verified centering, row placement,
no horizontal overflow and selection toggling. Mobile used touch emulation.
Physical phones and Safari remain untested.

### Homepage actions (local review)

Borderless secondary buttons, divider, orange preference count and a
52px primary button with lighter shadow. npm test (25 tests), npm run lint,
npm run build and Prettier checks for both changed files passed.
Local headless Edge (node actions.cjs in .cache/cinemood-audit) verified
320, 360, 390, 768 and 1440px with and without an active filter, plus hover
and reduced motion. Physical devices and Safari untested. Awaiting review
before deployment.

### Homepage actions in production

git push origin main published 0c79136. After the previous bundle cleared,
node actions-live.cjs in .cache/cinemood-audit passed on index--qq0Hz0T.js
in Edge at 1440 and 768px and touch emulation at 390, 360 and 320px.
Verified preference toggles, no overflow, 52px CTA, 12px gap, desktop hover
and reduced motion. Safari and physical phones remain untested.

### Expanded Preferences (local review)

Four native selects with icons, two columns from 360 to 767px, one below
360px. The common genre subset is a display choice. Show all exposes the
catalog and collapsed exclusions remain removable. Reset all stays beside
the disclosure. Recommendation values are unchanged.

npm run build, npm test (25 tests) and npm run lint passed. Local Edge
(node new-panel.cjs in .cache/cinemood-audit) checked 320, 360, 390, 768
and 1440px with offline fallback options and reduced motion. Verified
expanded and collapsed genres, individual removal, reset and no horizontal
overflow. Live catalog, Safari and physical devices were not tested.
Awaiting preview approval before deployment.

### Preferences production verification

git push origin main published d12e656. node live-panel.cjs in
.cache/cinemood-audit passed on index-CRiOqNZL.js with all 31 live genres.
Edge verified 1440 and 768px plus 390, 360 and 320px touch emulation,
column counts, no horizontal overflow, genre expansion, individual
removal and reset. Physical devices and Safari remain untested.

## December 24, 2026 — TMDB integration and v3 evaluation

Audited 25,454 titles, the Kaggle TMDB IDs, TVMaze IDs, IMDb supplement, reviewed scores, ONNX pipeline and separate publishing checkout. Added the optional async TMDB client, bounded discovery, backup-first SQLite migration, provider mapping, incremental sync, artifact validation and release preflight. The layouts now include poster loading states, season and episode data and source-aware credits.

The working app retains strict mood admission and publishing retains soft mood scoring. Specific topics take priority over general mood reviews. See the [evaluation](recommendation-engine-v3.md).

### Checks

- Used the existing Python 3.12 environment for `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q` in each backend. Ruff passed. The working suite passed 204 tests and the publishing suite passed 205. The latter used backend paths pointing to the working DB, embeddings and model.
- `python scripts/validate_tmdb_catalog.py` passed with 20,454 movies, 5,000 series, no live API mappings and matching vector identities, hashes, model revision and fingerprint. `python scripts/update_embeddings.py --dry-run` found 25,454 reusable and zero changed vectors. An in-memory migration on a copy of the real DB passed integrity and foreign key checks, with the original timestamp unchanged. Mock pilot tests covered retry, redaction, backup, dry run, mixed IDs, interruption and resume.
- Ran `python scripts/test_recommendations.py --query "I want an adventurous treasure hunting movie."`, `python scripts/benchmark_engine.py --output data/benchmark-v3.json` and, in both backends, `python scripts/evaluate_v3.py --version 2 --output data/eval-v2.json` and `--version 3 --output data/eval-v3-final.json`. The 22 semantic cases per method met all checked constraints on returned picks with no within-response duplicates. The working comparison returned 129 then 147 picks. Publishing returned 174 then 168. V3 had eight treasure mentions in both checkouts. The strict Hindi comfort query still returned no results. No independently graded top eights were available.
- Ran temporary loopback Uvicorn, `python scripts/check_health.py --base-url <loopback-url>`, readiness, real movie and TV requests and detail lookups. Health passed, readiness reported semantic, and three recommendation POSTs returned HTTP 200 with eight results each. A cold request took 13.262 seconds under load. The final publishing `python -m scripts.profile_deployment` run sampled a peak of 507.9 MiB. A 512 MiB instance leaves insufficient headroom.
- Ran `npm run lint`, `npm test`, `npm run build` and `npm run format:check` in both frontends. ESLint and both production builds passed. Vitest passed 23 working and 25 publishing tests. Prettier passed on all edited frontend files. Whole-tree checks still report the three existing intro files in both copies and publishing's `src/lib/api.ts`, `src/lib/config.ts` and `vite.config.ts`. Left those unrelated files untouched.

### Pending live work

`python scripts/sync_tmdb_catalog.py --check-auth` could not connect. A credential-free HTTPS diagnostic also timed out. Key validity is undetermined. `python scripts/sync_tmdb_catalog.py --pilot --dry-run` stopped at the permission check. The official terms page was unavailable and the published transcription indicates restrictions. Confirm permission for ML, caching, embeddings and any private release before enabling those operations. No live pilot, full acquisition, catalog publication or deployment took place. Verify CDN assets on a connected network, evaluate after a permitted pilot, collect blinded labels and profile again before deployment.

## December 24, 2026 - TMDB connectivity and licensing follow-up

The default API hostname timed out on the local network. Added a fixed HTTPS fallback to api.tmdb.org on connection timeout, within the existing retry budget. No OS resolver changes. The working backend's `python scripts/sync_tmdb_catalog.py --check-auth` succeeded with the configured key. No titles were fetched. Both backends passed `python -m pytest tests/test_tmdb.py -q` (10 tests each) and Ruff lint and format checks on the changed Python files.

Retrieved the [official terms](https://www.themoviedb.org/api-terms-of-use) directly over certificate-verified HTTPS using public DNS for the document request. Sections 1.A and 1.C restrict use in ML applications. The standard agreement does not authorize this pilot. The import gate remains closed. No live sync, recommendation retest, deployment or catalog changes were made. Review the existing dataset and artwork rights separately before production use.

## December 24, 2026 - Local movie feedback and API rollback

The earlier TMDB sync instructions are historical. Removed the API integration, sync tooling and provider configuration from both copies. Kept existing poster attribution, local catalog, embeddings and private environment files. No import or deployment took place.

Added request-scoped feedback ranking to semantic v3 and wired movie feedback through both clients. See the [method and limitations](recommendation-engine-v3.md#movie-feedback).

- Ran `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q` in both backends. Checks passed with 196 working and 197 publishing tests. A temporary working Uvicorn server passed `python scripts/check_health.py --base-url <loopback-url>`.
- Ran `npm run lint`, `npm test` and `npm run build` in both frontends. Both builds and lint passed with 23 working and 25 publishing tests.
- Ran `python -m scripts.evaluate_feedback` in both copies using the working catalog and model. Each returned eight picks and eight fresh adjusted picks for adventure treasure hunting and Gujarati comedy. Editorial pair agreement reached 67.1%. Collect independent viewer feedback before drawing conclusions about user satisfaction, especially for happy requests.

## Movie personalization and mood evaluation

Added mood expressions, milestone and bittersweet query context, a regularized ranker using genres and centered MiniLM vectors, persistent browser feedback and a per-mood good-fit count. The working app accepts comedy plus semantic support for broad happy requests and screens out intense genres and distressing themes. Explicit tone and hard filters still apply.

Ran `python -m scripts.compare_ranking` with the local model and catalog. Two stratified folds per mood use opposite-fold editorial grades as simulated likes and dislikes. Review boosts are off. The baseline replays the previous feedback and canonical mood rules. Precision uses eight slots including empty slots. NDCG discounts lower positions and uses the ideal ordering of each pool. Seven moods had enough labels. Adventure had only one low grade. The 16 happy titles and other small pools informed tuning, so these are development results. The browser counts actual ratings separately.

The publishing app uses its existing softer mood scoring and blends 25% learned scores with 75% previous feedback scores. Happy NDCG@8 held at 0.9461 and Precision@8 at 0.6875 with six picks on average. Overall NDCG@8 rose from 0.6234 to 0.6304 and Precision@8 from 0.4107 to 0.4196. The full learned score alone reduced happy NDCG@8 to 0.9223, motivating the blend.

Ran `python -m scripts.evaluate_feedback`, Ruff lint and formatting, and `python -m pytest -q` in both backends. The working and publishing suites passed 196 and 197 tests respectively. Ran `npm run lint`, `npm test` and `npm run build` in both frontends.

## CineMood ML v4.0

Activated v4 with a cached MiniLM projection toward each viewing goal and away from distressing plots. Combined this signal with catalog quality and the existing ranking, personalized feedback and diversity selection. A sad mood defaults to comfort while explicit requests for an emotional experience retain priority.

Ran `python -m scripts.benchmark100 3`, `python -m scripts.benchmark100 4` and `python -m scripts.compare100` from each backend using the working catalog, embeddings and local models. The fixed CSV includes 20 cases each for happy, sad and stressed plus eight each for the remaining five moods. The engine receives the text and movie or series control. Other annotated constraints are checked against returned metadata. Each result file includes empty positions. Both versions passed annotated filters and title uniqueness checks. The genre and distress flags overlap ranking features and only measure metadata agreement.

Publishing v3 and v4 filled 749 and 780 slots and produced 86 and 96 complete lists. Unique IDs grew from 404 to 414. Model NDCG@8 moved from 0.7631 to 0.7755. Happy moved from 0.6745 to 0.6964, sad from 0.6472 to 0.6843 and stressed from 0.7624 to 0.7652. Across the 100 prompts, 35 scores increased, 24 decreased and 41 tied. This copy uses lighter stress scoring after the stronger blend reduced coverage. The paired pool changes with each experiment.

The separate MS MARCO cross-encoder scores the first 550 overview characters against a fixed question per mood. Linear gains are percentile ranks among unique titles pooled across both versions for that mood. Ideal DCG uses the eight best pooled titles for the prompt. Empty slots score zero. These scores measure relative synopsis relevance and coverage. The same prompts informed tuning. Independent viewer ratings and validation on new prompts remain outstanding. Plot cues cannot verify suitability.

Both backends passed `python -m ruff check .`, `python -m ruff format --check .` and `python -m pytest -q` with 199 working and 200 publishing tests. The working FastAPI TestClient exercised all three focus moods with opposite feedback histories. No deployment.

## CineMood ML v4.1 contextual ranking

Enabled more specific semantic queries for celebrations, requested humor, animation, family and partner contexts. The publishing copy retains its previous sad-mood ranking and uses a softer comedy description for language-constrained stress requests. The public ranking version stays at 4.

Ran `python -m scripts.benchmark100 41` and `python -m scripts.compare100` using the previous v3 and v4.0 lists and the original cohort report. To recreate those inputs run `python -m scripts.benchmark100 3`, `python -m scripts.benchmark100 4` and `python -m scripts.compare100 --baseline`. Three-way pooling changes historical absolute scores. Model NDCG@8 increased from 0.7397 to 0.7845 overall, happy 0.5889 to 0.7627, sad 0.6843 to 0.6843, stressed 0.6936 to 0.7437. Of 100 prompts, 22 increased, 77 tied and case 52 fell by 0.0001. Happy titles increased from 86 to 110 distinct IDs and maximum appearances fell from nine to six. Both versions returned 780 picks. All returned picks passed annotated filters. Scores are tuning diagnostics using a model-based mood proxy.

Ruff lint and formatting passed. `python -m pytest -q` passed 201 tests. No deployment.

## Publishing alignment and Tamil comedy

Saved the prior exports as `data/pre-parity.csv`. Aligned publishing happy and comfort projection scoring with the working ranker and retained softer stress scoring for language coverage. Language-filtered stress comedy movies receive a stronger synopsis cue bonus and a smaller semantic blend. No title or language-specific list is used.

Ran `python -m scripts.benchmark100 41` in both backends against the same local snapshot, `python -m scripts.compare_apps ../../.publish-cinemood/backend/data` from the working backend and `python -m scripts.compare100` in publishing. The shared report at `CineMood/backend/data/app-comparison.csv` pools publishing v4.0, prior publishing v4.1 and the two current runs. The comparison script needs the saved publishing v4.0 and pre-change exports. Percentiles and ideal lists depend on the pool. Earlier standalone scores are only comparable within their own reports.

Shared model NDCG@8 was 0.76244 for prior publishing, 0.75082 for working and 0.78517 for updated publishing. Case 52 scored 0.811562 for publishing v4.0, 0.815676 for prior publishing, 0.749673 for working and 0.825299 for updated publishing. The publishing-only replay also improved from 0.8051 for v4.0 to 0.8169. Both FastAPI requests with and without a movie control matched the eight Tamil comedy picks. Publishing filled 784 slots and 97 complete lists versus 748 slots and 90 complete lists for working. Both passed annotated constraints and uniqueness checks. Publishing improved on 27 prompts, tied on 61 and declined on 12 versus its prior version. Rankings and calibration used this benchmark. Viewer satisfaction requires independent feedback.

Ruff checks and formatting passed in both backends. `python -m pytest -q` passed 200 working and 201 publishing tests. Changes are local.

## CineMood ML V5.0

Activated V5 in both local copies. Added viewing-goal detection for stress and conflicting emotions, feedback persistence in the working app, offline signed item similarities and a global genre preference model. See [V5 methods and commands](ml-v5.md).

The database contained 61 events, 51 active preferences from four browser sessions, and six titles shared by multiple sessions. Trained on 15 aggregate genre differences using `python -m scripts.train_v5 --aggregates data/v5-aggregates.json`. No title pair met the minimum of three shared raters. Collaborative behavior was verified with test fixtures only. Aggregate rating provenance cannot distinguish test activity from genuine viewers.

Ran `python -m scripts.unseen 4`, `python -m scripts.unseen 5` and `python -m scripts.unseen compare`. The initial 100 prompts had no exact duplicates from the prior set. The final revision increased situation-specific weighting. Model scores are relative to each pair of candidate lists.

Initial blind run — overall 0.7851 to 0.8010, stressed 0.7023 to 0.7038, mixed 0.7772 to 0.7854, happy 0.8980 to 0.8947.

Revised context ranking on the same prompts — overall 0.7659 to 0.8148, stressed 0.6509 to 0.7450, mixed 0.7478 to 0.7984, happy 0.8980 to 0.8947.

The working app returned 744 picks versus 743 previously. Publishing returned 779 versus 775. No annotated constraint violations. Stress variety fell from 146 to 117 unique titles in working and 143 to 114 in publishing. Further validation needs independent viewers and new prompts. Ruff lint and formatting passed. Ran `python -m pytest -q`, working frontend `npm run lint`, `npm test` and `npm run build`. The working suite passed 203 backend tests and 23 frontend tests after rerunning Vitest separately. The build passed. No deployment.

The publishing backend passed all 204 tests on the final rerun with `python -m pytest -q --tb=short`. Recomputed the four comparison summaries from the saved CSV files.

## Permanent catalog exclusions

Removed movie IDs 1752936, 1222724 and 646302 from the shared local catalog. Applied ID and normalized title checks to both rankers, database builds and production archive installation. Ran scripts.fetch_production_data.clean_catalog against a temporary publishing copy and the working data. The publishing simulation reused all 25,451 vectors. The working python scripts/validate_embeddings.py verified 20,451 movies and 5,000 series. Ran python -m pytest -q tests/test_recommender.py with 50 working and 44 publishing tests passing. The restarted local semantic API returned zero results with only those IDs allowed and eight for a regular comedy query. No remote archive update or deployment. Production needs a new build to apply these exclusions.

## V5.0 production release preparation

Ran python -m pytest -q, python -m ruff check ., npm run build, npm test and npm run lint. All 205 backend and 25 frontend tests passed along with build and lint. Tested clean_catalog twice on the expanded release archive with 25,451 reusable vectors. Browser filtering also rejects the three withdrawn IDs. The build retrieves the pinned v5.0 aggregate model from the private cinemood_models table using the existing feedback server connection. Verified 15 genres, service read access and denied browser read privileges. No eligible collaborative pairs in this release. Check ranking_version and feedback_model_loaded on live recommendation responses.

## README screenshot refresh

Captured the live home and results pages with node readme.cjs and node readme-mobile.cjs in the local audit workspace. Used Edge at desktop and mobile viewport widths and a real Happy mood search. Reviewed the four JPEGs for loaded posters and visible controls. The mobile captures use browser emulation. Historical audit images remain in docs/audit.

## README feature and demo update

Checked the production frontend, V5 configuration and API routes against the README. Invoke-WebRequest returned HTTP 200 for the demo. Invoke-RestMethod on the live readiness endpoint reported semantic mode, 20,451 movies and 5,000 series. A Node check against git ls-files and README headings passed for 21 internal references. git diff --check passed. Earlier evaluation results describe the frozen benchmark only. Documentation changes required no application build.

## Render Free memory reduction

The API now releases ONNX scratch memory, shares repeated catalog tags and reuses normalized weights within each search. Production requests wait for one scoring slot before taking a worker thread. Concurrent searches can take longer. Health checks use the normal worker pool.

On Windows with the 25,451-title catalog, the local FastAPI TestClient profile sampled process RSS every 10 ms. Ten sequential requests peaked at 519.0 MiB before and 443.0 MiB after. All ten JSON responses matched exactly. Three concurrent searches returned the same responses and raised the peak to 444.6 MiB. The profile used one BLAS thread and disabled tokenizer parallelism. Render measures memory on Linux, so verify the peak under live traffic in Metrics.

Ran `python -m scripts.profile_deployment` for the initial engine baseline, `python -m pytest -q` with 206 passing tests, `python -m ruff check .` and `python -m ruff format --check .` with both checks passing. The benchmark in `scripts/benchmark_engine.py` ran six queries in each mode using the local data paths and a temporary output directory.
