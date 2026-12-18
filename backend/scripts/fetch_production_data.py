"""Fetch a pinned release archive during build. Never run during API startup."""

import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1] / "data"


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
                archive = Path(hf_hub_download(
                    repo_id=dataset, repo_type="dataset", filename="cinemood-production.zip",
                    token=token, local_dir=temp,
                ))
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
                if (path.is_absolute() or ".." in path.parts or "\\" in entry.filename
                        or not path.parts
                        or path.parts[0] not in {"cinemood.sqlite3", "embeddings", "models"}):
                    raise SystemExit("Invalid production archive path")
            ROOT.mkdir(parents=True, exist_ok=True)
            bundle.extractall(ROOT)
    print("Production data installed")


if __name__ == "__main__":
    main()
