import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import catalog  # noqa: E402
from analyze_dataset import profile_file  # noqa: E402


def test_discover(tmp_path):
    (tmp_path / "labels.csv").write_text("id,genre\n1,Drama\n")
    nested = tmp_path / "tables"
    nested.mkdir()
    chosen = nested / "new-name.CSV"
    chosen.write_text("id,name,first_air_date\n2,Show,2010-01-01\n")
    assert catalog.discover(tmp_path, "series") == [chosen]
    with pytest.raises(ValueError):
        catalog.discover(tmp_path, "movies")


@pytest.mark.parametrize("body", ["", "1,,Drama\n", "1,Title,Drama,extra\n"])
def test_invalid_csv(tmp_path, body):
    path = tmp_path / "a.csv"
    path.write_text("id,title,genres\n" + body)
    with pytest.raises(ValueError):
        catalog.validate(path, "movies")


def test_cross_chunk_duplicates_and_missing(tmp_path):
    path = tmp_path / "a.csv"
    path.write_text("id,title,genres,overview\n1,A,Drama,\n2,B,,hello\n1,A,Drama,\n")
    p = profile_file(path, 1)
    assert (p["rows"], p["duplicate_rows"], p["duplicate_ids"]) == (3, 1, 1)
    assert p["missing"]["overview"] == 2
    assert p["available"]["poster"] is None
    assert p["distributions"]["genres"] == {"Drama": 2}


def test_interrupted_refresh_preserves_current(tmp_path, monkeypatch):
    source = tmp_path / "versions/1"
    source.mkdir(parents=True)
    (source / "a.csv").write_text("id,title,genres\n1,A,Drama\n")
    raw = tmp_path / "raw"
    monkeypatch.setattr(catalog, "license_info", lambda kind: "test")
    m = catalog.acquire("movies", raw, download=lambda *a, **kw: source)

    def interrupted(*a, **kw):
        raise ConnectionError("interrupted")

    with pytest.raises(RuntimeError):
        catalog.acquire("movies", raw, True, interrupted, attempts=1)
    (source / "a.csv").write_text("id,title,genres\n")
    with pytest.raises(RuntimeError):
        catalog.acquire("movies", raw, True, lambda *a, **kw: source, attempts=1)
    assert catalog.acquire("movies", raw, download=interrupted) == m


def test_retry_then_publish_multiple_catalogs(tmp_path, monkeypatch):
    source = tmp_path / "versions/2"
    source.mkdir(parents=True)
    for part in ["one.csv", "two.csv"]:
        (source / part).write_text("id,title,overview\n1,Title,Description\n")
    calls = []

    def download(handle, force_download):
        calls.append(force_download)
        if len(calls) == 1:
            raise ConnectionError("transfer interrupted")
        return source

    monkeypatch.setattr(catalog.time, "sleep", lambda _: None)
    monkeypatch.setattr(catalog, "license_info", lambda _: "test")
    manifest = catalog.acquire("movies", tmp_path / "raw", download=download)
    assert calls == [False, True]
    assert [entry["path"] for entry in manifest["files"]] == ["one.csv", "two.csv"]
