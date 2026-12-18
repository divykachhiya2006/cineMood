# TV series recommendation audit

## Source and coverage

The movie source comes from Kaggle. The series source in this repository is
the versioned TVMaze public show index. No separate Kaggle series snapshot is
configured. The local source contains 6,932 records and 5,000 are selected.
The preprocessing manifest records eligibility rejections and selection strata.
The source contains 3,364 ratings and no vote counts, keywords, season counts
or episode counts. Ratings were previously discarded when votes were missing.

The revised catalog retains 2,659 series ratings, with 2,341 unknown.
All 5,000 have an overview. Four lack episode runtime and 15 lack a poster.
There are 438 records without genres. Median overview length is 416.5 characters.
SQLite integrity checks passed.

Selected genres include 1,937 drama, 1,515 comedy, 891 action, 651 adventure,
452 science fiction, 335 anime, 294 fantasy and 280 mystery entries.
Language mapping identifies 3,933 English, 395 Japanese, 147 Korean and
9 Hindi series. Original language is a catalog field and does not identify
production country. Regional coverage is limited.

The selected catalog remains at 5,000 series. The available source has only
6,645 eligible records. Increasing the target alone cannot produce 10,000.
The index is strongly English weighted, and a larger unstratified download
would not guarantee more Indian or Korean dramas. The setup script accepts
larger series targets and requests a larger source snapshot when necessary.

## Changes

Series semantic text includes the premise and available episode duration.
Genres and inferred emotional tags remain part of the representation. The
source has no season or episode totals, so total viewing commitment is unknown.
An explicit total-duration request is flagged as unsupported. Runtime limits
for series apply to episodes. The recommendation explanation identifies this.

Series ratings without vote counts are shrunk toward a neutral score with
0.4 confidence. Movie quality continues to use Bayesian ratings. Series
ranking has separate configurable weights. Both-media selection uses a small
diversity adjustment when competitive candidates from the other type exist.
Explicit series filters remain hard constraints.

The preprocessing language map now recognizes more source language names.
The full catalog was reselected during preprocessing, changing 6,587 movie
embedding texts as well as 5,000 series texts. This affects movie coverage
and warrants reviewing the catalog selection on future refreshes.

## Verification

Use `python scripts/audit_series.py` and
`python scripts/benchmark_series.py` from the backend environment.
The benchmark compares shared and series-specific weights on the same eight
moods and five natural-language requests. Its emotion score is a heuristic
proxy. Independent human judgments remain unavailable.

## Measured results

Across 13 requests, shared weights scored 0.3740 on mean catalog emotion
evidence and series weights scored 0.3786. Both returned only series.
This small difference uses the same heuristic features as ranking and does
not establish a gain in human relevance.

Adventurous returned Ray Mears Goes Walkabout, The Quest, Alaska Off-Road
Warriors and The Fantastic Journey among its results. Curious returned
Sliders, Cosmos, The Time Tunnel and 12 Monkeys. The motivational request
returned two titles, Strong and Met man en macht.

Stressed still returned titles such as Not Safe for Work and Deadly
Instincts. The soft genre penalty reduces some conflicting matches and
cannot reliably identify tone from metadata. Independent review and richer
series attributes remain necessary.

The rebuilt embedding snapshot encoded 11,587 changed records and reused
13,413 vectors. The database and embedding fingerprint match. The final
backend regression suite passed 169 tests.
