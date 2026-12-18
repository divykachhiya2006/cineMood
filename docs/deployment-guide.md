# Production deployment

Deploy the frontend on Vercel and the API on Render. The catalog is read-only SQLite. The API uses precomputed embeddings and CPU ONNX Runtime. No model downloads or embedding generation occur at startup.

## Prepare the release data

On the machine containing the existing `backend/data` directory, stop any catalog writers first. From the repository root run the following command, replacing the data directory with the actual path. The final argument is optional when running from a checkout that already contains `backend/data`.

```powershell
python backend/scripts/pack_production_data.py cinemood-production.zip C:/path/to/backend/data
Get-FileHash cinemood-production.zip -Algorithm SHA256
```

The script packages SQLite, the active embedding snapshot, the encoder and tokenizer, and the optional local cross-encoder if present. Upload the archive to a private object store with a HTTPS download URL accessible to Render builds. Confirm the data and model licenses permit this use. Keep the archive and URL private. A signed URL must remain valid for every rebuild. Prefer a stable protected download endpoint or rotate the URL before expiry.

The local release archive generated during this preparation is `.cache/cinemood-production.zip` in the workspace, with SHA256 `42e7e08f17641e38cdebc449d439c7bcc3de7c11b3ddd68953e063d21a88ad28`. It is excluded from Git. Recompute the checksum if you create a new archive.

## Render

1. Connect the repository in Render and create a Blueprint from `render.yaml` at the repository root. The configuration selects Free (512 MB) for testing. Review the plan before creation.
2. The Blueprint defaults to the private Hugging Face dataset `Divykachhiya/cinemood-production-data`. Set `HF_TOKEN` to a read-only Hugging Face token with access to that dataset, and `CINEMOOD_DATA_SHA256` to the archive's lowercase SHA256. Set `CINEMOOD_CORS_ORIGINS` to a JSON array containing the exact Vercel origin, for example `["https://your-project.vercel.app"]`. Enter the token only in Render's environment settings. A custom dataset can be selected with `CINEMOOD_HF_DATASET`.
3. Deploy. The build installs CPU runtime dependencies and downloads and verifies the archive into `backend/data`. The start command runs one Uvicorn worker on Render's `PORT`. The build filesystem is deployed with the service. No persistent disk is required for immutable release files.
4. Open the service URL followed by `/api/v1/health` and `/api/v1/ready`. Readiness should return HTTP 200 with `recommendation_mode` set to `semantic`. Test a movie and a series request as shown below. Readiness checks artifact metadata; the first recommendation also validates the embedding checksum and catalog fingerprint.

```bash
curl -X POST https://YOUR-SERVICE.onrender.com/api/v1/recommendations \
  -H 'Content-Type: application/json' \
  -d '{"mood":"happy","media_type":"series","limit":3}'
```

Repeat with `media_type` set to `movie`. A production request returns 503 if semantic retrieval fails. Check logs and the archive if this occurs. The existing optional cross-encoder is disabled in the checked-in ranking configuration. The semantic encoder remains enabled.

## Vercel

1. Import the same repository in Vercel and set Root Directory to `frontend`.
2. Select Vite. Install with `npm ci`, build with `npm run build`, and use `dist` as the output directory. The included `frontend/vercel.json` supplies the SPA rewrite.
3. Set `VITE_API_BASE_URL` to `https://YOUR-SERVICE.onrender.com/api/v1` in the desired environments. This value is public. Redeploy after changing it.
4. Add the final Vercel origin to Render's `CINEMOOD_CORS_ORIGINS` and redeploy the API. Preview deployments need their own exact allowed origins. Test the UI and both media types.

## Storage and updates

The application opens SQLite with `mode=ro`. Curated configuration lives in `backend/config` and the catalog and derived features in the release database. Embeddings are mapped read-only. Publish a new verified archive and redeploy to update the catalog. Keep the old archive for rollback.

The current application has no accounts, saved lists or persistent user profiles. Request preferences and excluded IDs are supplied by the client. If persistent user features are added, provision a paid Render persistent disk or a managed database and add backups. Render disks are unavailable during builds and cannot be attached to free services.

## Memory and verification

The Windows development measurement used the real 25,000-row catalog and CPU ONNX model. After mapping vectors read-only and validating in batches, initialization was 394.3 MiB RSS, sampled peak was 497.5 MiB, and warm requests reached 439.8 MiB. Sampling was every 10 ms. Initialization took 4.094 seconds. These measurements exclude the host's container accounting and concurrent traffic. A 512 MB service has insufficient demonstrated headroom. Test on Render with its actual memory metrics before reducing the plan.

The before/after smoke comparison returned identical ordered IDs for happy movie, series and mixed requests, all in semantic mode. No model weights, embeddings, scoring weights or ranking logic were changed. This is a regression smoke check, not a new labeled accuracy study. Quantization was considered and deferred pending representative relevance evaluation. ONNX CPU inference is already in use.

For a future experiment, [ONNX Runtime recommends dynamic quantization](https://onnxruntime.ai/docs/performance/model-optimizations/quantization.html) for transformers. Create a separate INT8 model offline and compare peak RSS, latency and labeled relevance against the existing model. Query-only quantization can change similarity against the existing vectors. Rebuild and validate embeddings if switching the catalog encoder. No quantized model was deployed or measured here.

Backend tests passed 175 with one skipped because the test checks the default local artifact paths. Frontend tests passed 12, and lint and production build passed. Linux deployment and live hosting have not been verified. For local profiling install `psutil` in a development environment and run from `backend` with `PYTHONPATH=.` and the catalog paths configured.

```bash
python scripts/profile_deployment.py
```

Render free services spin down after 15 minutes idle and can take about a minute to wake. Frontend requests allow longer waits and display a loading state. Free services have ephemeral filesystems and no persistent disk. See [Render free services](https://render.com/docs/free), [Render disks](https://render.com/docs/disks) and [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite).
