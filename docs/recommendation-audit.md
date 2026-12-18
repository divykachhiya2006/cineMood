# CineMood recommendation-engine audit

Audit date: 2026-12-17. This audit uses the prepared SQLite catalog and the
published semantic artifact. The public API currently caps a response at eight
titles, so the diagnostic inspected the top eight for every mood and media
scope rather than fabricating a top-ten response.

## Recommendation flow

The frontend sends a typed request to `POST /api/v1/recommendations`. The route
normalizes the request into `RecommendationRequest`, then the engine calls
`parse_intent` to resolve explicit controls, mood defaults, language, genres,
runtime, companion and references. Candidate filtering enforces media type,
language, runtime, exclusions, displayed IDs and reference-title exclusions
before scoring.

For semantic mode, the engine encodes the resolved query and averages optional
reference vectors. It scores eligible rows with semantic, emotional, situation,
genre and Bayesian-quality components, omitting unavailable components. It then
deduplicates normalized titles and applies bounded maximal marginal relevance
before building the API response and explanation. If the artifact is stale or
the encoder fails, the engine reports a warning and uses the local TF-IDF
fallback.

## Catalog measurements

The live database contains 25,000 rows: 20,000 movies and 5,000 series. Movie
and series source IDs overlap 754 times, but every database key and embedding
identifier is composite (`movie:<id>` or `series:<id>`), so these overlaps do
not collide.

| Measurement | Movies | Series |
|---|---:|---:|
| Missing overview | 0 | 0 |
| Missing keywords | 985 | 5,000 |
| Missing genres | 99 | 428 |
| Missing source rating | 1,575 | 5,000 |
| Duplicate source IDs within media type | 0 | 0 |

The series source is TVMaze. Its acquisition adapter intentionally maps the
public show index, which provides summaries and genres but no keyword field or
vote count. Consequently, all series have no Bayesian quality component. This
is a data-source limitation, not a SQLite join or ranking crash.

The most common genres are drama, comedy, romance, action and thriller for
movies, and drama, comedy, action, crime and adventure for series. Series
emotional evidence is sparse: mean adventurous evidence is 0.0705, exciting
0.0898, feel-good 0.0040, comforting 0.0051 and nostalgic 0.0044.

## Embedding verification

- Matrix shape: 25,000 × 384, float32.
- Row norms: 0.99999994 to 1.0.
- Model: `sentence-transformers/all-MiniLM-L6-v2`.
- Revision: `1110a243fdf4706b3f48f1d95db1a4f5529b4d41`.
- Feature schema: `semantic_text-v1`.
- Dataset fingerprint: matches the SQLite catalog.
- Identifier count: 25,000, with no duplicate composite identifiers.
- Movie/series numeric ID overlaps are safe because composite keys are used.

No stale artifact or active fallback mode was observed during the audit. The
semantic API reported `mode=semantic` for the diagnostic requests.

## Measured recommendation examples

The diagnostic covered Happy, Sad, Romantic, Stressed, Bored, Adventurous,
Nostalgic and Curious separately for movie, series and both-media requests.
Representative outputs are below. Component values are the engine's ranking
utilities, not probabilities.

### Adventurous

| Scope | Title | Genres | Semantic | Mood | Quality | Final |
|---|---|---|---:|---:|---:|---:|
| Movie | The Abominable Snowman | adventure, horror | 0.285 | 1.000 | 0.612 | 0.587 |
| Movie | The Hobbit: An Unexpected Journey | adventure, fantasy, action | 0.237 | 1.000 | 0.734 | 0.580 |
| Series | Alaska Off-Road Warriors | adventure, sports | 0.246 | 1.000 | — | 0.560 |
| Series | Ray Mears Goes Walkabout | adventure, nature, travel | 0.300 | 0.890 | — | 0.546 |

The adventurous results are genre-consistent, but a horror-adventure title can
rank above a stronger adventure match because the query has no explicit genre
constraint and semantic similarity is only one component.

### Series quality problem

For Happy, the top series included `Selector Infected Wixoss` (drama, anime,
fantasy), `Guy's Big Bite` (food) and `My 600-Lb. Life` (medical). Their mood
utilities were only 0.220, quality was unavailable, and final scores were
0.230, 0.182 and 0.213 respectively. For Curious, `Lykke` had no genres and
ranked at 0.319, while `Masters of Illusion` ranked at 0.306. These are direct
examples of sparse series metadata allowing weak semantic matches into the top
set.

## Root-cause findings

1. **Series metadata is the dominant quality limitation.** Keywords and ratings
   are absent for every TVMaze row. The engine correctly omits missing quality
   rather than inventing it, but that leaves series ranking dependent on weak
   semantic text and sparse heuristic emotions.
2. **Mood-only queries are intentionally broad.** Adventurous resolves to the
   single desired emotion `adventurous` and semantic query `adventurous`; it does
   not silently force the adventure genre. This is valid behavior, but it is
   weaker than a calibrated mood-to-genre expansion for users who expect a
   conventional adventure catalog.
3. **Both-media requests are not media-balanced.** They rank one shared pool,
   so movies commonly occupy the first page because they have ratings and richer
   metadata. This is a ranking policy limitation, not an ID or filter defect.
4. **Diversification is not the primary cause.** MMR operates after scoring and
   only changes selection among the top candidate pool. The poor series examples
   already have weak pre-MMR scores.
5. **Filtering and normalization are functioning.** Media, language, runtime,
   genre exclusions, displayed IDs and reference exclusions are applied before
   ranking. Composite identifiers prevent cross-media collisions.
6. **The suspected character-iteration bug was disproven.** The active
   `config/emotions.json` stores emotion terms as lists, and the feature builder
   iterates those lists correctly.

## Safe improvement plan

No ranking-code defect was confirmed that could be fixed without changing
recommendation policy. The highest-value improvements are therefore data and
evaluation work rather than an unverified weight change:

- Add a licensed series source or enrichment snapshot containing ratings,
  keywords and richer genre metadata. Do this offline and preserve TVMaze
  attribution; never add request-time scraping.
- Create human relevance labels for each mood and media type, then tune the
  active weights and MMR against nDCG/precision by media type.
- Evaluate a documented mood-to-genre expansion, especially adventurous,
  curious and nostalgic, behind an offline experiment before changing defaults.
- Calibrate or separate movie and series score distributions so both-media
  results do not implicitly favor movies due to missing series quality data.

These changes require new data or validated labels. They were not applied in
this audit because doing so without evidence would fabricate quality gains.

## Verification commands

```powershell
cd backend
.\.venv\Scripts\python.exe scripts/audit_recommendations.py
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe scripts/final_smoke.py
```

The audit utility records catalog statistics, artifact compatibility and the
top results with semantic, mood, situation, genre, quality and final scores.
