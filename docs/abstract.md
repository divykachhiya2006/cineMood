# Abstract

CineMood is an emotion and context-aware recommendation system that accepts natural-language viewing intent and returns explainable movie and TV suggestions. The system combines rule-based intent parsing, a pinned MiniLM sentence encoder, offline content embeddings, sparse TF-IDF fallback, metadata features and maximal marginal relevance. Hard constraints such as media type, language, runtime and exclusions are applied before scoring.

The implementation uses a React and TypeScript frontend, a FastAPI backend, SQLite storage and an offline data pipeline. The validated catalog contains 20,000 movies and 5,000 TVMaze series. A holdout experiment over 23 authored scenarios achieved a constraint rate and fill rate of 1.000, a hybrid emotion proxy of 0.266, genre diversity of 0.710 and mean request latency of 1.307 seconds. These are automated engineering measurements, not human relevance accuracy. The project therefore reports its limitations, licensing, fallback behavior and operational requirements explicitly.

Keywords: recommender systems, natural language processing, semantic search, content-based filtering, emotion-aware recommendation, SQLite, FastAPI.
