# Human relevance review

Copy final/human_ratings.csv to a separate file before editing. A new experiment
overwrites the blank template. The sheet pools distinct query/title pairs across
all five methods and shuffles them with seed 42. Algorithm names and ranks are
omitted to reduce evaluator bias. Query controls are part of the request.

Use these relevance grades after reviewing the actual title and synopsis.

- 0 means irrelevant or violates a requirement.
- 1 means marginally related with substantial mismatches.
- 2 means relevant with minor reservations.
- 3 means strongly relevant to the requested viewing experience.

Fill score and rater. Leave uncertain judgments blank and investigate them.
Do not replace missing judgments with zero. Use a consistent rater identifier.
For multiple raters, append separate rows with distinct rater identifiers.
Discuss disagreements and preserve the original judgments in separate files.
The evaluator averages multiple grades for each query/title pair. A mean grade
of at least 2 counts as relevant. Do not use model scores or generated emotions
as human labels. No human labels are supplied by this repository.

After completing every pooled pair, run from backend:

    .venv/Scripts/python.exe scripts/evaluate_model.py --labels evaluation/my_ratings.csv

Precision@8 divides relevant returned titles by 8, penalizing short lists.
Recall@8 is explicitly pooled recall over judged items, not full-catalog recall.
NDCG@8 uses exponential gain (2^grade - 1), log2(rank + 1) discount, and an ideal
ordering of the entire judged pool. Zero-relevance pools have undefined recall
and NDCG. Full-catalog recall requires exhaustive or suitably designed independent
labels that this workflow does not provide.

The pooled ideal can change when a new algorithm adds new titles. Keep the
catalog fingerprint, query version, rankings and labels together. Judge the frozen
holdout independently and do not tune on those judgments. The holdout has already
been exposed in this audit and should be replaced for future development cycles.

NDCG requires graded ground truth, as described in the
[scikit-learn metric documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.ndcg_score.html).
Our explicit exponential gain differs from its default linear gain.
