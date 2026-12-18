# Viva questions and answers

1. **What problem does CineMood solve?** It translates emotional and contextual viewing needs into ranked movie and series suggestions.
2. **Why is the system content based?** It uses catalog text and metadata rather than a user interaction history.
3. **Why use natural language?** It lets a viewer express a situation directly instead of selecting many abstract genres.
4. **What is the role of the intent parser?** It extracts mood, emotions, situations, filters, reference titles and uncertainty.
5. **What happens before scoring?** Adult records, media type, language, runtime, exclusions and displayed IDs are filtered.
6. **Why are hard filters applied first?** A ranking score must never reintroduce a title that violates an explicit constraint.
7. **What is MiniLM used for?** It encodes the query and catalog semantic text into comparable vectors.
8. **Why are embeddings generated offline?** It avoids model downloads and catalog encoding during API requests.
9. **What is cosine similarity?** It measures the angle agreement between normalized query and catalog vectors.
10. **Why is TF-IDF included?** It provides a transparent degraded mode when semantic artifacts are absent.
11. **What is hybrid scoring?** It combines semantic, emotion, situation, genre and quality components.
12. **What is the Bayesian rating formula?** Weighted rating is (votes times rating plus prior strength times mean) divided by votes plus prior strength.
13. **Why use a prior?** It reduces unstable rankings caused by a small number of votes.
14. **What is MMR?** Maximal marginal relevance balances score quality against similarity to already selected titles.
15. **How are duplicates removed?** Titles are normalized and only one normalized title is selected.
16. **How are reference titles handled?** Exact catalog matches can contribute semantic evidence and are excluded from recommendations by default.
17. **What does Surprise me do?** It samples seeded exploration from the strongest eligible candidates and preserves session exclusions.
18. **Why use SQLite?** It is portable, transactional, sufficient for a read-heavy prepared catalog and needs no separate database server.
19. **How is SQLite protected?** Runtime reads use read-only connections and parameterized queries.
20. **Why is FastAPI suitable?** It provides typed validation, OpenAPI documentation and a small asynchronous HTTP layer.
21. **Why use a threadpool for recommendations?** CPU and SQLite work must not block the async event loop.
22. **What is the difference between health and readiness?** Health reports liveness. Readiness checks catalog, model and embedding availability.
23. **What happens when images are missing?** The frontend displays an accessible poster fallback with title and year.
24. **What does CORS protect?** It restricts which browser origins may call the API. It is not authentication.
25. **Where are credentials stored?** Kaggle credentials are used only during offline acquisition and never enter frontend variables.
26. **Why are VITE variables public?** Vite embeds them into browser JavaScript, so they cannot hold secrets.
27. **How is data refreshed?** New snapshots are acquired, validated, processed, built into SQLite and embedded before publication.
28. **What is atomic publication?** A new temporary artifact replaces the active pointer only after validation succeeds.
29. **What are the current dataset counts?** 20,000 movies and 5,000 TVMaze series.
30. **What was the holdout constraint rate?** It was 1.000 across the authored holdout scenarios.
31. **Does that prove recommendation accuracy?** No. The scenarios use authored expectations and human relevance labels are pending.
32. **What was measured hybrid latency?** Mean 1.307 seconds and observed p95 3.252 seconds.
33. **What is the memory limitation?** Evaluation observed approximately 750.6 MiB RSS with the semantic engine.
34. **Why is family suitability unknown?** Source metadata does not certify age suitability, so the system does not invent that claim.
35. **What is the main future improvement?** Collect independent human judgments and tune the model against relevance rather than heuristic proxies.
