# Hybrid recommendation engine

CineMood ranks the prepared SQLite catalog locally. It does not call recommendation
APIs, download data during requests, or substitute frontend preview fixtures. The
current catalog contains 20,000 movies and 5,000 TVMaze series. The series
metadata is available locally; inference makes no TVMaze requests.

## Run in PowerShell

From `backend/`, with the project virtual environment installed:

```powershell
# Once per model revision; subsequent runs validate and reuse local files.
.\.venv\Scripts\python.exe scripts/setup_nlp_model.py
# Offline build; subsequent runs encode only added or changed semantic text.
.\.venv\Scripts\python.exe scripts/build_embeddings.py --batch-size 32 --threads 6
# Interactive inspection with full component scores:
.\.venv\Scripts\python.exe scripts/test_recommendations.py
.\.venv\Scripts\python.exe scripts/test_recommendations.py --query "Something like Interstellar"
.\.venv\Scripts\python.exe scripts/test_recommendations.py --tfidf --query "Hindi comedy under 100 minutes"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
# Benchmark uses psutil, installed by the existing notebook dependency group:
uv sync --locked --group notebook
.\.venv\Scripts\python.exe scripts/benchmark_engine.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

The interactive CLI accepts `/more` to exclude up to 500 recently displayed titles,
`/reset` to clear history, and `quit`. Its history is local to that CLI session.
For the HTTP interface, send `POST http://127.0.0.1:8000/api/v1/recommendations`:

```json
{
  "text": "I am sad and want to laugh",
  "controls": {"original_language": "hi", "maximum_runtime": 120},
  "displayed": [],
  "surprise": false,
  "seed": 42,
  "limit": 8
}
```

Controls follow [the NLP contract](nlp-engine.md). `available_ids`, when supplied,
is an explicit allowlist of `movie:<source_id>` or `series:<source_id>` keys; an
empty list allows nothing. It does not assert streaming-provider availability.
`include_references` permits returning reference titles, otherwise excluded.
Responses include `mode` (`semantic` or `tfidf`), resolved `intent`, candidate
counts, rejection counts, warnings and up to eight `results`. Each result includes
real catalog metadata, an explanation and `debug` component scores. Scores are
ranking utilities, never calibrated probabilities. Series `runtime` means episode
runtime, not total series duration. A missing catalog produces HTTP 503.

## Embedding artifacts

`app/recommender/artifacts.py` reads titles and features in stable composite-key
order. The model is `sentence-transformers/all-MiniLM-L6-v2`, pinned to revision
`1110a243fdf4706b3f48f1d95db1a4f5529b4d41`. This host runs the official ONNX graph
using CPUExecutionProvider because Windows blocked the earlier scikit-learn DLL
import. The existing encoder applies the matching tokenizer, a 256-token limit,
masked mean pooling and L2 normalization. It is shared with NLP within the API
process, with locked initialization/inference. There are no request-time downloads.

Each published snapshot contains `vectors.npy` (N by 384, float32, approximately
36.6 MiB for 25,000 rows) and `manifest.json`. The manifest records model/revision,
feature schema, ordered content IDs, per-text hashes, full catalog fingerprint,
generation time, array checksum and encoded/reused counts. Readers validate
checksum, dtype, shape, finite values, normalization, identity order, schema and
catalog fingerprint. A stale or unavailable artifact selects TF-IDF with a warning.
An already-loaded engine detects a changed database timestamp and asks for restart.
Restart the API after rebuilding the catalog or publishing new embeddings.

Compatible old vectors are reused by composite key and semantic-text hash, even
if rows change order. Changed text is encoded in bounded CPU batches. Non-text
metadata changes update the catalog fingerprint without needless re-encoding.
A staging snapshot is published by atomically replacing `current.json`; failures
leave the previous pointer intact. Interrupted initial builds must be rerun;
completed batch checkpoints are validated and reused on rerun. The checkpoint
key includes model revision, schema, ordered IDs and text hashes; changing batch
size can reduce checkpoint reuse. The default is two inference threads; this
host's offline build uses six after a local batch timing comparison. Old snapshots remain on disk for
recovery and may be removed manually when no process uses them. Run one builder
at a time. Generated data, weights and embeddings are excluded from Git.

## Constraints and query construction

Filtering precedes scoring. Media type, original language, maximum runtime,
preferred/excluded genres, supported excluded themes, explicit availability,
displayed IDs and reference exclusions are enforced without silent relaxation.
Unknown durations fail duration constraints; unknown genres fail exclusion
screening. Excluded themes require both overview and keywords, reject known
matching terms, and return an honest warning that unmentioned themes remain
unknown. This is metadata screening, not a content certification. Family age
suitability remains unknown, even for non-adult titles.

The NLP layer resolves UI controls before explicit text, inferred emotions and
default mood mappings. Desired experience, rather than current mood alone, drives
the query. Known references require a unique normalized exact catalog title match;
ambiguous or absent references produce a warning. With reference embeddings e_i
and optional query embedding q, the retrieval vector is the L2-normalized mean
of q and e_i. TF-IDF uses the equivalent normalized sum in its sparse vocabulary.
Exact reference titles are excluded by default. No external title lookup occurs.

## Scoring mathematics

Weights live in `backend/config/recommendation.json`:

| Component | Initial weight | Range and source |
| --- | ---: | --- |
| Semantic | 0.35 | max(0, cosine), at most 1 |
| Mood | 0.25 | Mean requested emotional attributes, each 0–1 |
| Situation | 0.20 | Mean supported requested situation attributes, each 0–1 |
| Genre | 0.10 | Fraction of requested genres matched |
| Quality | 0.10 | Bayesian weighted rating divided by 10, clipped to 0–1 |

For available components A, score = sum(w_k * component_k) / sum(w_k), k in A.
Missing preferences do not contribute artificial zeros. Missing quality omits its
weight. Emotion and situation scores are heuristics from the preparation pipeline,
not learned emotion labels or verified metadata. Situation features are derived
from emotional attributes; situations sharing requested emotion labels are omitted
to avoid directly counting the same derived values twice. Semantic and heuristic
signals can still correlate, so the initial weights need empirical evaluation.

Requests for relaxing, comforting or feel-good content subtract
0.12 * max(dark, intense), unless explicit action/horror/thriller genres override
that default assumption. Exclusions are filters rather than small score penalties.
Quality uses the previously prepared Bayesian rating, not raw popularity.

Without embeddings, `lexical.py` uses sparse TF-IDF with tf=1+log(count),
idf=log((N+1)/(df+1))+1, stopword removal and L2-normalized cosine similarity.
Its NumPy/postings implementation avoids the host's blocked scikit-learn import.
The lexical index is constructed once per engine, never a replacement dataset.
A query-encoder failure also switches retrieval to TF-IDF and reports the change.

## Diversity and discovery

The best-scoring representative of each normalized title enters a candidate pool
of at most 400 titles. Displayed titles are excluded across duplicate IDs too.
Greedy maximal marginal relevance chooses the next title using:

`0.78 * score - 0.22 * redundancy`

Redundancy is maximum content cosine to a selected item plus 0.06 times maximum
genre Jaccard overlap and a 0.16 franchise-name repetition penalty. Franchise
names are approximate (colon prefixes and trailing sequel numbers), so this is
not authoritative collection metadata. Pool truncation trades global MMR
optimality for bounded CPU latency. Debug records retain component weights,
negative penalties, relevance score and each chosen MMR value.

Surprise mode keeps the best 1,000 eligible scored candidates. Its featured pick
comes from within 0.10 relevance of the highest-scoring candidate and prefers
credible rating evidence when present: for movies, at least 100 known votes and
a Bayesian weighted rating of at least 6.8; for series, a source rating of at
least 7.5 because TVMaze does not supply vote counts. When no nearby candidate
meets that rule, the highest-relevance candidate is used. The remaining picks
blend 0.95 relevance with 0.05 seeded exploration before deduplication and MMR.
These configurable thresholds are product heuristics, not validated measures of
quality or popularity. The mode is reproducible for a fixed catalog/request/seed,
keeps hard constraints, and draws only from the eligible scored pool. Change the
seed or send displayed IDs for fresh discovery. Vote count serves as confidence
for the featured movie; it is not a direct popularity ranking.

Explanations use actual matched genres/language and explicitly qualified heuristic
emotion evidence. They do not invent plots, certifications, availability or
emotional guarantees. Insufficient results report limiting filters and suggest
optional changes; callers must choose whether to change those constraints.

## Evaluation and limits

Unit tests exercise ranking, filtering, negatives, missing metadata, empty results,
references, repeat avoidance, diversity, seed reproducibility, semantic query
failure, artifact integrity, incremental reuse and failed publication. Synthetic
fixtures are test-only. The CLI and benchmark use the actual SQLite catalog.

`recommendation-benchmark.json` records six real requests per mode, initialization
time, per-query wall/CPU latency, traced Python peak initialization allocation and
process resident memory. Tracing is disabled before timing requests. Tracemalloc
excludes some native allocations; RSS includes shared model caches.
These are local single-process observations, not throughput or percentile claims.
The forced lexical benchmark changes retrieval only; the NLP encoder can remain
available. CPU contention affects latency; tracing affects initialization times.
Human relevance judgments, regional-language quality evaluation, and tuning MMR/weights
remain separate work. No accuracy claim follows merely
from passing deterministic tests.

### Recorded local run, December 17, 2026

The full artifact has 20,000 normalized float32 rows and 384 dimensions. An
unchanged rebuild reused all rows and encoded zero. All 105 backend tests pass.
The live semantic API enforced language, genre, runtime and displayed-history
constraints. The CLI resolved Lightyear from the actual catalog and excluded
the reference title. Interstellar was absent, so its benchmark request used
text similarity and returned an explicit unresolved-reference warning.

| Mode | Mean request wall time | Observed range | Process RSS after queries |
| --- | ---: | ---: | ---: |
| MiniLM semantic | 0.414 s | 0.140–0.659 s | 375.2 MiB |
| TF-IDF | 0.481 s | 0.099–0.922 s | 536.2 MiB |

Six requests were measured per mode, each returning eight results. See the
[machine-readable benchmark](recommendation-benchmark.json) for individual
timings, CPU time, catalog fingerprint, IDs and environment details. RSS values
are observations after queries, not peak native memory or isolated-mode totals.
