# CineMood recommendation evaluation

This audit evaluates automated behavior on a frozen catalog of 20,000 movies and
5,000 series. No independent human relevance scores were available. The reported
metadata agreement measures must not be interpreted as recommendation accuracy.

## Experiment design

The versioned evaluation/queries.json contains 92 authored queries across all
23 requested scenario categories. Three queries per category form development
(69 queries), and one forms holdout (23). Each records expected constraints and
emotional characteristics. Empty emotional expectations deliberately leave the
desired tone unspecified. These are authored expectations, not collected feedback.
Related scenarios occur across splits, so this is within-category generalization,
not evidence of performance on independent real-world traffic.

All five methods use the same catalog, intent parser, hard filters, reference
resolution, normalized-title deduplication, K=8 and deterministic ID tie breaking.

- Popularity ranks by vote count. The normalized catalog has no popularity field.
  Series lack votes and therefore receive zero. This is a limited popularity proxy.
- Genre counts preferred-genre matches. With no genre preference, ties produce
  a weak baseline. Preferred genres are also applied as common candidate filters.
- TF-IDF ranks lexical similarity using the existing sparse catalog index.
- Embedding ranks validated MiniLM sentence-vector similarity.
- Hybrid uses semantic, emotion, situation, genre and Bayesian quality components
  plus MMR diversity. Baselines disable MMR with lambda=1.

A separate original-hybrid row uses the original scoring configuration. Within
the final experiment it uses the same corrected parser as the selected hybrid.
The initial experiment in evaluation/results predates the parser fixes.
The authoritative final experiment is evaluation/final. Do not mix their timings.

## Development selection and metrics

The predefined grid compares original weights, negative penalty 0.24, and a
semantic-heavy configuration with weights 0.45/0.25/0.15/0.10/0.05, negative penalty
0.24 and MMR lambda 0.85. Development selection maximizes mean emotion agreement
minus 0.25 dark/intense proxy plus 0.1 genre diversity minus franchise repeat rate.
Only emotionally specified development queries with results contribute. Fill
rate is reported separately. This objective shares heuristic metadata with the
ranker and is not independent relevance validation. Holdout does not enter tuning.

- Constraint rate is the per-list fraction satisfying independently specified
  metadata requirements, then averaged over nonempty queries. Empty lists are
  undefined, not perfect successes. Fill rate is returned count divided by eight.
  UI controls take precedence, and genre conflicts resolve toward exclusions.
- Preference matching is the fraction of returned titles whose scores reach 0.5
  for every requested heuristic emotion. Emotion agreement averages those scores.
  Neither metric is human relevance. The threshold is a diagnostic convention.
- Duplicate rate counts repeated normalized title strings within a list.
- Genre diversity averages pairwise Jaccard distance, excluding unknown genres.
- Franchise repeat rate uses approximate title prefixes, not collection metadata.
- Coverage is distinct returned IDs divided by all 25,000 catalog IDs.
- Latency times the complete request once per query/method after initialization.
  The saved summary also reports an empirical p95 across these scenario timings.
  This is not a production load-test percentile.
- Memory is observed process RSS with both engines resident. It includes shared
  models and cannot be interpreted as isolated per-algorithm memory or peak usage.

Common hybrid component computation remains in baseline request timing.
The baseline path skips MMR pairwise calculations when diversity weight is zero.
Fixed method order, caches, CPU contention and one repetition limit performance
comparisons. The initial and final development runs briefly overlapped. Final
timed comparisons occur after the initial run completed.

## Investigations and changes

Runtime filtering now rejects zero and negative durations under a cap, along with
unknown durations. Regression cases cover these conditions. No such movie runtime
was present in the live snapshot, so no catalog ranking gain is attributed to it.
Series caps apply to episode duration.

Development inspection found missing breakup and exam-completion situation
variants. General phrase patterns now recognize these variants without title
exceptions. Reference parsing now separates all supported language qualifiers
from the reference title, including Gujarati, Tamil, Korean and Japanese.
Tests verify these fixes.

Genre exclusions and language constraints already execute before scoring. They
remain hard constraints, with no silent language fallback. Regional catalog
scarcity can reduce fill. The controlled experiment does not establish free-text
parsing accuracy because many constraints are explicitly supplied as controls.

Comfort-seeking queries still rely on dark/intense heuristic penalties. Emotional
tone is not independently labeled, so this audit cannot guarantee absence of
depressing suggestions. The stronger penalty was evaluated on development rather
than deployed by assumption.

Raw popularity does not directly score hybrid results. Bayesian ratings and the
catalog's selection process can still introduce popularity bias. The lower-quality
weight trial tests this tradeoff, but causal popularity bias is not established.

Existing MMR and approximate franchise penalties reduce redundancy. There is no
authoritative franchise metadata, and no blanket claim of franchise uniqueness.
Reference resolution remains exact and conservative, with warnings for missing
or ambiguous titles. Missing titles and aliases are unresolved limitations.

Semantic relevance, nuanced college situations, ambiguous requests and emotional
appropriateness still require human judgments. No global relevance improvement
is claimed from proxy scores alone.

## Human evaluation

The shuffled human_ratings.csv pools unique query/title pairs across methods,
hides method and rank, and leaves score and rater blank. Follow
[the review workflow](../backend/evaluation/HUMAN_REVIEW.md). Scores range from
0 (irrelevant) to 3 (strongly relevant). Missing values are never filled with zero.
The scoring command requires complete pooled judgments and valid integer grades.

Precision@8, pooled Recall@8 and pooled NDCG@8 are implemented but not reported
without independent labels. Recall is relative to the judged pool, not the
full catalog. NDCG uses exponential gains and a pooled ideal ranking.
[The metric documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.ndcg_score.html)
explains why graded ground truth is required.

## Reproduction and artifacts

From backend, run these commands in order.

    .venv/Scripts/python.exe scripts/evaluate_model.py
    .venv/Scripts/python.exe scripts/summarize_evaluation.py
    .venv/Scripts/python.exe -m pytest
    .venv/Scripts/python.exe -m ruff check .
    .venv/Scripts/python.exe -m ruff format --check .

The experiment records its catalog fingerprint, exact configurations, development
trials, individual rankings, query measurements, shuffled rating template and
aggregate results. The notebook recommendation_evaluation.ipynb reads these
saved measurements. Copy the rating template before filling it because reruns
overwrite the blank template. Refresh the holdout before future tuning cycles.

![Constraint satisfaction](../backend/evaluation/final/constraint_rate.png)
![Genre diversity](../backend/evaluation/final/genre_diversity.png)
![Query latency](../backend/evaluation/final/latency_s.png)
![Language exposures](../backend/evaluation/final/language.png)
![Genre exposures](../backend/evaluation/final/genres.png)

## Text-only parser check

The separate evaluation/parser_audit.csv records raw parsed intent for all 92
queries. Forty-four have comparable language, genre, media or duration
expectations. Three mismatch the authored expectation: romance-2, friends-2 and
friends-3. These refer to love-story, fun group-night and funny-viewing wording.
This diagnostic flags a difference between the authored desired genre and parser
output; broad "fun" is not an unambiguous comedy constraint. UI-conflict cases and
company-only cases are excluded from that comparison. These observations do not
measure independent human relevance and were not used to retune the holdout.

## Measured holdout results

| Method | Constraints | Fill | Emotion proxy | Diversity | Seconds | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| embedding | 1.000 | 1.000 | 0.116 | 0.671 | 1.050 | 0.0067 |
| genre | 1.000 | 1.000 | 0.081 | 0.805 | 1.115 | 0.0032 |
| hybrid | 1.000 | 1.000 | 0.266 | 0.710 | 1.307 | 0.0068 |
| hybrid_original | 1.000 | 1.000 | 0.266 | 0.710 | 1.224 | unavailable |
| popularity | 1.000 | 1.000 | 0.099 | 0.692 | 1.119 | 0.0034 |
| tfidf | 1.000 | 1.000 | 0.136 | 0.702 | 0.922 | 0.0067 |

## Development trials

- original objective 0.411749
- comfort objective 0.411445
- balanced objective 0.397208

Selected configuration is original.

Catalog fingerprint is c8fa478b30d2d8c8202eb14af13e74056975abd39552a1b3f67667516d0d302e.

Original-hybrid coverage is unavailable because that comparator stores query metrics only. Its scoring configuration equals the selected configuration in this run.

Hybrid process RSS ranged from 707.3 to 818.5 MiB. Its duplicate rate was 0.000, and its observed p95 query latency was 3.252 seconds.
