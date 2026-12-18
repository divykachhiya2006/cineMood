# CineMood API Contract

Base path: `/api/v1` (default local server: `http://127.0.0.1:8000/api/v1`).

All catalog metadata is served from the local prepared SQLite database (`backend/data/cinemood.sqlite3`). The API makes **no** runtime calls to the TMDB API, requires no external API keys, and executes SQLite queries and CPU-bound ONNX/TF-IDF inference off the FastAPI asyncio event loop.

## Cross-Cutting Conventions

- **CORS**: Exact origin allowlist configured via `CINEMOOD_CORS_ORIGINS` (default `["http://localhost:5173", "http://127.0.0.1:5173"]`), `GET` and `POST` only, `allow_credentials=False`.
- **Compound Content Identifiers**: Every title uses an unambiguous compound identifier `<media_type>:<source_id>`, matching `^(movie|series):[1-9][0-9]*$` (for example, `"movie:11"` or `"series:201"`). Plain numeric IDs are rejected with HTTP `422`.
- **Privacy**: Personal mood descriptions and free-text queries are **not** stored in server logs by default. Logs record only operational metrics (`mode`, `eligible`, `returned`, `surprise`, `duration_ms`, `has_query`, `query_length`). Debug mood logging requires both `CINEMOOD_ENVIRONMENT=development` and `CINEMOOD_LOG_MOOD_QUERIES=true`.
- **Images**: Relative movie image paths are formatted into responsive TMDB CDN sets. Series posters use TVMaze's static image URLs as permitted by its API; series backdrops are unavailable. No trailer or streaming-provider claims are included.
- **Series provenance**: `series:<id>` contains a TVMaze show ID, and series responses include `source_url` for attribution. Series metadata is adapted from TVMaze under CC BY-SA 4.0; its public show index provides no vote count, so series ratings and weighted ratings are null.

---

## 1. Liveness Check

### `GET /api/v1/health`

Cheap liveness probe. Does not load the SQLite catalog, embeddings, or ML model.

**Response `200 OK`**

```json
{
  "status": "ok",
  "service": "cinemood-api",
  "version": "0.1.0"
}
```

---

## 2. Readiness Check

### `GET /api/v1/ready`

Reports whether the local SQLite catalog and local semantic model/embedding artifacts are available without triggering heavy model downloads or request-time encoding.

- **`200 OK` (`status: "ready"`)**: SQLite catalog, ONNX MiniLM model files, and compatible embedding snapshot are available (`recommendation_mode: "semantic"`).
- **`200 OK` (`status: "degraded"`)**: SQLite catalog is available, but semantic model files or embeddings are missing/stale (`recommendation_mode: "tfidf"`, `model_available: false` or `embeddings_available: false`). Recommendations remain available via the sparse TF-IDF fallback.
- **`503 Service Unavailable` (`status: "unavailable"`)**: SQLite catalog is missing, unreadable, or empty (`ready: false`, `catalog_available: false`).

**Response `200 OK` (Semantic ready)**

```json
{
  "status": "ready",
  "ready": true,
  "service": "cinemood-api",
  "version": "0.1.0",
  "recommendation_mode": "semantic",
  "catalog_available": true,
  "model_available": true,
  "embeddings_available": true,
  "catalog_counts": {
    "movie": 20000,
    "series": 5000
  },
  "total_titles": 25000,
  "warnings": [],
  "detail": null
}
```

**Response `200 OK` (Degraded / Model fallback)**

```json
{
  "status": "degraded",
  "ready": true,
  "service": "cinemood-api",
  "version": "0.1.0",
  "recommendation_mode": "tfidf",
  "catalog_available": true,
  "model_available": false,
  "embeddings_available": false,
  "catalog_counts": {
    "movie": 20000,
    "series": 5000
  },
  "total_titles": 25000,
  "warnings": [
    "Local MiniLM model directory is missing; TF-IDF fallback active."
  ],
  "detail": "Semantic model unavailable; using TF-IDF fallback."
}
```

---

## 3. Preference Options

### `GET /api/v1/preferences/options`

Builds selectable preference controls dynamically from the local SQLite catalog (plus configured mood and runtime presets).

**Response `200 OK`**

```json
{
  "moods": [
    { "value": "happy", "label": "Happy", "count": null },
    { "value": "sad", "label": "Sad", "count": null },
    { "value": "romantic", "label": "Romantic", "count": null },
    { "value": "stressed", "label": "Stressed", "count": null },
    { "value": "bored", "label": "Bored", "count": null },
    { "value": "adventurous", "label": "Adventurous", "count": null },
    { "value": "nostalgic", "label": "Nostalgic", "count": null },
    { "value": "curious", "label": "Curious", "count": null }
  ],
  "media_types": [
    { "value": "both", "label": "Both", "count": 25000 },
    { "value": "movie", "label": "Movie", "count": 20000 },
    { "value": "series", "label": "Series", "count": 5000 }
  ],
  "watching_with": [
    { "value": "alone", "label": "Alone", "count": null },
    { "value": "friends", "label": "Friends", "count": null },
    { "value": "family", "label": "Family", "count": null },
    { "value": "partner", "label": "Partner", "count": null }
  ],
  "languages": [
    { "value": "en", "label": "English", "count": 10184 },
    { "value": "ja", "label": "Japanese", "count": 1602 },
    { "value": "hi", "label": "Hindi", "count": 417 },
    { "value": "gu", "label": "Gujarati", "count": 235 }
  ],
  "runtime_options": [
    { "value": null, "label": "Any length" },
    { "value": 45, "label": "Under 45 min" },
    { "value": 90, "label": "Under 90 min" },
    { "value": 120, "label": "Up to 2 hours" },
    { "value": 150, "label": "Up to 2.5 hours" }
  ],
  "genres": [
    { "value": "action", "label": "Action", "count": 3200 },
    { "value": "comedy", "label": "Comedy", "count": 5400 }
  ],
  "total_titles": 25000
}
```

**Errors**: `503 Service Unavailable` when the SQLite catalog is missing or empty.

---

## 4. Recommendations

### `POST /api/v1/recommendations`

Interprets viewing situation, mood, and explicit filters, enforces hard constraints prior to ranking, and returns up to `limit` diverse recommendations with grounded explanations. Falls back automatically to `"tfidf"` when semantic artifacts or the local encoder are unavailable.

**Request Body**

```json
{
  "query": "I had a stressful day and want something funny",
  "mood": "stressed",
  "watching_with": "friends",
  "media_type": "both",
  "language": null,
  "max_runtime": null,
  "excluded_genres": [],
  "exclude_ids": [],
  "limit": 8,
  "surprise": false
}
```

**Request Fields & Validation**

| Field | Type | Constraints / Notes |
| --- | --- | --- |
| `query` | `string \| null` | Optional situation/mood text, max 2000 chars, no control chars |
| `mood` | `string \| null` | Supported mood key/synonym (`happy`, `sad`, `stressed`, `lonely`, `bored`, `curious`, `nostalgic`, `adventurous`, `romantic`, `tired`) |
| `watching_with` | `"alone" \| "family" \| "friends" \| "partner" \| null` | Case-insensitive |
| `media_type` | `"movie" \| "series" \| "both" \| null` | `"both"` yields to unambiguous single format in `query` |
| `language` | `string \| null` | ISO 639-1/2 code (`"hi"`, `"en"`) or supported language name (`"Hindi"`) |
| `max_runtime` | `integer \| null` | `1..1440` inclusive whole minutes (`movie_runtime` or `episode_runtime`) |
| `preferred_genres` | `string[] \| null` | Optional explicit genre preferences (max 32) |
| `excluded_genres` | `string[] \| null` | Hard-filtered genres (max 32) |
| `excluded_themes` | `string[] \| null` | Hard-filtered theme keywords (max 32) |
| `exclude_ids` | `string[]` | Unambiguous compound IDs `^(movie\|series):[1-9][0-9]*$`, max 500 |
| `limit` | `integer` | `1..8`, default `8` |
| `surprise` | `boolean` | Enables seeded discovery inside the eligible pool, default `false` |
| `seed` | `integer` | `0..2147483647`, default `42` |

Legacy compatibility fields (`text`, `controls`, `displayed`, `available_ids`, `include_references`) remain accepted; unknown fields (`extra="forbid"`) and empty requests lacking any text, mood, preference filter, or `surprise=true` return HTTP `422`.

**Response `200 OK`**

```json
{
  "mode": "semantic",
  "heading": "Lighthearted laughs to shake off a stressful day.",
  "parsed_preferences": {
    "mood": "stressed",
    "desired_emotions": ["funny"],
    "situation": ["after a stressful day"],
    "watching_with": "friends",
    "media_type": "both",
    "language": null,
    "language_name": null,
    "max_runtime": null,
    "preferred_genres": [],
    "excluded_genres": [],
    "excluded_themes": [],
    "reference_titles": [],
    "semantic_query": "funny; after a stressful day",
    "surprise": false,
    "intent_mode": "rules",
    "uncertainty": []
  },
  "intent": { "...": "..." },
  "eligible": 20000,
  "filtered": {},
  "warnings": [],
  "results": [
    {
      "id": "movie:529414",
      "media_type": "movie",
      "source_id": 529414,
      "source_url": null,
      "title": "Example Title",
      "overview": "...",
      "genres": ["comedy"],
      "release_date": "2020-07-10",
      "release_year": 2020,
      "rating": 7.4,
      "vote_count": 320,
      "runtime": 98,
      "movie_runtime": 98,
      "episode_runtime": null,
      "original_language": "en",
      "language": "en",
      "language_name": "English",
      "poster_path": "/examplePoster.jpg",
      "backdrop_path": "/exampleBackdrop.jpg",
      "poster": {
        "path": "/examplePoster.jpg",
        "url": "https://image.tmdb.org/t/p/w500/examplePoster.jpg",
        "sizes": {
          "w185": "https://image.tmdb.org/t/p/w185/examplePoster.jpg",
          "w342": "https://image.tmdb.org/t/p/w342/examplePoster.jpg",
          "w500": "https://image.tmdb.org/t/p/w500/examplePoster.jpg",
          "w780": "https://image.tmdb.org/t/p/w780/examplePoster.jpg"
        }
      },
      "backdrop": {
        "path": "/exampleBackdrop.jpg",
        "url": "https://image.tmdb.org/t/p/w1280/exampleBackdrop.jpg",
        "sizes": {
          "w300": "https://image.tmdb.org/t/p/w300/exampleBackdrop.jpg",
          "w780": "https://image.tmdb.org/t/p/w780/exampleBackdrop.jpg",
          "w1280": "https://image.tmdb.org/t/p/w1280/exampleBackdrop.jpg"
        }
      },
      "reason": "Catalog tags suggest funny themes; Heuristic tags align with watching with friends, after a stressful day.",
      "explanation": "Catalog tags suggest funny themes; Heuristic tags align with watching with friends, after a stressful day.",
      "debug": {
        "components": { "semantic": 0.52, "mood": 0.85, "situation": 0.72, "quality": 0.71 },
        "weights": { "semantic": 0.35, "mood": 0.25, "situation": 0.2, "quality": 0.1 },
        "penalty": 0.0,
        "score": 0.68
      }
    }
  ]
}
```

**Errors**:
- `422 Unprocessable Entity`: Invalid field values, ambiguous IDs in `exclude_ids`, overlong text, control characters, or empty request with no search signal.
- `503 Service Unavailable`: SQLite catalog unavailable or changed since engine initialization.

---

## 5. Content Details

### `GET /api/v1/content/{media_type}/{source_id}`

Returns full local SQLite catalog metadata and derived heuristic tags for a single movie or series.

- `media_type`: `"movie"` or `"series"`
- `source_id`: positive integer (`1..9007199254740991`)

**Response `200 OK`**

```json
{
  "id": "movie:11",
  "media_type": "movie",
  "source_id": 11,
  "source_url": null,
  "title": "Star Wars",
  "overview": "...",
  "genres": ["adventure", "action", "science fiction"],
  "keywords": ["android", "galaxy", "rebellion"],
  "release_date": "1977-05-25",
  "release_year": 1977,
  "status": "released",
  "rating": 8.204,
  "vote_count": 19155,
  "weighted_rating": 8.201,
  "runtime": 121,
  "movie_runtime": 121,
  "episode_runtime": null,
  "original_language": "en",
  "language_name": "English",
  "poster_path": "/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
  "backdrop_path": "/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
  "poster": {
    "path": "/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
    "url": "https://image.tmdb.org/t/p/w500/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
    "sizes": {
      "w185": "https://image.tmdb.org/t/p/w185/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
      "w342": "https://image.tmdb.org/t/p/w342/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
      "w500": "https://image.tmdb.org/t/p/w500/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg",
      "w780": "https://image.tmdb.org/t/p/w780/6FfCtAuVAW8XJjZ7eWeLibRLWTw.jpg"
    }
  },
  "backdrop": {
    "path": "/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
    "url": "https://image.tmdb.org/t/p/w1280/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
    "sizes": {
      "w300": "https://image.tmdb.org/t/p/w300/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
      "w780": "https://image.tmdb.org/t/p/w780/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
      "w1280": "https://image.tmdb.org/t/p/w1280/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg"
    }
  },
  "family_suitability": "unknown",
  "emotions": { "adventurous": 0.9 },
  "situations": { "weekend entertainment": 0.675 }
}
```

**Errors**:
- `404 Not Found`: Content ID not present in the local SQLite catalog.
- `422 Unprocessable Entity`: Invalid `media_type` or non-positive `source_id`.
- `503 Service Unavailable`: SQLite catalog unavailable.

---

## 6. Standalone Intent Parsing

### `POST /api/v1/intent`

Parses natural-language viewing text and optional UI `controls` into a structured `Intent` object. See [NLP engine](nlp-engine.md) for rule precedence and prototype details.
