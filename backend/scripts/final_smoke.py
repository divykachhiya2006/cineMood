"""Run production-path API smoke journeys against a local prepared catalog."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fastapi.testclient import TestClient

from app.main import create_app


def run() -> None:
    checks: list[tuple[str, bool]] = []
    with TestClient(create_app()) as client:
        checks.append(("health", client.get("/api/v1/health").status_code == 200))
        checks.append(("readiness", client.get("/api/v1/ready").status_code == 200))
        checks.append(
            (
                "mood-only",
                bool(
                    client.post("/api/v1/recommendations", json={"mood": "happy"}).json()["results"]
                ),
            )
        )
        natural = client.post(
            "/api/v1/recommendations",
            json={"query": "I want something funny and comforting after a long day"},
        )
        checks.append(("natural-language", natural.status_code == 200))
        checks.append(
            (
                "Hindi family comedy",
                client.post(
                    "/api/v1/recommendations",
                    json={
                        "query": "Hindi comedy",
                        "language": "hi",
                        "watching_with": "family",
                    },
                ).status_code
                == 200,
            )
        )
        checks.append(
            (
                "movie under 90",
                all(
                    item["runtime"] is not None and item["runtime"] <= 90
                    for item in client.post(
                        "/api/v1/recommendations",
                        json={"media_type": "movie", "max_runtime": 90},
                    ).json()["results"]
                ),
            )
        )
        series = client.post("/api/v1/recommendations", json={"media_type": "series"})
        checks.append(("series", series.status_code == 200))
        excluded = client.post(
            "/api/v1/recommendations",
            json={"mood": "happy", "excluded_genres": ["horror"]},
        ).json()
        checks.append(
            (
                "genre-exclusion",
                all("horror" not in item["genres"] for item in excluded["results"]),
            )
        )
        first_ids = [item["id"] for item in excluded["results"]]
        refreshed = client.post(
            "/api/v1/recommendations",
            json={"mood": "happy", "exclude_ids": first_ids},
        ).json()
        checks.append(
            (
                "different-picks",
                not set(first_ids) & {item["id"] for item in refreshed["results"]},
            )
        )
        reference = client.post(
            "/api/v1/recommendations",
            json={"query": "something like Lightyear"},
        )
        checks.append(("reference-title", reference.status_code == 200))
        checks.append(
            (
                "surprise",
                client.post(
                    "/api/v1/recommendations",
                    json={"surprise": True, "seed": 42},
                ).status_code
                == 200,
            )
        )
        movie_results = natural.json()["results"]
        if movie_results:
            item = movie_results[0]
            checks.append(
                (
                    "movie-details",
                    client.get(f"/api/v1/content/movie/{item['source_id']}").status_code == 200,
                )
            )
        else:
            checks.append(("movie-details", False))
        if series.json()["results"]:
            item = series.json()["results"][0]
            checks.append(
                (
                    "series-details",
                    client.get(f"/api/v1/content/series/{item['source_id']}").status_code == 200,
                )
            )
        empty = client.post(
            "/api/v1/recommendations",
            json={"media_type": "series", "language": "xx"},
        )
        checks.append(("empty-or-validation", empty.status_code in {200, 422}))
        checks.append(
            (
                "missing-images-contract",
                all("poster" in item and "backdrop" in item for item in natural.json()["results"]),
            )
        )
        checks.append(
            (
                "conflicting-preferences",
                client.post(
                    "/api/v1/recommendations",
                    json={
                        "preferred_genres": ["comedy"],
                        "excluded_genres": ["comedy"],
                    },
                ).status_code
                == 200,
            )
        )

    failed = [name for name, passed in checks if not passed]
    for name, passed in checks:
        print(f"{'PASS' if passed else 'FAIL'} {name}")
    if failed:
        raise SystemExit(f"Smoke failures: {', '.join(failed)}")
    print(f"Passed {len(checks)} production-path API journeys.")


if __name__ == "__main__":
    run()
