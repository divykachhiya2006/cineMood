# Project Report

## Title

**CineMood: An Emotion and Context-Aware Movie Recommendation System Using Natural Language Processing and Hybrid Content-Based Filtering**

## Abstract

See [abstract.md](abstract.md). CineMood accepts natural-language viewing intent and combines rule-based parsing, MiniLM semantic embeddings, TF-IDF fallback, metadata features and diversity-aware ranking. The validated catalog contains 20,000 movies and 5,000 series. The final holdout achieved 1.000 constraint rate and 1.000 fill rate, with a hybrid emotion proxy of 0.266 and mean request latency of 1.307 seconds. These are automated observations, not human relevance accuracy.

## Introduction and problem statement

Users often know the experience they want but not a genre label. Existing discovery interfaces frequently require repeated filtering and do not explain why a title matches a situation. CineMood treats viewing intent as a combination of emotional tone, context, company, language, duration and media type.

## Objectives

The project aims to parse intent, enforce constraints, rank real catalog records, explain results, avoid duplicates, operate locally and expose reproducible data and model artifacts.

## Literature review

Content-based recommendation represents items through descriptive attributes and recommends items similar to the user profile. Pazzani and Billsus describe this family of methods in their survey. Sentence-BERT showed that sentence embeddings can be compared efficiently for semantic similarity. Rendle et al. formalized Bayesian Personalized Ranking for relative preference ordering, which motivates ranking-oriented evaluation even though CineMood itself is content based. FastAPI provides typed HTTP services and automatic API documentation, while SQLite offers embedded transactional persistence.

Sources: [Pazzani and Billsus](https://citeseerx.ist.psu.edu/document?doi=34446adc7d701a2c3a89c2fc5f6d3479eef407b0&repid=rep1&type=pdf), [Sentence-BERT](https://arxiv.org/abs/1908.10084), [BPR](https://proceedings.mlr.press/r7/rendle09a.html), [FastAPI containers](https://fastapi.tiangolo.com/deployment/docker/).

## Existing and proposed systems

An ordinary genre interface requires users to know catalog vocabulary. The proposed system accepts free text, combines it with structured controls, and gives a grounded explanation. It remains content based and does not claim collaborative personalization because no user history is collected.

## System architecture

The React frontend sends a validated request to FastAPI. The backend parses intent, reads SQLite, loads a cached encoder and vector matrix, applies constraints, ranks candidates and returns a typed response. Details are in [architecture.md](architecture.md).

## Requirements

Development requires Node.js 22.12+, Python 3.12, uv, Git, approximately 1 GiB runtime memory for the semantic engine, and disk for the raw movie snapshot, model and embeddings. Production requires persistent artifact storage, HTTPS and an exact CORS origin.

## Dataset and preprocessing

The movie source is the Kaggle TMDB dataset with ODC Attribution metadata. Series come from the TVMaze public show index under CC BY-SA 4.0. The pipeline validates CSV structure, normalizes text and lists, rejects invalid IDs/adult/status/date rows, handles missing metadata, computes quality and Bayesian fields, balances selection buckets, writes JSON Lines and publishes a validated SQLite database.

## Feature engineering

Features include normalized title, overview, genres, keywords, language, runtime, poster and backdrop paths, Bayesian quality, emotion evidence and situation scores. Emotion evidence is heuristic and never displayed as verified classification.

## NLP methodology

Text is normalized for whitespace and aliases. The intent rules recognize moods, emotional vocabulary, situations, genres, supported languages, companions and runtime phrases. A semantic encoder handles ambiguous or topical descriptions. Missing semantic assets trigger TF-IDF fallback and a warning.

## Recommendation algorithm

Hard constraints are applied first. Candidate score is a weighted mean of active semantic, emotion, situation, genre and normalized quality components, minus a configurable comfort penalty. Candidates are title-deduplicated and selected using MMR. Explanations refer to matched genres, language, heuristic themes, situations, runtime or text similarity.

## Mathematical formulation

The Bayesian quality value is WR = (vR + mC) / (v + m), where v is vote count, R is source rating, C is the media-type mean and m is the prior strength. The hybrid score is a normalized weighted mean of active components minus the configured penalty. Semantic similarity is the dot product of normalized vectors.

## Implementation and testing

The implementation is split into frontend components, API routes, Pydantic models, services, database repository, recommender engine and offline scripts. The final verification passed 150 backend tests, 12 frontend tests, Ruff, ESLint, Prettier, TypeScript and Vite build checks.

## Results

The final holdout produced 1.000 constraint rate, 1.000 fill rate, 0.266 emotion proxy, 0.710 genre diversity, 0.000 duplicate rate, 1.307-second mean latency and 3.252-second observed p95. RSS was approximately 750.6 MiB. Human relevance metrics are deliberately not reported because no independent ratings are available.

## Limitations and future scope

The model is CPU-oriented and has cold-start cost. The English-centered lexicon does not fully understand irony, negation or all languages. TVMaze lacks vote counts, backdrops and age certification. Future work should collect independent human ratings, evaluate language fairness, improve multilingual parsing and load-test a deployed service.

## Conclusion

CineMood demonstrates a reproducible, explainable hybrid content-based recommender that connects natural language intent to a real catalog. Its claims are bounded by measured artifacts and explicit limitations.

## References

1. Pazzani, M. and Billsus, D. Content-Based Recommendation Systems.
2. Reimers, N. and Gurevych, I. Sentence-BERT.
3. Rendle, S. et al. Bayesian Personalized Ranking.
4. FastAPI deployment documentation.
5. TVMaze API and CC BY-SA attribution.
