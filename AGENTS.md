# CineMood contributor conventions

## Scope and decisions

- Keep `frontend/` and `backend/` separate. The local hybrid recommendation
  engine is implemented; frontend integration remains a separate milestone.
- No authentication, admin dashboard, fabricated ratings/responses, or fixed
  production recommendation lists. Keep samples in tests or the DEV-only frontend preview module.
- Use React, TypeScript, Vite, Tailwind, Motion, Lucide, and React Router.
  Use Python 3.11–3.13, FastAPI/Pydantic, and SQLite via standard `sqlite3`.
- ML will use Pandas, NumPy, scikit-learn, and Sentence Transformers with
  measurable evaluation. No model downloads or inference at API import/startup.
- Prefer straightforward functions, thin routes, and small modules. Avoid an ORM,
  queues, microservices, extra state libraries, or vector services without evidence.
- `models/` holds Pydantic contracts; `recommender/` owns ML code; `services/`
  orchestrates use cases; `database/` owns persistence. Reserve heavy model loading
  for an explicit later lifecycle and keep health liveness cheap.

## Safety and maintainability

- Never store provider credentials in `VITE_*`, source code, test fixtures, or logs.
  Browser environment is public. Keep backend `.env` untracked and examples safe.
- Never commit downloaded datasets, SQLite files, embeddings, weights, virtual
  environments, dependencies, or build outputs. Document data provenance/licenses.
- Use exact CORS origins. No wildcard or credentialed CORS for this project.
- Preserve existing user changes. Keep source readable for engineering students.
- Use strict TypeScript, typed API contracts, Pydantic validation, accessible
  native controls, visible focus, responsive layouts, and reduced-motion support.
- Handle network failures honestly; never substitute fake recommendations.
- Keep both lockfiles updated with intentional dependency changes. Install with
  `npm ci` / `uv sync --locked`. Avoid adding dependencies for trivial helpers.
- Update `docs/progress.md` for each completed milestone, including commands,
  actual results, known limitations, and remaining work.

## Commands (PowerShell)

Run frontend commands from `frontend/`:

```powershell
npm ci
npm run dev
npm run lint
npm run format:check
npm test
npm run build
# Apply formatting when needed:
npm run format
```

Run backend commands from `backend/`:

```powershell
uv sync --locked --python 3.12
uv run --locked uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pytest
# Requires a running API:
uv run --locked python scripts/check_health.py
# Apply formatting when needed:
uv run --locked ruff format .
```

With an installed `.venv` but no `uv` on PATH, use
`.\.venv\Scripts\python.exe -m pytest`, `-m ruff`, or `-m uvicorn`.
Test meaningful behaviors and failure paths, not private implementation details.
Run the frontend build and a live backend health check before declaring the
foundation complete. Do not claim unexecuted checks passed.

## Recommendation engine

- Read `docs/recommendation-engine.md` before changing ranking or artifacts.
- Enforce hard preferences before ranking; never silently relax exclusions.
- Keep weights in `backend/config/recommendation.json` and report the active mode.
- Build embeddings offline with `python scripts/build_embeddings.py`; reuse
  compatible vectors by composite ID and text hash. Never encode the catalog
  during API requests. Restart the API after publishing data/artifact updates.
- Model files and generated artifacts stay ignored. Preserve atomic publication
  and stale-artifact checks. Emotional attributes and family suitability must
  never be presented as verified content classifications.
- Inspect real outputs using `python scripts/test_recommendations.py`; benchmark
  with `python scripts/benchmark_engine.py` (notebook dependency group installed).
