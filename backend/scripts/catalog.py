"""Shared local catalog storage. Acquisition is only initiated by the CLI."""

import csv
import hashlib
import json
import shutil
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
SOURCES = {
    "movies": "asaniczka/tmdb-movies-dataset-2023-930k-movies",
    "series": "TVMaze public show index",
}
TITLE = {"movies": {"title", "original_title"}, "series": {"name", "original_name", "title"}}
SIGNALS = {
    "genres",
    "overview",
    "release_date",
    "first_air_date",
    "vote_average",
    "original_language",
    "poster_path",
    "keywords",
}


def discover(folder, kind):
    selected = []
    for path in sorted(folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".csv":
            continue
        with path.open(encoding="utf-8-sig", newline="") as stream:
            header = next(csv.reader(stream, strict=True), [])
        names = {name.strip().lower() for name in header}
        if "id" in names and names & TITLE[kind] and names & SIGNALS:
            if len(names) != len(header) or "" in names:
                raise ValueError(f"Ambiguous columns in {path.name}")
            selected.append(path)
    if not selected:
        raise ValueError(f"No {kind} catalog CSV found under {folder}")
    return selected


def validate(path, kind):
    csv.field_size_limit(32 * 1024 * 1024)
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        columns = next(rows)
        names = [name.strip().lower() for name in columns]
        identity = names.index("id")
        titles = [names.index(key) for key in TITLE[kind] if key in names]
        count = usable = 0
        for row in rows:
            if not row:
                continue
            if len(row) != len(columns):
                raise ValueError(f"{path.name} line {rows.line_num}: unexpected field count")
            count += 1
            usable += bool(row[identity].strip().isdigit() and any(row[i].strip() for i in titles))
        if not usable:
            raise ValueError(f"{path.name} contains no usable title and ID pairs")
    return count


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def active(folder):
    manifest = json.loads((folder / "current.json").read_text(encoding="utf8"))
    if not manifest["files"]:
        raise ValueError("Empty manifest")
    for entry in manifest["files"]:
        path = folder / manifest["snapshot"] / entry["path"]
        if digest(path) != entry["sha256"]:
            raise ValueError(f"Checksum mismatch in {path.name}")
    return manifest


def acquire(kind, raw=RAW, refresh=False, download=None, attempts=3):
    if kind == "series":
        raise ValueError("Use acquire_tvmaze.acquire for the TVMaze series source")
    folder = raw / kind
    folder.mkdir(parents=True, exist_ok=True)
    if not refresh:
        try:
            previous = active(folder)
        except (OSError, ValueError, KeyError):
            pass
        else:
            print(f"Reusing {kind} version {previous['version']}", flush=True)
            return previous
    if download is None:
        import kagglehub

        download = kagglehub.dataset_download
    for attempt in range(1, attempts + 1):
        try:
            print(f"Downloading {kind} (attempt {attempt}/{attempts})", flush=True)
            source = Path(download(SOURCES[kind], force_download=refresh or attempt > 1))
            version = source.name if source.parent.name == "versions" else None
            if not version or not version.isdigit():
                raise ValueError("Expected a versioned KaggleHub cache directory")
            with tempfile.TemporaryDirectory(dir=folder) as staging:
                stage = Path(staging)
                payload = stage / "files"
                entries = []
                for src in discover(source, kind):
                    rel = src.relative_to(source)
                    dst = payload / rel
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(src, dst)
                    print(f"Validating {rel}", flush=True)
                    entries.append(
                        {
                            "path": rel.as_posix(),
                            "bytes": dst.stat().st_size,
                            "rows": validate(dst, kind),
                            "sha256": digest(dst),
                        }
                    )
                snapshot = f"v{version}-{uuid.uuid4().hex}"
                manifest = {
                    "source": SOURCES[kind],
                    "version": version,
                    "snapshot": snapshot,
                    "downloaded_at": datetime.now(UTC).isoformat(),
                    "license": license_info(kind),
                    "files": entries,
                }
                pointer = stage / "current.json"
                pointer.write_text(json.dumps(manifest, indent=2), encoding="utf8")
                payload.rename(folder / snapshot)
                pointer.replace(folder / "current.json")
                return manifest
        except Exception as exc:
            response = getattr(exc, "response", None)
            if getattr(response, "status_code", None) in (401, 403) or any(
                s in str(exc).lower()
                for s in ("403", "401", "unauthorized", "forbidden", "permission denied")
            ):
                raise RuntimeError(
                    f"Kaggle denied access to {SOURCES[kind]}. Verify the handle "
                    'and account access, then run python -c "import kagglehub; '
                    'kagglehub.login()" and retry.'
                ) from None
            if attempt == attempts:
                raise RuntimeError(
                    f"{SOURCES[kind]} failed ({type(exc).__name__}): "
                    f"{str(exc).splitlines()[0][:240]}"
                ) from None
            time.sleep(2 ** (attempt - 1))


def license_info(kind):
    import httpx

    try:
        response = httpx.get(
            "https://www.kaggle.com/api/v1/datasets/view/" + SOURCES[kind],
            timeout=12,
            follow_redirects=True,
        )
        response.raise_for_status()
        return response.json().get("licenseName") or "Unspecified on Kaggle"
    except (httpx.HTTPError, ValueError):
        return "Unverified — consult Kaggle dataset metadata"
