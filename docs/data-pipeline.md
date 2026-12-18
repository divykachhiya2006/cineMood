# Preparing the CineMood catalog

From the backend directory, use the project environment:

```powershell
.\.venv\Scripts\python.exe scripts/setup_data.py
.\.venv\Scripts\python.exe scripts/setup_data.py --refresh
.\.venv\Scripts\python.exe scripts/setup_data.py --movies 20000 --series 5000 --seed 42 --vote-threshold 25 --as-of 2026-12-17
```

Setup verifies the Kaggle movie and TVMaze series snapshots or acquires them, prepares a JSON Lines artifact, builds a temporary SQLite database and checks every feature vector before replacing `data/cinemood.sqlite3`. Missing sources are identified in the quality report. A failed refresh of an existing source raises an error. The API has a separate startup path. Rebuild embeddings with `python scripts/build_embeddings.py` after publishing a new catalog, then restart the API.

For offline preparation with existing snapshots, run these stages independently:

```powershell
.\.venv\Scripts\python.exe scripts/preprocess_dataset.py
.\.venv\Scripts\python.exe scripts/build_database.py
.\.venv\Scripts\python.exe scripts/validate_catalog.py
```

## Eligibility and normalization

The [raw profile](dataset-analysis.md) documents the movie schema. Series now come from the [TVMaze public show index](https://www.tvmaze.com/api), whose [CC BY-SA 4.0 license](https://creativecommons.org/licenses/by-sa/4.0/) permits reuse with credit and ShareAlike. The adapter downloads paginated JSON at a conservative rate, maps scripted, animated, documentary and reality shows to a validated local CSV, and retains TVMaze IDs under `series:<TVMaze ID>`. Movie IDs remain `movie:<TMDB ID>`; the namespaces are independent even when the numeric IDs overlap. The series adaptation (cleaning, selection and derived fields) is made available under CC BY-SA 4.0. Credit and a link to each show appear in the frontend; downstream exports must preserve attribution, the license link and the notice of changes. The movie rows retain their original source and license; combining them in one catalog does not change the movie source license.

TVMaze supplies a show rating average but no vote count in the public index. The adapter preserves the raw average in the ignored snapshot but does not display or weight it as a trusted rating, because the existing Bayesian formula needs a real vote count. TVMaze does not supply an adult flag or age certification. Its adapter uses the non-adult candidate path for the recommendation engine, while family suitability remains explicitly unknown; this does not certify the show as suitable for children. TVMaze poster URLs are hotlinked as its API permits; the index has no backdrop images. A source URL is returned in API details and results.

The reader processes 5,000 rows at a time. It normalizes headers, unescapes HTML, strips markup, and folds whitespace. Eligible rows require a positive numeric source ID, a title with a letter or digit, an explicitly false adult value, an allowed status and a valid ISO release date between 1870 and the chosen cutoff. Movie status must be released. Series may also be returning, ended or canceled. Unknown adult flags and statuses are excluded. The overview must have at least 40 characters and six distinct whitespace-delimited words. This simple measure can disadvantage languages written without word spaces.

Genre and keyword arrays support JSON, bounded Python literal lists, name dictionaries, and comma-, pipe- or semicolon-delimited strings. Labels are case-folded and deduplicated in source order. Missing lists become empty. Missing artwork, invalid numeric values and unavailable ratings become null. Movie runtimes use positive whole minutes through 1,440 and episode runtimes through 360. TVMaze's `averageRuntime` is the episode runtime when available, with `runtime` as fallback. For an episode-runtime array the first valid value is used. Unrecognized language formats become `und`. The selection stage retains the most complete eligible row per media type and ID, breaking ties by vote count and then source order.

## Selection and weighted rating

Each media type uses its own unweighted mean **C** of valid ratings from distinct eligible titles with positive votes. The source rating **R** must lie between 0 and 10. With vote count **v** and prior strength **m**, the calculation is

```text
WR = (v × R + m × C) / (v + m)
```

The default **m = 25** is a design choice. At 25 votes the observed rating receives half the weight. This dampens volatile small-sample ratings while allowing low-vote regional titles to qualify. With missing rating evidence, the title receives the prior. If the entire media pool lacks ratings, weighted ratings stay null. The threshold can be tuned once human relevance judgments are available.

The selection score weights completeness at 50%, weighted rating divided by ten at 22%, vote reliability at 8%, and deterministic seeded variation at 20%. Completeness considers genres, keywords, artwork, runtime and overview length. Reliability uses `v/(v+m)` when a rating is available. The seeded term uses a BLAKE2 digest of seed, source kind and source ID.

Within each language bucket, titles are ranked within their first genre and release decade. A diversity bonus of `0.12/(1+rank/10)` favors high-scoring titles across those strata. Each of English, Hindi, Gujarati, Tamil, Telugu, Malayalam, Kannada, Korean, Japanese and a pooled international group can receive up to 2% of the target as reserved places. Remaining places use the adjusted score across all buckets. Unfilled reservations return to the common pool. Data availability sets the upper bound on each language's representation. Genre order and the pooled international bucket are simplifying assumptions.

## Emotional and situation features

Edit `backend/config/emotions.json` to change evidence terms or the mapping from situations to moods. Each unique term contributes 0.45 for an exact genre match, 0.45 for an exact keyword match and 0.22 for a whole-term overview match. Scores are capped at one. Each situation score averages its configured emotional attributes. Zero means that the rules found no evidence. Scores describe heuristic compatibility. They have no probability calibration or age certification. Family suitability is explicitly unknown for every title.

The English lexicon has limited coverage for untranslated descriptions and does not model negation, irony or conflicting tones. The semantic field combines title, cleaned overview, genres, up to 24 keywords and up to four supported emotional labels. Repeated tags occur only once in the tag list.

## Storage and reproducibility

Raw snapshots remain the source of original values. A temporary disk-backed candidate table handles cross-chunk deduplication and diversity ranking. The selected JSON Lines file ends with a manifest recording input file hashes, dataset versions, thresholds, taxonomy and seed. Pin the cutoff and input snapshots to reproduce a run.

SQLite stores normalized source fields in `titles` and heuristic scores, weighted ratings and semantic text in `features`. Both use the composite key `(media_type, source_id)`. Genres and keywords are JSON arrays. Emotion and situation scores are JSON objects. Indexes cover language, release date and weighted rating within media type. The validator checks integrity, foreign keys, row totals, release cutoff, Bayesian values, taxonomy completeness and score bounds. An incomplete preparation file or failed staged validation leaves the previously published database available.
