# CineMood

**[Open the live demo ↗](https://cine-mood-iota.vercel.app/)** · [Features](#features) · [Screenshots](#screenshots) · [How it works](#recommendation-method) · [Local setup](#installation-and-setup)

Find a movie or series based on how you feel and how you want to feel next. CineMood searches **20,451 movies and 5,000 series** and explains why each pick fits. No account required.

> **Try it** — “I’ve had a long day. I want something funny under 90 minutes, with no horror.”
>
> Or choose **Stressed** → **Relaxed** → **Find my picks**.

## Features

| What you want to do | How CineMood helps |
| --- | --- |
| Start with a feeling | Describe your evening in plain language, choose one of eight moods, or use **Surprise me**. Each mood offers a choice of goals, so a sad day can lead to something comforting, funny or moving. |
| Narrow the search | Choose movies or series, set a language and maximum duration, exclude genres and tell CineMood who’s watching. |
| Understand a match | See a featured pick and up to seven alternatives. Open a title for the synopsis, **Why this fits**, runtime, rating and other available catalog details. |
| Fine-tune the list | Use **More like this** to explore a title, **Replace** to swap one pick while keeping the rest, or **Show different picks** for another set. |
| Find hidden gems | Switch on **Hidden gems** for movies rated at least 7/10 with 100–999 catalog votes. |
| Save something for later | Bookmark movies and series in your **Watchlist**. Filter saved titles by format or the mood you saved them in. |
| Shape future picks | Mark a title **Good fit**, **Already seen** or **Not for me**. Your **Taste profile** summarizes feedback and shows the genres, formats, moods and original languages behind your positive choices. |

### Motion and accessibility

A skippable intro leads to a home screen with 40 posters selected from catalog metadata. You can pause the background motion. On desktop and mobile, the featured pick fades into focus and each row appears once as you scroll. The interface respects reduced-motion settings. The results footer includes animated links to [LinkedIn](https://www.linkedin.com/in/divy-kachhiya-10205139b/) and [GitHub](https://github.com/divykachhiya2006).

### Watchlist and feedback data

The watchlist and taste profile live in your browser. Resetting browser feedback keeps saved titles. When you give feedback, the app also sends an event to the API that can include a browser identifier, the title, your choice, mood, language and search text. See [feedback storage](docs/feedback-storage.md).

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

## Architecture

~~~text
React + TypeScript + Vite
        |
        | typed HTTP API, timeout and cancellation
        v
FastAPI
  /api/v1
        |
        +--> Health, readiness, preferences and content details
        +--> Feedback events
        +--> Intent parser and language normalizer
        +--> Recommendations
               +--> SQLite catalog and hard filters
               +--> MiniLM ONNX and 384-dimensional embeddings
               +--> TF-IDF fallback
               +--> V5 ranking, feedback and diversity selection
~~~

The frontend uses React Router, native form controls, Lucide icons and local Inter/Manrope fonts. The backend uses FastAPI, Pydantic, SQLite, NumPy, scikit-learn, ONNX Runtime and tokenizers.

## Data and licensing

The movie source is the Kaggle dataset asaniczka/tmdb-movies-dataset-2023-930k-movies, acquired with KaggleHub. The active snapshot is version 1121 and records the ODC Attribution license in its manifest. The series source is the TVMaze public show index, adapted under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) with attribution links returned in the application. Raw snapshots, SQLite files, models and embeddings remain ignored by Git.

The live catalog contains 25,451 titles. Local builds can differ with the source snapshot. Composite identifiers such as `movie:123` and `series:456` keep the two sources distinct. Catalog preparation and embedding generation run offline. The API uses prepared assets at request time.

## Recommendation method

CineMood uses **V5 hybrid ranking**. It distinguishes a current mood from a desired outcome and can interpret fatigue, stress and mixed feelings. For example, a request for laughter after a stressful day steers the search toward comedy.

1. Normalize text, aliases and controls.
2. Parse mood, emotions, situation, language, company, runtime, genres and reference titles.
3. Apply adult, availability, displayed-title, media, language, runtime and exclusion constraints.
4. Encode the query with the pinned MiniLM model when artifacts are ready.
5. Compute cosine similarity against normalized 384-dimensional vectors.
6. Combine semantic similarity, emotion fit, situation fit, genre fit and normalized Bayesian quality, then apply a comfort penalty where appropriate.
7. Use browser feedback to adjust rankings. When available, an offline model adds aggregate genre preferences and title relationships with enough shared ratings.
8. Select up to eight results with normalized-title deduplication and maximal marginal relevance. Exact reference titles are excluded by default.
9. Return a grounded explanation from catalog evidence and a readable uncertainty warning when appropriate.

Explicit filters are hard constraints. A missing model or stale embedding snapshot selects the reported TF-IDF fallback. No fabricated ratings, availability claims, age certification or emotional certainty are returned.

See the [V5 model and benchmark notes](docs/ml-v5.md) for training, scoring and evaluation limits.

## Evaluation

The figures below come from an earlier evaluation on a frozen 25,000-title catalog. They describe that run only. The final holdout contains 23 authored queries from 92 total scenarios. These are engineering scenarios, not independent user judgments.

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

The emotion score measures agreement with a heuristic. Independent human relevance ratings are still pending. See the [evaluation report](docs/evaluation-report.md).

## Installation and setup

Prerequisites are Node.js 22.12+, Python 3.12, uv, Git and enough disk for the raw movie snapshot, model and embeddings.

Start in PowerShell from the directory where you want to clone CineMood.

~~~powershell
git clone https://github.com/divykachhiya2006/cineMood.git CineMood
Set-Location .\CineMood
py -3.12 -m pip install --user uv
.\setup.ps1
~~~

The setup script runs uv sync --locked, copies .env.example when needed, acquires missing source snapshots, preprocesses and validates the catalog, downloads the pinned MiniLM ONNX model once, and builds embeddings only when the active pointer is missing. Use .\setup.ps1 -RefreshData only when intentionally refreshing the catalog. Use -SkipData, -SkipModel or -SkipEmbeddings for staged environments.

To run the pipeline manually, use these commands from `backend/`.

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

Start the API from the repository root.

~~~powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

In a second terminal, start the frontend from the repository root.

~~~powershell
Set-Location .\frontend
npm ci
npm run dev
~~~

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). API documentation is at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Health is /api/v1/health and readiness is /api/v1/ready.

## API

All routes use the `/api/v1` prefix.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that the API is running. |
| GET | `/ready` | Inspect catalog counts, model readiness and the active recommendation mode. |
| GET | `/preferences/options` | Load the available filters. |
| GET | `/content/{media_type}/{source_id}` | Look up a movie or series. |
| POST | `/intent` | Parse a request into structured preferences. |
| POST | `/recommendations` | Rank titles using the prompt, mood, goals, filters and feedback. |
| POST | `/feedback` | Submit or clear a feedback choice. |

See the [API contract](docs/api-contract.md) and the [interactive API docs](http://127.0.0.1:8000/docs) when running locally.

## Deployment

The [live demo](https://cine-mood-iota.vercel.app/) uses Vercel for the frontend and Render for the API. The [Render configuration](render.yaml) prepares the production data during the build. The first search after an idle period can take longer while the service starts.

The frontend uses [Vercel rewrites](frontend/vercel.json) for React Router deep links. Set VITE_API_BASE_URL to the public API URL before building.

The backend has backend/Dockerfile and backend/.dockerignore. The image intentionally excludes local data. Mount or provision /app/data with the prepared SQLite catalog, embedding snapshot and pinned model. Set CINEMOOD_CORS_ORIGINS to the exact HTTPS Vercel origin and set CINEMOOD_ENVIRONMENT=production. A persistent volume is required for /app/data if artifacts are not baked into a private image.

~~~powershell
docker build -t cinemood-api .\backend
docker run --rm -p 8000:8000 -e CINEMOOD_CORS_ORIGINS='["https://your-app.vercel.app"]' -v C:\path\to\CineMood\backend\data:/app/data cinemood-api
~~~

Raw data and generated artifacts must remain private unless their licenses and redistribution terms are reviewed.

## Verification

~~~powershell
Set-Location .\frontend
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

## Known limitations

- Memory use depends on catalog size and model configuration. The earlier evaluation observed about 750.6 MiB RSS.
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
