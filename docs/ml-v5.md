# CineMood ML V5.0

The API reports ranking version 5. The existing hard filters still run before ranking. The new interpreter recognizes stress, fatigue, low mood and conflicting emotions. Explicit genre requests and explicit tone controls take priority. For comfort, laughter or calm, MiniLM compares the catalog with a short description of that goal. Calm requests also use the original positive text to retain the setting. V4 diversity selection and browser feedback still apply.

## Offline feedback model

The working app sends a browser ID, title ID, current mood and explicit rating to the local feedback endpoint. The separate SQLite file keeps one choice per browser and title. Clearing that choice removes it. Publishing uses its existing feedback events table. Watched items are excluded from the rating labels. Browser IDs approximate sessions and can include tests or shared devices.

Run these commands from the relevant backend with its environment active.

- Run `python -m scripts.train_v5` to use local SQLite choices.
- For publishing, run the two read-only statements in `database/v5_aggregates.sql` and save the aggregate JSON arrays privately in `data/genres.json` and `data/pairs.json`. Run `python -m scripts.train_v5 --genres data/genres.json --pairs data/pairs.json`. The current aggregate snapshot can also be replayed with `python -m scripts.train_v5 --aggregates data/v5-aggregates.json`.
- Restart the API after publication. The trainer replaces `data/v5-model.json` atomically. Keep generated files private and out of Git. If the model is missing the request still uses the individual feedback model.

The global model takes one regularized update of a pairwise logistic ranking objective from zero. Each session contributes the average difference between liked and disliked genre indicators. The prior reduces the effect of sparse data. Each pair of titles with at least three common raters receives a signed similarity based on agreement, shrunk toward zero. The viewer's likes and dislikes determine the sign of the collaborative adjustment. No rating histories are included in the model file. Weights and support thresholds are in `config/recommendation.json`.

## Benchmark

The fixed `config/unseen100.csv` contains 25 stressed, 25 mixed and 50 other requests. The query and format go to the engine. The annotated language, runtime and exclusion fields are used for auditing. Run `python -m scripts.unseen 4`, `python -m scripts.unseen 5` and `python -m scripts.unseen compare`. The output contains top-eight lists and per-prompt scores. The initial V5 export and comparison are preserved with a `-blind` suffix.

A separate local MS MARCO cross-encoder scores the actual prompt against up to 500 synopsis characters. Each prompt's unique pooled candidates receive percentile gains. NDCG@8 discounts lower positions, gives zero gain to missing or invalid slots, and divides by ideal pooled DCG. Scores are relative to the two lists in each comparison. A common list can score highly even when both systems miss the user's intent. Do not compare absolute baselines across pools. These prompts are new to the benchmark and share themes with development prompts. Only the first comparison preceded inspection. The later context adjustment used those findings. No viewer satisfaction or causal feedback effect can be inferred from these scores.
