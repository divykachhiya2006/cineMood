"""Interactive inspection of actual recommendations."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.engine import CONFIG, Engine, RecommendationRequest  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query")
    parser.add_argument("--tfidf", action="store_true")
    args = parser.parse_args()
    engine = Engine(force_lexical=args.tfidf, ranking_version=CONFIG["active_version"])
    displayed = []
    previous = ""
    while True:
        query = args.query or input("Situation (quit, /more, /reset): ").strip()
        if query == "quit":
            break
        if query == "/reset":
            displayed = []
            continue
        if query == "/more":
            query = previous
        else:
            displayed = []
        response = engine.recommend(RecommendationRequest(text=query, displayed=displayed))
        print(json.dumps(response, indent=2, ensure_ascii=False))
        displayed.extend(f"{r['media_type']}:{r['source_id']}" for r in response["results"])
        displayed = displayed[-500:]
        previous = query
        if args.query:
            break


if __name__ == "__main__":
    main()
