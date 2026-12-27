# CineMood recommendation engine v3

## How a recommendation is made

The API defaults to `active_version: 3` in `config/recommendation.json`. Set that value to 2 and restart to use the previous ranking path. The response reports `ranking_version` separately from retrieval `mode` (semantic or TF-IDF). To inspect scores use `scripts/test_recommendations.py --query "I want an adventurous treasure hunting movie."` from the backend directory. The selected API configuration applies to this CLI. Direct experimental Engine construction retains its version 2 default.

1. Resolve UI controls and free text. Keep the format in phrases like “movie like …” and recognize exam context. Selected moods and explicit desired tones can differ. V3 expands the eight moods with viewing context and gives specific positive topics such as treasure hunting, exploration and time travel their own query and plot evidence.
2. Apply the existing hard constraints before ranking. These include media, original language, runtime, genre preferences and exclusions, supported theme exclusions, availability, history and reference exclusions. The release UI also keeps selected-title discovery, liked genres, hidden gems and saved feedback. Unknown runtimes fail a duration cap. Family suitability remains unknown.
3. Retrieve from a single local pool. It includes Kaggle movies and TVMaze series. Blend the query with unambiguous reference vectors.
4. The working app keeps its existing minimum synopsis support for requested tones. The publishing checkout originally used soft preferences. It blends supported synopsis cues at 45% within mood, preserving its gentle and emotional safeguards. Applying strict admission to that checkout in a trial cut its 22-case result count from 174 to 135. Keeping separate admission behavior avoids silently replacing either app's existing policy. A small in-memory index caches possible text matches by row and tone. Exact context, negation, exclusions and conflicts are checked for each request.
5. Score the surviving candidates, deduplicate normalized titles, then diversify using the existing relevance window, genre and franchise penalties and maximal marginal relevance. Surprise remains seeded. Relevance scores represent ranking utilities. Neither emotion labels nor genre cues certify the content.

## Experimental weights

| Component | Weight | Signal |
|---|---:|---|
| Mood | 30% | Contextual synopsis evidence, emotion attributes and prototype similarity |
| Semantic | 25% | Clipped cosine similarity to query and reference vectors |
| Reviewed relevance | 15% | Existing 0–3 CSV grade divided by three |
| Genre and theme | 15% | Explicit or mood-related genre overlap, supported context, topic |
| Quality | 10% | Bayesian audience rating divided by ten |
| Popularity | 5% | Log popularity divided by its format's 95th percentile, capped at one |

Audience priors use the mean of available ratings within each media type. With known votes, the rating gets a share of votes divided by votes plus prior strength. The remainder goes to the prior. Strength is 25 votes for movies and 10 for series. Unknown sample sizes use a configurable 0.4 share with no invented vote count. Missing popularity is omitted. Missing components give their weight to the available mood and semantic evidence first. A pure filter or surprise request with no relevance evidence may rely on available quality and popularity. The debug payload shows effective weights and penalties.

The 337 supplied CSV-derived review entries are preserved in `config/reviewed_relevance.json`. The index accepts only unambiguous normalized title, format and release year matches. A grade never forces a position. Reviews are disabled for specific supported topics, references, surprise and hidden gems, and when `use_reviewed_picks` is false. The publishing checkout also has its original feedback and genre bonus. None of these can restore a candidate removed by a hard filter.

## Reproduce the evaluation

Run with the notebook dependency group installed for psutil. Use a fresh process for each version, the same local data and the same pinned encoder.

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/evaluate_v3.py --version 2 --output data/eval-v2.json
& $py scripts/evaluate_v3.py --version 3 --output data/eval-v3-final.json
& $py scripts/benchmark_engine.py
```

Use `--labels path/to/grades.csv` for independent judgments with columns `case,id,score`, one 0–3 grade per case and composite ID. Use a pooled, blinded set covering both methods. Precision@8 counts grades of 2 or 3. NDCG@8 uses exponential gain, log base two discount and the best eight grades in the pool. The script omits these metrics for incomplete or unjudged top eights and leaves NDCG undefined for zero ideal gain. The existing human-rating exports contain no completed ratings. Tone probes and CSV grades used by the ranker are unsuitable as independent test labels.

## Local results on December 24, 2026

Both checkouts used the same pre-import 25,454-title database and matching vectors. All 22 requests per version used semantic retrieval through FastAPI TestClient. The evaluation isolates local ranking changes. No live TMDB records were added. The v2 comparison uses the shared parser fixes and the respective checkout's v2 ranking. Results cannot establish any effect from an expanded catalog.

The genre proxy measures intersection with a predeclared set of genres per mood or prompt. It overlaps ranking features. Constraint checks count returned items meeting the requested format, original language, explicit genre and reference exclusions where applicable. An adventurous tone is distinct from a hard adventure genre. Poster coverage counts usable paths, without testing CDN response. Duplicate rate uses normalized names within each response. Catalog coverage counts distinct IDs across all 22 cases divided by catalog size.

| Measure | Working v2 | Working v3 | Publishing v2 | Publishing v3 |
|---|---:|---:|---:|---:|
| Returned of 176 | 129 | 147 | 174 | 168 |
| Empty requests | 2 | 1 | 0 | 0 |
| Distinct IDs | 111 | 118 | 135 | 151 |
| Catalog coverage | 0.436% | 0.464% | 0.530% | 0.593% |
| Constraint satisfaction | 100.0% | 100.0% | 100.0% | 100.0% |
| Duplicate rate | 0.0% | 0.0% | 0.0% | 0.0% |
| Poster paths | 97.7% | 99.3% | 98.9% | 99.4% |
| Genre proxy | 92.2% | 99.3% | 85.1% | 98.2% |
| Treasure mentions of 8 | 2 | 8 | 1 | 8 |
| Initialization in seconds | 4.21 | 8.40 | 3.81 | 4.98 |
| Mean API seconds | 1.238 | 1.212 | 0.361 | 1.036 |
| p95 API seconds | 3.946 | 2.863 | 0.933 | 2.417 |
| Final RSS in MiB | 448.6 | 451.2 | 471.9 | 471.2 |

### Returned titles per case

| Case | Working v2 | Working v3 | Publishing v2 | Publishing v3 |
|---|---:|---:|---:|---:|
| happy-movie | 1 | 4 | 8 | 6 |
| happy-series | 0 | 6 | 8 | 8 |
| sad-movie | 3 | 8 | 8 | 6 |
| sad-series | 1 | 8 | 8 | 8 |
| romantic-movie | 8 | 8 | 8 | 8 |
| romantic-series | 8 | 8 | 8 | 8 |
| stressed-movie | 8 | 8 | 8 | 8 |
| stressed-series | 2 | 2 | 8 | 8 |
| bored-movie | 8 | 8 | 8 | 8 |
| bored-series | 8 | 8 | 8 | 8 |
| adventurous-movie | 8 | 8 | 8 | 8 |
| adventurous-series | 8 | 8 | 8 | 8 |
| nostalgic-movie | 8 | 8 | 8 | 8 |
| nostalgic-series | 2 | 2 | 8 | 8 |
| curious-movie | 8 | 8 | 8 | 7 |
| curious-series | 8 | 5 | 8 | 8 |
| treasure | 8 | 8 | 8 | 8 |
| hindi | 0 | 0 | 8 | 5 |
| reference | 8 | 8 | 8 | 8 |
| exams | 8 | 8 | 8 | 8 |
| puzzle | 8 | 8 | 6 | 8 |
| gujarati | 8 | 8 | 8 | 8 |

Treasure mentions count the word stem in the synopsis or keywords. This is an inspection of the requested topic, not an accuracy score. The six example rows cover treasure hunting, happy and comforting Hindi TV, romance like 96, stress after college exams, mind-bending science fiction and Gujarati comedy. The working app found no Hindi title with enough comfort evidence and reduced curious TV from eight picks to five. The publishing app returned five Hindi results using softer matching and took longer on average than its v2 path. Check their suitability manually before release.

Each run used one sequential request per case, with engine initialization measured separately. Timings include lazy caches, local CPU contention and response serialization. No internet is required for this benchmark. Process resident memory after the run differs from peak memory. A separate publishing profile sampled 507.9 MiB peak RSS on the existing catalog. A 512 MiB budget leaves too little headroom for concurrent requests or expansion. Reprofile after catalog or model changes, reserve more memory as needed, and load-test before deploying. No accuracy, throughput or hosted latency claim follows from these observations.

## Movie feedback

In semantic v3, the client sends up to 20 distinct movie IDs per feedback category. The working client uses session feedback and the publishing client uses its existing saved choices. Each request builds a fresh Rocchio profile from existing MiniLM embeddings. Subtract the mean movie vector and normalize before comparing movies. Divide each group sum by its count plus two to reduce the influence of sparse feedback. Subtract 0.6 times the negative group from the positive group. The score change is capped at 0.10 in either direction before diversity selection. See the feedback settings in `config/recommendation.json`.

Hard filters still apply. Rejected movies are excluded. The adjustment skips liked seeds, series, surprise picks, reference-title requests and fallback ranking. No model retraining or server-side viewer history is required.

Run `python -m scripts.evaluate_feedback` from the backend with matching local artifacts. For each mood, hold out one higher and one lower editorial grade and use the remaining grades to predict which movie the feedback signal prefers. Ties count half. The uncentered experiment agreed on 65.1% of 301 comparisons and the centered version on 67.1%. Centered agreement was 35.4% for happy, 77.1% for sad, 72.2% for romantic, 73.3% for stressed, 56.8% for bored, 81.8% for adventurous, 100% for nostalgic and 64.3% for curious. Happy, bored and curious declined with centering. The 11 adventure pairs share a single negative example.

These overlapping comparisons informed tuning. They measure the feedback signal alone. To assess the full ranking, collect independent viewer judgments for the same queries with and without feedback and compare NDCG@8, coverage and repeated picks.

## Updated feedback model

The current semantic ranker fits kernel ridge regression per request on explicit choices. The kernel adds centered embedding cosine similarity and half the normalized genre overlap. The regularizer is two and dislike targets are −0.6. The adjustment is limited to ±0.10. The publishing version blends the new signal with the earlier centroid model. Both browsers retain movie feedback and report good fits among rated movies for the current mood. See [the latest evaluation](progress.md#movie-personalization-and-mood-evaluation).
