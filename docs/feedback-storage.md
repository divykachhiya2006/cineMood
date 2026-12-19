# Feedback storage

CineMood sends anonymous recommendation feedback to the backend. The backend
stores append-only events through a Supabase-compatible PostgREST endpoint.
Browser feedback remains available for immediate personalization.

Create the table by running `backend/database/feedback_events.sql` in the
Supabase SQL editor. Then add these variables to the Render backend service.

```text
CINEMOOD_FEEDBACK_API_URL=https://<project-ref>.supabase.co/rest/v1/feedback_events
CINEMOOD_FEEDBACK_API_KEY=<server-side Supabase service key>
```

Keep the service key in Render only. It must never be placed in a `VITE_*`
variable or committed to the repository. The API accepts feedback without
blocking recommendations when these variables are empty or the storage service
is temporarily unavailable.

Each event records the anonymous browser session, recommendation ID, title,
choice, set or clear action, genres, mood, language, query text, and timestamp.
The latest `set` event per session and title can be used for personalization.
Aggregate counts can be used for ranking evaluation and catalog review.
