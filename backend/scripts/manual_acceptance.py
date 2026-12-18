"""Write current top movie and series picks for all eight moods."""

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.engine import Engine, RecommendationRequest  # noqa: E402

MOODS = ("happy", "sad", "romantic", "stressed", "bored", "adventurous", "nostalgic", "curious")


def main():
    label_path = Path(__file__).resolve().parents[1] / "evaluation/final-v2/manual_labels.csv"
    if label_path.exists():
        with label_path.open(encoding="utf-8-sig", newline="") as stream:
            if any(row["human_relevance_rating"] for row in csv.DictReader(stream)):
                raise ValueError(
                    "Manual labels already contain ratings. Archive before regenerating."
                )
    engine = Engine()
    labels = []
    lines = [
        "# Manual mood acceptance",
        "",
        "Rate each title 0 to 3 after reviewing its overview.",
        "",
    ]
    for mood in MOODS:
        for media in ("movie", "series"):
            result = engine.recommend(RecommendationRequest(mood=mood, media_type=media))
            lines.extend(
                [
                    f"## {mood.title()} · {media.title()}",
                    "",
                    "| Rank | Title | Genres | Overview | Rating 0–3 |",
                    "|---:|---|---|---|---:|",
                ]
            )
            for rank, item in enumerate(result["results"], 1):
                overview = item["overview"].replace("|", "/").replace("\n", " ")[:220]
                title = item["title"].replace("|", "/")
                genres = ", ".join(item["genres"])
                lines.append(f"| {rank} | {title} | {genres} | {overview} | |")
                labels.append(
                    {
                        "query_id": f"manual-{mood}-{media}",
                        "user_query": f"Selected {mood} mood and {media}",
                        "selected_mood": mood,
                        "controls": json.dumps({"current_mood": mood, "media_type": media}),
                        "recommended_title": item["title"],
                        "media_type": media,
                        "genres": "|".join(item["genres"]),
                        "overview": item["overview"],
                        "algorithm": "improved_hybrid",
                        "rank": rank,
                        "content_id": item["id"],
                        "human_relevance_rating": "",
                    }
                )
            lines.append("")
    path = Path(__file__).resolve().parents[2] / "docs/manual-mood-review.md"
    path.write_text("\n".join(lines), encoding="utf8")
    label_path.parent.mkdir(parents=True, exist_ok=True)
    with label_path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(labels[0]))
        writer.writeheader()
        writer.writerows(labels)
    print("Wrote manual mood review for", len(MOODS) * 2, "requests.")


if __name__ == "__main__":
    main()
