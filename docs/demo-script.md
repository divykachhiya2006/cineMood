# Five-minute live demonstration

## 0:00–0:30 — Introduce the problem

“CineMood recommends titles from how a viewer feels and what they need. It accepts natural language, mood cards and practical filters.”

Open the home page and point out the local API readiness indicator.

## 0:30–1:20 — Mood journey

Select Happy and submit. Explain that the request becomes a typed API payload. Show the personalized heading, chips, featured result, explanation and poster grid.

## 1:20–2:10 — Natural language and filters

Return home. Enter “Hindi family comedy under 90 minutes.” Open Preferences, choose Movie, Family, Hindi and Under 90 minutes, then submit. Explain that filters are applied before ranking and are never silently relaxed.

## 2:10–2:45 — Details and images

Open a result. Show the native details dialog, metadata, explanation, keywords, source attribution and missing-image fallback behavior.

## 2:45–3:30 — Diversity and surprise

Choose Show different picks and explain displayed-title exclusion. Return home and choose Surprise me. Show that the seed changes and that the session avoids recently displayed IDs.

## 3:30–4:10 — Reliability states

Explain /health versus /ready. If safe for the demo, stop the API and show the honest unavailable state. Restore it and retry. Explain that missing semantic artifacts use TF-IDF and report the degraded mode.

## 4:10–5:00 — Engineering evidence

Show the README setup command, the architecture diagram and the test output. State the measured catalog size, hybrid holdout metrics, latency, memory observation and the limitation that human relevance labels are pending.
