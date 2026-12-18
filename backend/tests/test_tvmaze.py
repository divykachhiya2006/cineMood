import json
import sys
from datetime import date
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from acquire_tvmaze import acquire, convert  # noqa: E402
from catalog import active  # noqa: E402
from title_features import normalize  # noqa: E402


def show(**changes):
    return {
        "id": 42,
        "name": "The Quiet Town",
        "type": "Scripted",
        "status": "Running",
        "premiered": "2020-03-01",
        "summary": "<p>Two neighbors uncover secrets in their quiet town before the festival.</p>",
        "genres": ["Drama", "Mystery"],
        "language": "English",
        "averageRuntime": 43,
        "rating": {"average": 8.4},
        "image": {"medium": "https://static.tvmaze.com/uploads/images/medium_portrait/1/1.jpg"},
        **changes,
    }


def test_conversion_preserves_unknown_votes_and_episode_runtime():
    row = convert(show())
    normalized, reason = normalize(row, "series", date(2026, 12, 17))
    assert reason == "eligible"
    assert normalized["source_id"] == 42
    assert normalized["episode_runtime"] == 43
    assert normalized["movie_runtime"] is None
    assert normalized["votes"] is None
    assert normalized["rating"] == 8.4
    assert normalized["poster"].startswith("https://static.tvmaze.com/")
    assert convert(show(type="Talk Show")) is None


def test_download_snapshot_validates_and_preserves_previous_on_failure(tmp_path):
    def first(request):
        page = int(request.url.params["page"])
        if page == 0:
            return httpx.Response(200, json=[show(), show(id=43, name="Another Town")])
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(first)) as client:
        manifest = acquire(
            tmp_path,
            minimum_eligible=2,
            max_pages=2,
            cutoff=date(2026, 12, 17),
            client=client,
            pause=0,
        )
    assert manifest["license"] == "CC BY-SA 4.0"
    assert manifest["eligible_at_download"] == 2
    assert active(tmp_path / "series") == manifest
    rows = (tmp_path / "series" / manifest["snapshot"] / "series.csv").read_text()
    assert "The Quiet Town" in rows and "Another Town" in rows

    def fail(request):
        return httpx.Response(403)

    with httpx.Client(transport=httpx.MockTransport(fail)) as client:
        with pytest.raises(httpx.HTTPStatusError):
            acquire(
                tmp_path,
                refresh=True,
                minimum_eligible=2,
                max_pages=1,
                cutoff=date(2026, 12, 17),
                client=client,
                pause=0,
            )
    assert json.loads((tmp_path / "series/current.json").read_text()) == manifest
