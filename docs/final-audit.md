# Final production-readiness audit

Audit date: 2026-12-17. Scope: repository implementation, prepared local artifacts, automated tests, and production-path API smoke journeys. No external deployment was performed.

## Status table

| Area | Status | Evidence |
|---|---|---|
| Frontend architecture | Complete | React, TypeScript, Vite, typed API client, route states and native dialog |
| Backend architecture | Complete | FastAPI routes, Pydantic contracts, services, SQLite repository and cached engine |
| KaggleHub acquisition | Verified | Checksummed versioned movie manifest and access guidance |
| TVMaze acquisition | Verified | 6,932 candidates, 5,000 selected, CC BY-SA manifest |
| Preprocessing | Verified | Chunked normalization, eligibility, manifest and atomic output |
| SQLite integrity | Verified | Composite keys, indexes, foreign keys and validator |
| Feature engineering | Verified | Bayesian quality, emotion, situation and semantic text fields |
| NLP | Verified | Rule parser, alias normalization, MiniLM inference and TF-IDF fallback |
| Embeddings | Verified | 25,000 normalized 384-dimensional vectors with manifest compatibility |
| Scoring and diversity | Verified | Hard filters, weighted hybrid score, title deduplication and MMR |
| API integration | Verified | Readiness, preferences, content, recommendation and error contracts |
| Image handling | Verified | Responsive image sizes, missing asset fallback and safe URL validation |
| Error handling | Verified | Validation, timeout, unavailable, degraded and empty states |
| Responsive design | Verified | Existing browser audit at 360, 390, 430, 768, 1024, 1440 and 1920 px |
| Accessibility | Verified | Keyboard dialog behavior, focus restoration, labels, reduced motion and axe audit |
| Dependency compatibility | Verified | Locked Python and Node dependencies, successful test/build checks |
| Environment configuration | Complete | Exact CORS, production variables, public frontend variable boundary |
| Licensing and attribution | Complete | Kaggle manifest, TVMaze CC BY-SA attribution and source links |
| Mock data in production | Verified | Preview fixtures removed, live API drives the frontend |
| Broken buttons | Verified | Frontend tests and browser audit cover submit, refresh, surprise, details and retry |
| Unused dependency cleanup | Complete | Removed unused Motion package from frontend dependencies |
| Setup process | Complete | setup.ps1 reuses valid data, model and embedding artifacts |
| Deployment preparation | Complete | Vercel rewrite, Dockerfile, healthcheck and artifact volume strategy |

## End-to-end API journeys

scripts/final_smoke.py passed 16 production-path journeys:

1. Mood-only recommendation
2. Natural-language recommendation
3. Hindi family comedy
4. Movie under 90 minutes
5. Series recommendation
6. Genre exclusion
7. Different picks with exclusions
8. Reference-title request
9. Surprise request
10. Movie details
11. Series details
12. Empty or validation response
13. Missing-image response contract
14. Conflicting include and exclude preferences
15. Health
16. Readiness

Frontend and integration tests separately cover unavailable API, timeout, 422 validation, missing semantic-artifact fallback, fallback messaging, modal focus, missing images and empty results.

## Test results

- Backend pytest: 150 passed.
- Backend Ruff lint: passed.
- Backend Ruff format check: passed.
- Frontend Vitest: 12 passed.
- Frontend ESLint: passed with zero warnings.
- Frontend Prettier check: passed.
- Frontend TypeScript and Vite production build: passed.
- Catalog: 20,000 movies and 5,000 series.
- Image coverage: 24,942 posters and 19,647 backdrops, with missing values represented as null.
- Embeddings: 25,000 vectors, 384 dimensions, normalized float32.

## Measured model and system performance

The final holdout hybrid experiment reported 1.000 constraint rate, 1.000 fill rate, 0.266 emotion proxy, 0.710 genre diversity, zero duplicate rate, 1.307 seconds mean latency and 3.252 seconds observed p95. Evaluation RSS was approximately 750.6 MiB. These measurements use authored scenarios and heuristic proxy scores. They are not a substitute for independent human relevance judgments.

## Required credentials

No credential is required to run the prepared local catalog, model or API. Kaggle authentication may be required only to acquire a fresh movie snapshot when Kaggle access is restricted. Credentials belong in the local backend environment and never in VITE variables, source files or logs.

## Remaining limitations

- Human relevance evaluation is pending.
- CPU cold start and memory use need load testing on the selected host.
- The English-centered NLP rules have limited multilingual nuance.
- TVMaze series have unknown age suitability, no vote counts and no backdrops.
- Browser artwork depends on the configured image CDN.
- External deployment, backups, monitoring and TLS termination remain operator responsibilities.

## Startup commands

~~~powershell
Set-Location .\CineMood
.\setup.ps1

Set-Location .\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

Set-Location ..\frontend
npm ci
npm run dev
~~~
