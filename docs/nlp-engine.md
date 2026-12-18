# Emotional intent and NLP

## Viewing experience

The parser separates the viewer's current feeling from the experience they request.
For example, “I feel sad but want an exciting adventure in space” records sadness
as the current mood and prioritizes excitement and adventure for retrieval.
Explicit controls take precedence over inferred preferences. Local negation rules
separate exclusions from positive requests. Complex negation can remain ambiguous.

## Configuration

`backend/config/experiences.json` contains emotional categories, descriptive
prototypes, mood descriptions and contextual descriptions. Edit it to adjust
the vocabulary. The categories cover adventure, exploration, survival, excitement,
comfort, humor, hope, inspiration, romance, nostalgia, suspense, mystery,
relaxation, emotional depth, intellectual curiosity, fantasy, discovery,
friendship and personal growth through the corresponding category names.
The parser expands desired labels with prototype sentences and retains positive
free text. Explicit genres and language remain structured constraints.

The existing rule and synonym configuration lives in `config/intent.json`.
Contexts include exams, stressful days, breakups, companions, late nights,
weekends and motivation. Context descriptions supplement requests without an
explicit desired emotion. A finite English and Hinglish vocabulary limits coverage.

## Title evidence

Each title retains multiple heuristic emotional attributes derived from its
overview, genres and keywords. In semantic mode, the engine compares its existing
catalog vector with each requested category's prototype vectors. The highest
positive cosine is blended equally with the stored heuristic attribute.
These values are ranking evidence and carry no verified emotional classification.
Missing keywords reduce available evidence. If semantic inference is unavailable,
the engine uses the stored attributes and reports the retrieval fallback where applicable.

Prototype vectors and per-category similarities are cached locally per process.
The encoder uses the pinned CPU MiniLM ONNX model. No paid API is required.
Catalog embeddings retain their existing text and schema, so this change requires
no catalog rebuild or embedding regeneration. Restart workers after editing
configuration. Changing catalog semantic text still requires rebuilding artifacts.

## API and testing

Use `POST /api/v1/intent` with text and optional controls to inspect
`current_mood`, `desired_emotions`, `situation` and `semantic_query`.
Run `python -m pytest tests/test_intent.py` from the backend environment.
The semantic integration tests require the local model. Rule fallback works offline.

Prototype scores and blend weights are initial engineering choices. Independent
human relevance judgments are needed to establish improvements in recommendation
quality, especially for series with sparse metadata.
