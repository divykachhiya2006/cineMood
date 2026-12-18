import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from build_database import build  # noqa: E402
from catalog import digest  # noqa: E402
from preprocess_dataset import parser, prepare  # noqa: E402
from title_features import items, normalize  # noqa: E402
from validate_catalog import validate  # noqa: E402


def example(**overrides):
    return {
        "id": "1",
        "adult": "False",
        "status": "Released",
        "title": "Morning",
        "release_date": "2001-02-03",
        "overview": "A group of friends returns home for a joyful reunion.",
        "vote_count": "5",
        "vote_average": "8",
        "genres": "Drama, Drama",
        "original_language": "Gujarati",
        "runtime": "90",
        **overrides,
    }


@pytest.mark.parametrize(
    ("overrides", "reason"),
    [
        ({"adult": "True"}, "adult_or_unknown"),
        ({"adult": "maybe"}, "adult_or_unknown"),
        ({"release_date": "2045-01-01"}, "release_date"),
        ({"release_date": "2021-02-29"}, "release_date"),
        ({"status": "Planned"}, "release_status"),
        ({"overview": "N/A"}, "insufficient_overview"),
        ({"title": "---"}, "identity"),
    ],
)
def test_exclusions(overrides, reason):
    assert normalize(example(**overrides), "movies", date(2026, 1, 1)) == (None, reason)


def test_source_normalization():
    row, _ = normalize(example(runtime="-1", vote_average="11"), "movies", date.today())
    assert (row["movie_runtime"], row["rating"], row["language"], row["genres"]) == (
        None,
        None,
        "gu",
        ["drama"],
    )
    assert items("[{'name':'Time Travel'}, {'name':'TIME TRAVEL'}]") == ["time travel"]
    assert items("[__import__('os')]") == []


def test_catalog_roundtrip(tmp_path):
    raw = tmp_path / "raw"
    for kind in ["movies", "series"]:
        folder = raw / kind
        folder.mkdir(parents=True)
        rows = [example(), example(), example(id="2", vote_count="100", vote_average="4")]
        if kind == "series":
            rows = [
                {**r, "status": "Ended", "first_air_date": "2010-01-01", "episode_run_time": "[23]"}
                for r in rows
            ]
        path = folder / "titles.csv"
        pd.DataFrame(rows).to_csv(path, index=False)
        (folder / "current.json").write_text(
            json.dumps(
                {
                    "snapshot": ".",
                    "version": "1",
                    "files": [{"path": path.name, "sha256": digest(path)}],
                }
            )
        )
    args = parser().parse_args(["--as-of", "2025-01-01"])
    out = tmp_path / "prep.jsonl"
    settings = prepare(args, raw, out)
    assert settings["sources"]["movies"]["duplicates"] == 1
    assert settings["sources"]["movies"]["prior"] == 6
    content = out.read_bytes()
    prepare(args, raw, out)
    assert out.read_bytes() == content
    docs = [json.loads(line) for line in out.read_text().splitlines()][:-1]
    for record in docs:
        source = record["source"]
        f = record["derived"]
        assert f["family_suitability"] == "unknown"
        if source["source_id"] == 1:
            assert f["weighted_rating"] == pytest.approx((5 * 8 + 25 * 6) / 30)
        if source["media_type"] == "series":
            assert source["movie_runtime"] is None and source["episode_runtime"] == 23
    db = tmp_path / "catalog.db"
    report = tmp_path / "quality.md"
    assert build(out, db, report) == {"movie": 2, "series": 2}
    out.write_text("{}")
    with pytest.raises(KeyError):
        build(out, db, report)
    assert validate(db) == {"movie": 2, "series": 2}


def test_reserved_places_include_low_vote_languages(tmp_path):
    from title_features import LANGUAGES

    directory = tmp_path / "raw/movies"
    directory.mkdir(parents=True)
    records = [
        example(id=str(i + 1), original_language="en", vote_count="5000", vote_average="9")
        for i in range(200)
    ]
    for language in [*LANGUAGES.values(), "fr"]:
        records.append(
            example(id=str(len(records) + 1), original_language=language, vote_count="0")
        )
    csv = directory / "catalog.csv"
    pd.DataFrame(records).to_csv(csv, index=False)
    (directory / "current.json").write_text(
        json.dumps(
            {"snapshot": ".", "version": "1", "files": [{"path": csv.name, "sha256": digest(csv)}]}
        )
    )
    out = tmp_path / "selected"
    args = parser().parse_args(["--movies", "50"])
    prepare(args, tmp_path / "raw", out)
    selected = [json.loads(line)["source"] for line in out.read_text().splitlines()[:-1]]
    assert len(selected) == 50
    assert {r["language"] for r in selected} == {*LANGUAGES.values(), "fr"}
