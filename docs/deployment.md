# Deployment guide

## Deployment boundary

CineMood is prepared for deployment but has not been deployed externally. The frontend is a static Vite build suitable for Vercel. The backend is a Docker image suitable for a Python container host. No hosting account, payment or external deployment is authorized by this repository.

## Frontend on Vercel

1. Import the repository and set the project root to frontend.
2. Use the included frontend/vercel.json.
3. Set VITE_API_BASE_URL to the public API origin ending in /api/v1.
4. Build with npm ci and npm run build.
5. Confirm that React Router paths rewrite to index.html.

The API must allow the exact Vercel origin through CINEMOOD_CORS_ORIGINS. VITE variables are public and must contain no credentials.

## Backend container

Build from backend:

~~~powershell
docker build -t cinemood-api .
docker run --rm -p 8000:8000 -e CINEMOOD_ENVIRONMENT=production -e CINEMOOD_CORS_ORIGINS='["https://your-app.vercel.app"]' -v C:\prepared\cinemood-data:/app/data cinemood-api
~~~

The volume must contain:

- data/cinemood.sqlite3
- data/embeddings/current.json and its referenced snapshot
- data/models/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/model.onnx
- data/models/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/tokenizer.json

The image runs as an unprivileged user and exposes port 8000. The healthcheck calls /api/v1/health. The readiness endpoint should be used by an orchestrator before sending recommendation traffic.

## Persistence and refresh

SQLite, model files and embeddings are immutable runtime inputs. Keep them on persistent storage or bake them into a private image when redistribution is allowed. A refresh is an offline release operation:

1. Acquire a new source snapshot with the existing scripts.
2. Run preprocessing, database build and validation.
3. Build embeddings and verify the published pointer.
4. Run the complete test suite and a live readiness check.
5. Stop the old process, replace the data volume atomically, and restart.

Do not run acquisition, model downloads or embedding generation in a container startup command.

## Resource profile

Evaluation observed approximately 750.6 MiB RSS with the semantic engine and about 1.3 seconds mean holdout request latency on the development machine. A production service should reserve at least 1 GiB RAM and one or more CPU cores, then load-test the chosen host. Cold initialization is slower because the catalog and model are loaded once per process.

## Required environment

- CINEMOOD_ENVIRONMENT=production
- CINEMOOD_CORS_ORIGINS as an exact JSON array of HTTPS origins
- CINEMOOD_DATABASE_PATH when the data volume uses a different path
- CINEMOOD_EMBEDDINGS_PATH when the embedding directory changes
- CINEMOOD_MODEL_PATH when the model directory changes
- CINEMOOD_IMAGE_BASE_URL if a licensed image proxy is used

No credential is required by the current application. Kaggle credentials are needed only for offline source acquisition.
