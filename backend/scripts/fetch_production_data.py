"""Fetch a pinned release archive during build. Never run during API startup."""

import hashlib
import http.client
import json
import os
import shutil
import sqlite3
import sys
import tempfile
import urllib.request
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1] / "data"


def clean_catalog(folder):
    sys.path.insert(0, str(ROOT.parent))
    from app.catalog_exclusions import prune
    from app.recommender.artifacts import build

    database = folder / "cinemood.sqlite3"
    with closing(sqlite3.connect(database.as_uri() + "?mode=rw", uri=True)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        removed = prune(db)
    if removed:
        build(database=database, folder=folder / "embeddings")


def install_feedback_model():
    """Fetch the pinned aggregate model with the existing server-only connection."""
    url = os.environ.get("CINEMOOD_FEEDBACK_API_URL", "")
    key = os.environ.get("CINEMOOD_FEEDBACK_API_KEY", "")
    if not url and not key:
        print("Feedback storage disabled")
        return
    from urllib.parse import urlsplit

    host = urlsplit(url)
    if host.scheme != "https" or not host.hostname or not key:
        raise SystemExit("Invalid feedback storage configuration")
    with closing(http.client.HTTPSConnection(host.hostname, timeout=30)) as client:
        client.request(
            "GET",
            "/rest/v1/cinemood_models?release=eq.v5.0&select=model",
            headers={"apikey": key, "Authorization": f"Bearer {key}"},
        )
        response = client.getresponse()
        if response.status != 200:
            raise SystemExit(f"Feedback model unavailable (HTTP {response.status})")
        [record] = json.load(response)
    model = record["model"]
    if model["version"] != 5 or len(model["genres"]) != 15 or model["neighbors"]:
        raise SystemExit("Unexpected V5.0 feedback model")
    (ROOT / "v5-model.json").write_text(json.dumps(model, allow_nan=False), encoding="utf8")


def main():
    url = os.environ.get("CINEMOOD_DATA_URL", "")
    dataset = os.environ.get("CINEMOOD_HF_DATASET", "")
    expected = os.environ.get("CINEMOOD_DATA_SHA256", "").lower()
    if len(expected) != 64:
        raise SystemExit("Set CINEMOOD_DATA_SHA256")
    with tempfile.TemporaryDirectory() as temp:
        archive = Path(temp) / "release.zip"
        try:
            if dataset:
                from huggingface_hub import hf_hub_download

                token = os.environ.get("HF_TOKEN", "")
                if not token:
                    raise ValueError("Missing token")
                archive = Path(
                    hf_hub_download(
                        repo_id=dataset,
                        repo_type="dataset",
                        filename="cinemood-production.zip",
                        token=token,
                        local_dir=temp,
                    )
                )
            else:
                if not url.startswith("https://"):
                    raise ValueError("Missing HTTPS URL")
                with (
                    urllib.request.urlopen(url, timeout=120) as response,
                    archive.open("wb") as out,
                ):
                    shutil.copyfileobj(response, out)
        except Exception:
            raise SystemExit("Could not download production data") from None
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise SystemExit("Production data checksum mismatch")
        with zipfile.ZipFile(archive) as bundle:
            for entry in bundle.infolist():
                path = PurePosixPath(entry.filename)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in entry.filename
                    or not path.parts
                    or path.parts[0] not in {"cinemood.sqlite3", "embeddings", "models"}
                ):
                    raise SystemExit("Invalid production archive path")
            ROOT.mkdir(parents=True, exist_ok=True)
            bundle.extractall(ROOT)
    clean_catalog(ROOT)
    install_feedback_model()
    print("Production data installed")


if __name__ == "__main__":
    main()
