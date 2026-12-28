# CineMood

## CineMood: An Emotion and Context-Aware Movie Recommendation System Using Natural Language Processing and Hybrid Content-Based Filtering

CineMood is a feeling-first movie and TV discovery application. Users describe a situation in natural language, select a mood, choose filters, or request a surprise. The system parses the request, applies hard catalog constraints, ranks real local records with semantic and heuristic signals, and explains why each result fits.

The application is local-first. Dataset acquisition, preprocessing, database construction and embedding generation happen offline. The API never downloads a dataset or model during a recommendation request.

See [local ranking and evaluation](docs/recommendation-engine-v3.md).

## Screenshots

### Choose a mood

![CineMood desktop home with a movie poster background, a free-text prompt and eight mood choices](docs/screenshots/desktop-home.jpg)

### Explore recommendations

![Desktop results for a feel-good movie request with a top match, an explanation and four more picks](docs/screenshots/desktop-results.jpg)

### On mobile

<p align="center">
  <img src="docs/screenshots/mobile-home.jpg" width="42%" alt="Mobile home screen with mood choices and the Find my picks button">
  <img src="docs/screenshots/mobile-results.jpg" width="45%" alt="Mobile results showing the top match, why it fits and controls to save or replace it">
</p>

## Problem and objectives

Movie discovery often asks users to translate an emotional need into genres or keywords. CineMood supports direct descriptions such as “I had a long day and want something comforting with my family.”

- Parse mood, emotion, situation, language, companion, runtime and genre intent.
- Retrieve from a real, reproducible catalog.
- Enforce explicit exclusions and media constraints before ranking.
- Combine semantic similarity with explainable metadata features.
- Reduce duplicate and franchise-heavy result lists.
- Provide honest fallback, empty, missing-image and unavailable-service states.

## Architecture

~~~text
React + TypeScript + Vite
        |
        | typed HTTP API, timeout and cancellation
        v
FastAPI
  /health  /ready  /preferences  /content  /recommendations
        |
        +--> Intent parser and language normalizer
        +--> SQLite read-only catalog repository
        +--> MiniLM ONNX query encoder
        +--> 384-d embedding snapshot
        +--> TF-IDF fallback
        +--> constraint-first hybrid ranker and MMR
~~~

The frontend uses React Router, native form controls, Lucide icons and local Inter/Manrope fonts. The backend uses FastAPI, Pydantic, SQLite, NumPy, scikit-learn, ONNX Runtime and tokenizers.

## Data and licensing

The movie source is the Kaggle dataset asaniczka/tmdb-movies-dataset-2023-930k-movies, acquired with KaggleHub. The active snapshot is version 1121 and records the ODC Attribution license in its manifest. The series source is the TVMaze public show index, adapted under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with attribution links returned in the application. Raw snapshots, SQLite files, models and embeddings remain ignored by Git.

The current validated catalog contains 20,000 movies and 5,000 TVMaze series. The source profiles contain 1,557,505 movie rows and 6,932 series candidates before eligibility and deterministic selection. The catalog uses composite identifiers such as movie:123 and series:456.

## Recommendation method

1. Normalize text, aliases and controls.
2. Parse mood, emotions, situation, language, company, runtime, genres and reference titles.
3. Apply adult, availability, displayed-title, media, language, runtime and exclusion constraints.
4. Encode the query with the pinned MiniLM model when artifacts are ready.
5. Compute cosine similarity against normalized 384-dimensional vectors.
6. Combine semantic similarity, emotion fit, situation fit, genre fit and normalized Bayesian quality, then apply a comfort penalty where appropriate.
7. Select up to eight results with normalized-title deduplication and maximal marginal relevance. Exact reference titles are excluded by default.
8. Return a grounded explanation from catalog evidence and a readable uncertainty warning when appropriate.

Explicit filters are hard constraints. A missing model or stale embedding snapshot selects the reported TF-IDF fallback. No fabricated ratings, availability claims, age certification or emotional certainty are returned.

## Evaluation

The final holdout contains 23 authored queries from 92 total scenarios. These are engineering scenarios, not independent user judgments.

| Metric | Measured value |
|---|---:|
| Constraint rate | 1.000 |
| Fill rate | 1.000 |
| Emotion proxy | 0.266 |
| Genre diversity | 0.710 |
| Mean request time | 1.307 s |
| Observed p95 | 3.252 s |
| Duplicate rate | 0.000 |
| Process RSS during evaluation | about 750.6 MiB |

The emotion and preference values are heuristic agreement proxies. Human relevance ratings are still pending, so the project makes no accuracy claim. See [evaluation-report](docs/evaluation-report.md).

## Installation and setup

Prerequisites are Node.js 22.12+, Python 3.12, uv, Git and enough disk for the raw movie snapshot, model and embeddings.

From PowerShell:

~~~powershell
Set-Location .\CineMood
py -3.12 -m pip install --user uv
.\setup.ps1
~~~

The setup script runs uv sync --locked, copies .env.example when needed, acquires missing source snapshots, preprocesses and validates the catalog, downloads the pinned MiniLM ONNX model once, and builds embeddings only when the active pointer is missing. Use .\setup.ps1 -RefreshData only when intentionally refreshing the catalog. Use -SkipData, -SkipModel or -SkipEmbeddings for staged environments.

Equivalent explicit pipeline commands from backend are:

~~~powershell
uv sync --locked --python 3.12
.\.venv\Scripts\python.exe scripts/download_dataset.py
.\.venv\Scripts\python.exe scripts/preprocess_dataset.py
.\.venv\Scripts\python.exe scripts/build_database.py
.\.venv\Scripts\python.exe scripts/validate_catalog.py
.\.venv\Scripts\python.exe scripts/setup_nlp_model.py
.\.venv\Scripts\python.exe scripts/build_embeddings.py --batch-size 32 --threads 2
~~~

The recommended all-in-one data command is scripts/setup_data.py. It is atomic and leaves the previous catalog active when a refresh fails.

## Run locally

Backend terminal:

~~~powershell
Set-Location .\CineMood\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

Frontend terminal:

~~~powershell
Set-Location .\CineMood\frontend
npm ci
npm run dev
~~~

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Health is /api/v1/health and readiness is /api/v1/ready.

## API

- GET /api/v1/health is a cheap liveness check.
- GET /api/v1/ready checks catalog, model and embedding readiness.
- GET /api/v1/preferences/options returns catalog-derived controls.
- GET /api/v1/content/{media_type}/{source_id} returns local metadata.
- POST /api/v1/recommendations accepts a typed request with query, mood, media_type, language, max_runtime, excluded_genres, exclude_ids, limit and surprise.

The complete contract is in [docs/api-contract.md](docs/api-contract.md).

## Deployment preparation

The frontend is prepared for Vercel with frontend/vercel.json. Set VITE_API_BASE_URL to the public API URL before building. The rewrite preserves React Router deep links.

The backend has backend/Dockerfile and backend/.dockerignore. The image intentionally excludes local data. Mount or provision /app/data with the prepared SQLite catalog, embedding snapshot and pinned model. Set CINEMOOD_CORS_ORIGINS to the exact HTTPS Vercel origin and set CINEMOOD_ENVIRONMENT=production. A persistent volume is required for /app/data if artifacts are not baked into a private image.

~~~powershell
docker build -t cinemood-api .\backend
docker run --rm -p 8000:8000 -e CINEMOOD_CORS_ORIGINS='["https://your-app.vercel.app"]' -v C:\path\to\CineMood\backend\data:/app/data cinemood-api
~~~

No external deployment or hosting purchase is included. Raw data and generated artifacts must remain private unless their licenses and redistribution terms are reviewed.

## Verification

~~~powershell
Set-Location .\CineMood\frontend
npm run lint
npm run format:check
npm test
npm run build

Set-Location ..\backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m ruff format --check .
.\.venv\Scripts\python.exe scripts/check_health.py
~~~

The current verification result is 150 backend tests, 12 frontend tests, clean Ruff, ESLint and Prettier checks, and a successful production build.

## Known limitations

- The local model and 25,000-title embedding matrix require substantial memory. Evaluation observed about 750.6 MiB RSS.
- The first semantic request has a cold-start cost while the catalog, model and vectors are loaded.
- Human relevance labels are not yet available. Proxy metrics do not establish recommendation accuracy.
- TVMaze does not provide vote counts, backdrops or age certification. Family suitability remains unknown.
- TMDB image URLs are generated from catalog paths and require network access in the browser.
- The NLP lexicon is English-centered and does not fully model irony, negation or untranslated descriptions.

## References

- [Pazzani and Billsus, Content-Based Recommendation Systems](https://citeseerx.ist.psu.edu/document?doi=34446adc7d701a2c3a89c2fc5f6d3479eef407b0&repid=rep1&type=pdf)
- [Reimers and Gurevych, Sentence-BERT](https://arxiv.org/abs/1908.10084)
- [Rendle et al., Bayesian Personalized Ranking](https://proceedings.mlr.press/r7/rendle09a.html)
- [FastAPI containers](https://fastapi.tiangolo.com/deployment/docker/)
- [TVMaze API and attribution](https://www.tvmaze.com/api)

## Academic documents

- [Project report](docs/project-report.md)
- [Abstract](docs/abstract.md)
- [Architecture](docs/architecture.md)
- [Production deployment guide](docs/deployment-guide.md)
- [Container deployment](docs/deployment.md)
- [Five-minute demo](docs/demo-script.md)
- [Presentation outline](docs/presentation-outline.md)
