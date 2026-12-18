# Recommendation engine v2

## Pipeline

The existing API applies language, media type, runtime, genre, exclusion,
availability and history constraints before scoring. The SQLite catalog and
normalized MiniLM vectors remain unchanged.

Stage one scores eligible titles using semantic cosine, emotional prototype
similarity and catalog evidence, situation and genre matches, and Bayesian
rating. It deduplicates titles before retaining up to 150 candidates. Explicit
themes are screened using available metadata and the expanded query contributes
to semantic matching. Missing theme evidence cannot certify content suitability.

Stage two optionally scores the top 20, 30 or 50 candidates with the local
MS MARCO MiniLM cross-encoder on CPU. Its logits pass through a sigmoid for
bounded scoring. This transformation does not calibrate relevance probabilities.
The initial weights are contextual 0.30, mood 0.30, semantic 0.20,
situation/genre 0.15 and quality 0.05. Available components are renormalized.
Explicit genre matches are hard filters and contribute once to context.
The selected configuration uses the semantic hybrid without cross-encoding.
The existing semantic engine supplies the fallback when the optional model fails.

The configuration in `backend/config/recommendation.json` controls shortlist
sizes, weights, minimum semantic and mood evidence and maximum relevance drop
during diversification. Cosine thresholds apply in semantic mode. The lexical
fallback uses its own scores without applying the cosine threshold. Results
may contain fewer than eight titles. Normalized titles are deduplicated and
MMR penalizes approximate franchise repetition.

Explanations use matched catalog genres, language, duration, heuristic emotion
and situation evidence. They do not assert unverified plot details or suitability.

## CPU experiment

Run from `backend` with the project environment.

```powershell
.\.venv\Scripts\python.exe -m scripts.setup_reranker
.\.venv\Scripts\python.exe -m scripts.benchmark_v2
.\.venv\Scripts\python.exe -m pytest -q
```

The setup downloads public model artifacts into ignored local storage. Runtime
downloads are disabled. Set `v2.cross_encoder` to true to opt in after setup.
The benchmark compares the original hybrid, semantic hybrid and three
cross-encoder shortlist sizes using one authored development query per category.
The output is `backend/evaluation/v2-benchmark.json`. RSS is process memory
after each method and includes previously loaded models. Timings are single
sequential observations on the local machine and include initialization when
it occurs within a request.

The benchmark measures metadata-based emotion agreement, constraint satisfaction,
genre diversity, returned count and latency. Independent human relevance labels
are unavailable. The proxy shares features with the ranker and cannot establish
real-world relevance. The cross-encoder was trained for passage retrieval, which
may differ from emotional entertainment discovery. Review blinded human judgments
before adopting it for production. See [human review](../backend/evaluation/HUMAN_REVIEW.md).

### Measured comparison

The final local run used 23 authored development queries per method.

| Method | Mean seconds | p95 seconds | RSS MiB | Emotion proxy | Diversity |
|---|---:|---:|---:|---:|---:|
| Existing | 0.458 | 0.852 | 452 | 0.329 | 0.649 |
| Semantic hybrid | 0.483 | 0.819 | 452 | 0.371 | 0.651 |
| Cross 20 | 1.433 | 2.115 | 700 | 0.316 | 0.663 |
| Cross 30 | 1.788 | 2.618 | 703 | 0.317 | 0.633 |
| Cross 50 | 2.883 | 3.903 | 705 | 0.313 | 0.598 |

All methods achieved 1.000 constraint satisfaction on nonempty results.
The semantic hybrid returned 7.30 titles per request on average. The existing
method returned 8.00. The cross variants returned 6.17, 6.30 and 6.39.
The semantic hybrid was selected for its higher measured emotion proxy and
lower CPU cost. These measurements provide preliminary evidence only.
