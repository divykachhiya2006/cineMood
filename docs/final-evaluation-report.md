# CineMood Engine V2 final evaluation

## Scope and evidence

The comparison uses 140 authored queries: 116 development and 24 final holdout.
The original 92 queries and 24 prompts inspected during an earlier pass are
development data. Twenty-four newly authored prompts were frozen before the
final comparison and excluded from sensitivity trials and configuration changes.
The prompts cover eight moods, viewing situations, movies, TV series, mixed
media, Hindi, Korean and Japanese preferences, reference titles, episode and
movie runtime caps, and explicit exclusions.

The frozen query file is
[queries.json](../backend/evaluation/final-v2/queries.json). The source script
is [final_engine_evaluation.py](../backend/scripts/final_engine_evaluation.py).
All seven methods use the same intent parser, catalog and hard constraints.
The original methods use their original ranking policy with the current shared
parser, features and catalog; they are not restored historical snapshots. Engine V2 applies
its configured relevance threshold. Cross-encoder reranking uses the locally
prepared CPU model.

Popularity ranks available vote counts. TVMaze series have no vote counts, so
series-only popularity results are tied and resolved by stable content ID; this
baseline cannot represent real television popularity. Genre-only scores also
tie when a single requested genre is already enforced by filtering, or when no
genre is requested. These are intentionally simple diagnostic baselines.

## Human review

The [label CSV](../backend/evaluation/final-v2/human_labels.csv) has 7,373
recommendation rows with query, selected mood, title, media type, genres,
overview, algorithm, rank and an empty relevance rating. The review scale is
0 for completely irrelevant, 1 for slightly relevant, 2 for relevant and
3 for excellent. Repeated query and title pairs across methods must receive
the same grade. The local
[labeling script](../backend/scripts/label_engine_results.py) presents each
unique pair once and copies its rating to all algorithm rows.
Algorithm and rank are hidden during CLI review, and pairs are presented in a
deterministically shuffled order. Development-only labeling is the default.

Run from the backend directory.

```powershell
.\.venv\Scripts\python.exe -m scripts.label_engine_results label
.\.venv\Scripts\python.exe -m scripts.label_engine_results evaluate
# Only after development choices are frozen:
.\.venv\Scripts\python.exe -m scripts.label_engine_results label --split holdout
```

Precision@5 and Precision@8 count grades of at least 2 and divide by 5 and
8 respectively. NDCG@8 uses graded gain and a pooled ideal after every
title in a query's pool has been judged. Blank labels never become zero.
These three metrics are intentionally blank in the automated summary.

The [manual mood review](manual-mood-review.md) displays actual top picks for
each of the eight moods separately for movies and series. Its ratings are
also blank for independent inspection.
The separate [manual CSV](../backend/evaluation/final-v2/manual_labels.csv)
contains full overviews and can be labeled locally:

```powershell
.\.venv\Scripts\python.exe -m scripts.label_engine_results label --csv evaluation/final-v2/manual_labels.csv --split all
```

Manual mood judgments are acceptance feedback; they are separate from the
pooled seven-method benchmark and its relevance metrics.

## Measured holdout comparison

These are local single-process CPU observations on 24 fresh holdout queries.
Each method ran sequentially in a fixed order, so latency and process memory
reflect caching and method order. RSS includes previously loaded models.
There is one observation per query, without repeated-run confidence intervals.
Engine construction happens before request timing; lazy initialization inside
requests is included. These are local engine timings, excluding HTTP and image
fetches. P95 uses NumPy's linear-interpolated 95th percentile.
Constraint satisfaction covers the benchmark's annotated media, language,
runtime, genre and adult flags, rather than subjective emotional suitability.
It is measured for nonempty lists. An empty list is
undefined and never counted as a successful constraint check.

| Method | Constraints | Diversity | Coverage | Duplicates | Mean seconds | P95 seconds | Mean returned |
|---|---:|---:|---:|---:|---:|---:|---:|
| Popularity | 1.000 | 0.748 | 0.00204 | 0 | 0.406 | 0.846 | 7.67 |
| Genre | 1.000 | 0.775 | 0.00200 | 0 | 0.450 | 1.000 | 7.67 |
| TF-IDF | 1.000 | 0.752 | 0.00656 | 0 | 0.353 | 0.733 | 7.67 |
| Semantic | 1.000 | 0.717 | 0.00636 | 0 | 0.416 | 0.904 | 7.67 |
| Original hybrid | 1.000 | 0.692 | 0.00656 | 0 | 0.435 | 0.969 | 7.67 |
| Improved hybrid | 1.000 | 0.658 | 0.00600 | 0 | 0.641 | 1.666 | 6.96 |
| Cross-Encoder | 1.000 | 0.686 | 0.00544 | 0 | 2.493 | 3.228 | 6.04 |

Coverage is unique recommended IDs divided by the 25,000-title catalog.
Genre diversity is mean pairwise Jaccard distance for known genre sets.
All methods had zero normalized-title duplicates in the returned lists.
The full [summary](../backend/evaluation/final-v2/summary.csv) includes
development measurements and process RSS. The approximately 1.02 to 1.20 GiB
RSS range is cumulative process memory, not isolated memory per method.

![Measured latency](../backend/evaluation/final-v2/latency.png)

![Measured diversity](../backend/evaluation/final-v2/diversity.png)

![Measured catalog coverage](../backend/evaluation/final-v2/coverage.png)

## Confirmed correction

Development inspection found **Hope** in happy movie recommendations despite
an overview describing sexual assault and grief. Positive semantic and emotional
signals had outweighed that contrary metadata. Engine V2 now applies a configurable
0.28 soft penalty when an overview explicitly contains distressing themes and the
request seeks comforting, relaxing or feel-good entertainment. Explicit requests
for intense emotions, relevant intense genres or those topics bypass this penalty.
The rule applies to movies and series without title-specific exclusions. The
manual happy movie output no longer contains Hope. Regression tests cover both
media types and explicit intent overrides. This is a heuristic correction, not
a verified safety classifier or evidence of an overall relevance gain.

## Selection and limits

The current improved hybrid remains the local configured default. It satisfied
every independently checkable hard constraint in this run and returned fewer
titles when its relevance gate did not find enough candidates. The Cross-Encoder
increased measured latency and reduced average fill on this holdout. Its genre
diversity was higher than the improved hybrid, while catalog coverage was lower.
Those observations alone cannot identify the method users prefer.

No method has a verified human relevance advantage because independent ratings
are still blank. Development sensitivity trials are recorded in
[sensitivity.csv](../backend/evaluation/final-v2/sensitivity.csv). They vary
mood, semantic, quality and contextual weights, pool size, thresholds and MMR
across 11 configurations on 17 development queries. They measure runtime and
list length, with exact configurations and query IDs saved for reproduction.
Their quality columns remain blank. We have not selected new weights from
catalog-derived similarity proxies.

Once reviewers complete development labels, tune against Precision@5 and
NDCG@8 while monitoring constraints, coverage, diversity and latency.
Freeze one configuration, then score an untouched holdout. The final set here
was untouched until this measurement; now that its outputs exist it must not
guide further tuning. A new holdout is needed if its results inform later changes.

Series metadata still lacks keywords, votes, season totals and episode counts.
Human review should assess emotional fit and unwanted tone directly because
catalog tags and semantic scores cannot certify either.

Verification: 176 backend tests passed; Ruff lint and format checks passed;
16 production path API smoke journeys passed. The notebook's code cells ran
against the saved summary. The manual sheet contains 112 ungraded results
across 16 mood and media requests. Frontend lint, format check, all 12 tests,
TypeScript compilation and Vite production build passed. No independent reviewer
has rated the recommendations.

## Reproduction

With the catalog, compatible embeddings and optional cross-encoder already
prepared, run from `backend/`:

```powershell
.\.venv\Scripts\python.exe -m scripts.final_engine_evaluation --prepare
.\.venv\Scripts\python.exe -m scripts.sensitivity_v2
.\.venv\Scripts\python.exe -m scripts.final_engine_evaluation
.\.venv\Scripts\python.exe -m scripts.manual_acceptance
```

The benchmark refuses to overwrite populated human labels and fails if the
cross-encoder falls back. Archive reviewed outputs before starting a new
experiment. [experiment.json](../backend/evaluation/final-v2/experiment.json)
records the catalog fingerprint, frozen configuration, query hash, platform,
Python version, method order and UTC timestamps. The
[comparison notebook](../backend/notebooks/engine_comparison.ipynb) reads the
saved measurements to display actual comparison tables and charts.
