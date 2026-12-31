# CineMood V6 compared with V5

V6 is active in the working backend. On the same 25,451 local titles it returned
eight distinct picks for 98 of 100 benchmark prompts. V5 did so for 86. The most
visible change was that changing the subject of a request changed the results.
The publishing checkout and deployed service were left alone.

## What changed in the recommendations

These are actual first picks or the first three titles in rank order.
The [full comparison](../CineMood/backend/data/v6-comparison.csv) contains every
list. The [JSON export](../CineMood/backend/data/v6-comparison.json) also includes
IDs, validity checks, timings and group summaries. Both files are generated locally.

| Request | V5 | V6 |
| --- | --- | --- |
| Stressed, funny movie about cooking | Family 434, Another Gay Movie, The Way We Are | Crazy Times, Mostly Martha, A Dash of Love |
| Stressed, funny movie about robots | Family 434, Friends, Suck Me Shakespeer | Robots, (UN)Ideal Man, Russian Cyberhospital. Part 1 |
| An action movie that is funny | No matches | The Critique, Ala Vaikunthapurramuloo, Evolution |
| A journey through space | Interstellar alone | Interstellar, Journey to the Far Side of the Sun, Lightyear |
| A funny series about doctors | I Love Lucy, Titus and six more | Out of Practice, Childrens Hospital, Doctor in the House |
| Stressed and sad, asking for a happy ending | If Anything Happens I Love You alone | Friends with Kids, A Stand Worthy of Men, Perfect Strangers |

The last example shows how a requested experience can override a starting mood.
The plots and keywords cannot verify endings, emotional impact or suitability.

## Measurement

Both rankers ran locally from the working tree on the same SQLite snapshot,
MiniLM vectors, V5 viewer model and requests. The catalog contained 20,451
movies and 5,000 series. The catalog fingerprint was
`c92303e0d65f4c1b556411a3dd861bb85377fcfbe861dd100aef415b600dbe75`.
The V5 baseline was recomputed. Four Hindi lists differ from the older V5 export,
which included a movie now covered by the permanent exclusion list.

| Existing 100 prompts | V5 | V6 |
| --- | ---: | ---: |
| Pooled model NDCG@8 | 0.7058 | 0.8384 |
| Returned slots out of 800 | 744 | 792 |
| Lists with eight titles | 86 | 98 |
| Distinct catalog IDs | 412 | 520 |
| Distinct first picks | 60 | 70 |
| Checked filter violations | 0 | 0 |
| Median local engine time | 235 ms | 246 ms |

V6 scored higher on 43 prompts, tied on 39 and scored lower on 18.
The largest loss on this set was the Tamil friendship request. V6 returned
four picks there and four for an emotional film that makes the viewer cry.
The sad group lost four slots overall. The first topic query took 3.21 seconds
including the lazy TF-IDF build. Times are a single local observation per request
with alternating version order, excluding engine construction and the judge.
Other checks ran on the same machine during the comparison.

| Group | Prompts | V5 model NDCG@8 | V6 model NDCG@8 |
| --- | ---: | ---: | ---: |
| Stressed | 25 | 0.7650 | 0.8088 |
| Mixed | 25 | 0.7529 | 0.8417 |
| Happy | 10 | 0.8429 | 0.8765 |
| Sad | 10 | 0.7805 | 0.8317 |
| Romantic | 10 | 0.5938 | 0.8229 |
| Adventurous | 5 | 0.6089 | 0.9017 |
| Curious | 5 | 0.6865 | 0.8351 |
| Bored | 5 | 0.5694 | 0.8397 |
| Nostalgic | 5 | 0.2275 | 0.8761 |

The 100 prompts come from `config/unseen100.csv`. They have been inspected
and used during development. Each version received the prompt and format,
with language, runtime and exclusion annotations reserved for checking.
For every prompt, the local MS MARCO MiniLM cross-encoder scored the union
of returned IDs against the prompt using the first 500 synopsis characters.
Percentile gains are discounted by rank, with zero gain for absent or invalid
slots, and divided by the ideal pooled DCG. Both-empty cases are unjudged.
This score changes with the comparison pool, including the V5 score. It rewards
list completion and textual similarity. Independent viewer satisfaction remains
unmeasured.

### Twenty topic requests and five filter checks

On eight parallel requests for funny movies about different subjects,
the title, synopsis or keywords matched a topic pattern in 7 of 64 V5 slots
and 62 of 64 V6 slots. All 64 V6 picks carried a comedy tag. Distinct first
picks increased from four to eight.

On 12 additional prompts written after the first run, V5 matched 46 of 96
requested slots and V6 matched 85 of 96. V5 filled 95 slots and V6 filled 91.
The volcano documentary request returned only three V6 results. The lawyer
series request also lost model score. Patterns are defined in the comparison
script independently of the subject extractor. These approximate text checks
can miss synonyms or count an incidental mention.

The five extra probes covered action plus humor, comedy exclusion, violence
exclusion for series, a short Hindi comedy, and an Interstellar reference.
No checked violations occurred across the 125 prompts. Both versions withheld
all series for the violence exclusion because all 5,000 lack keyword metadata.
V6 keeps this restriction and warns when missing metadata prevents matches.

## Ranking design

1. Parse the viewer's current mood, requested experience, situation, company,
   language, format, runtime, genres, exclusions and subject separately. An explicit
   tone control wins. The API exposes the extracted phrase as `subject` in the
   intent and parsed preferences. Phrase detection is rule-based. Reference
   and surprise requests bypass topic extraction.
2. Apply hard filters before ranking. When an exact tone phrase is absent, V6
   can use emotional catalog attributes or MiniLM prototype support. The existing
   gentle-content conflict checks still apply. The best requested tone can
   qualify a candidate. No verified emotional classification is implied.
3. Reuse the pinned MiniLM catalog vectors. Combine the contextual score with
   a separate subject vector and a bounded-memory BM25 pass over catalog text.
   A strong subject match can pass
   the generic semantic threshold. With both signals, subject cosine receives
   36%, lexical similarity scaled by 0.28 and capped at one receives 24%,
   and the earlier score receives 40%. Unavailable sparse evidence returns its
   weight to the earlier score. A subject encoder failure can use TF-IDF alone.
   Humor requests penalize unsupported humor unless the viewer excludes comedy.
4. For a single supported viewing goal, apply an optional bounded linear
   adjustment before subject blending. Train offline on differences between
   frozen vectors of differently graded titles from the existing reviewed
   relevance file. Four deterministic folds withhold titles within each goal.
   Activate only goals with at least 25 tested pairs and more than half ordered
   correctly. The selected groups were bored (19/36), curious (31/39) and
   stressed (20/34). The adjustment is capped at 0.045. These small samples
   are model selection diagnostics. The benchmark compares the combined changes
   and cannot isolate the effect of this signal. More independent labels are needed.
5. Retain V5 feedback, title deduplication and MMR. For ordinary requests
   the allowed relevance drop grows from 0.12 to the observed spread through the
   requested list length, capped at 0.23 or 0.31 for a subject. A weak pool can
   still produce a short list. Thresholds and weights live in
   `config/recommendation.json`.

## Reproduce locally

Run in `CineMood/backend` with the existing catalog, embeddings and local
MiniLM and cross-encoder files installed. No network or model download is
needed. The optional ranker is published atomically to ignored
`data/v6-ranker.json`. Missing, incompatible or stale models give a warning
and leave the other V6 signals active. Retrain after updating the catalog,
embeddings, training settings or review grades and restart the API.

```powershell
.\.venv\Scripts\python.exe -m scripts.train_v6
.\.venv\Scripts\python.exe -m scripts.compare_v6
.\.venv\Scripts\python.exe scripts/test_recommendations.py --query "I'm stressed and want a funny movie about cooking"
.\.venv\Scripts\python.exe scripts/benchmark_engine.py --output data/v6-performance.json
.\.venv\Scripts\python.exe -m pytest -q
```

The API and CLI read `active_version` from the recommendation config. Set it
to 5 and restart to restore V5. Both comparison versions are selected explicitly.
