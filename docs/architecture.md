# CineMood architecture

## Runtime components

The frontend is a Vite-built React application. App state stores the current prompt, mood, preferences, API status and recommendation state. Typed API helpers validate response shapes, apply timeouts and cancel stale requests. Results use a featured recommendation, responsive poster grid and native dialog.

The backend is a FastAPI application created by create_app. Routes are grouped under /api/v1. Pydantic models reject unknown fields and validate ranges, identifiers, languages, genres and control characters. CORS accepts an explicit origin list without credentials.

## Request path

~~~text
browser -> FastAPI route -> Pydantic request
       -> intent parser -> read-only SQLite snapshot
       -> hard filters -> semantic or TF-IDF score
       -> MMR selection -> grounded response
~~~

Recommendations execute in a threadpool because catalog reads, vector operations and local inference are CPU or blocking work. The engine is cached per artifact path and loads the model and embedding matrix once per process.

## Data path

The offline pipeline acquires source snapshots, validates checksums, preprocesses records in chunks, writes a manifest-bearing JSON Lines artifact, builds a temporary SQLite database, validates constraints and atomically replaces the active database. The embedding builder reuses vectors by composite ID and semantic-text hash, writes resumable checkpoints and publishes an atomic current pointer.

## Storage

SQLite tables are titles, features and build. The primary key is media_type plus source_id. Indexes cover language, release date and weighted rating. Genres, keywords, emotion scores and situation scores are JSON fields. Runtime connections use read-only URI connections.

## ML boundaries

MiniLM ONNX encoding is local and CPU-compatible. Catalog vectors are normalized float32 arrays with 384 dimensions. TF-IDF is retained as a degraded mode. No training happens in the API and no request downloads artifacts.

## Reliability

Health is a cheap liveness response. Readiness checks database counts, model files, embedding manifest compatibility and loaded-engine state. A failed refresh leaves the prior active snapshot. Frontend states cover loading, empty, error, timeout, fallback and missing images.

## Security and privacy

The frontend contains public configuration only. Mood text is excluded from logs by default and development logging is opt-in. CORS is exact-origin based. The application has no authentication or administrative routes. Data and model artifacts are ignored by Git.

## Deployment topology

Vercel serves the static frontend. A Dockerized FastAPI process runs separately with a persistent data volume containing the prepared database, model and embeddings. The deployed origin must be placed in CINEMOOD_CORS_ORIGINS. The API readiness endpoint is the container readiness probe.
