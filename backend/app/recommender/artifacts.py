"""Offline embedding snapshots and read-only catalog loading."""

import hashlib
import json
import sqlite3
import sys
import tempfile
import uuid
import zipfile
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from app.core.config import BACKEND_ROOT
from app.services.mini_model import MODEL, REVISION, Encoder

DATABASE = BACKEND_ROOT / "data/cinemood.sqlite3"
ARTIFACTS = BACKEND_ROOT / "data/embeddings"
SCHEMA = "semantic_text-v1"


def catalog(path=DATABASE):
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        records = []
        cursor = db.execute("""SELECT t.*,f.weighted_rating,
            f.emotions,f.situations,f.semantic_text,f.family_suitability FROM titles t
            JOIN features f USING(media_type,source_id) ORDER BY media_type,source_id""")
        for record in cursor:
            row = dict(record)
            row["key"] = f"{row['media_type']}:{row['source_id']}"
            for field in ("genres", "keywords"):
                row[field] = [sys.intern(tag) for tag in json.loads(row[field])]
            for field in ("emotions", "situations"):
                row[field] = {
                    sys.intern(key): value for key, value in json.loads(row[field]).items()
                }
            records.append(row)
    return records


def fingerprint(rows):
    # Preserve the exact JSON list bytes without allocating a catalog-sized string.
    digest = hashlib.sha256(b"[")
    for start in range(0, len(rows), 512):
        if start:
            digest.update(b", ")
        batch = json.dumps(rows[start : start + 512], sort_keys=True, ensure_ascii=False)
        digest.update(batch[1:-1].encode())
    digest.update(b"]")
    return digest.hexdigest()


def read_artifact(folder=ARTIFACTS):
    pointer = json.loads((folder / "current.json").read_text())
    if not pointer["snapshot"].isalnum():
        raise ValueError("Invalid snapshot name")
    directory = folder / pointer["snapshot"]
    manifest = json.loads((directory / "manifest.json").read_text())
    with (directory / "vectors.npy").open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    ids = manifest["identifiers"]
    if len(set(ids)) != len(ids) or len(manifest["content_hashes"]) != len(ids):
        raise ValueError("Invalid embedding identities")
    if (
        "mapping_sha256" in manifest
        and manifest["mapping_sha256"]
        != hashlib.sha256(
            json.dumps([ids, manifest["content_hashes"], checksum]).encode()
        ).hexdigest()
    ):
        raise ValueError("Embedding mapping checksum mismatch")
    if checksum != manifest["array_sha256"]:
        raise ValueError("Embedding checksum mismatch")
    vectors = np.load(directory / "vectors.npy", allow_pickle=False, mmap_mode="r")
    if vectors.shape != (len(manifest["identifiers"]), 384) or vectors.dtype != np.float32:
        raise ValueError("Invalid embedding matrix")
    for start in range(0, len(vectors), 512):
        batch = vectors[start : start + 512]
        if not np.isfinite(batch).all() or not np.allclose(
            np.linalg.norm(batch, axis=1), 1, atol=1e-4
        ):
            raise ValueError("Invalid embedding matrix")
    return manifest, vectors


def text_hashes(rows):
    return [hashlib.sha256(row["semantic_text"].encode()).hexdigest() for row in rows]


def compatible(manifest):
    return (manifest["model"], manifest["model_version"], manifest["feature_schema"]) == (
        MODEL,
        REVISION,
        SCHEMA,
    )


def build(
    database=DATABASE, folder=ARTIFACTS, batch_size=32, encoder=None, threads=2, model_path=None
):
    if batch_size < 1:
        raise ValueError("Batch size must be positive")
    rows = catalog(database)
    if not rows:
        raise ValueError("Catalog is empty")
    hashes = text_hashes(rows)
    reused = {}
    try:
        previous, matrix = read_artifact(folder)
        if compatible(previous):
            reused = {
                key: (h, matrix[i])
                for i, (key, h) in enumerate(
                    zip(previous["identifiers"], previous["content_hashes"], strict=True)
                )
            }
    except (OSError, ValueError, KeyError):
        pass
    output = np.empty((len(rows), 384), dtype=np.float32)
    changed = []
    for i, row in enumerate(rows):
        old = reused.get(row["key"])
        if old and old[0] == hashes[i]:
            output[i] = old[1]
        else:
            changed.append(i)
    checkpoints = folder / "checkpoints"
    checkpoints.mkdir(parents=True, exist_ok=True)
    encoded = 0
    for start in range(0, len(changed), batch_size):
        indices = changed[start : start + batch_size]
        signature = hashlib.sha256(
            json.dumps(
                [MODEL, REVISION, SCHEMA, [(rows[i]["key"], hashes[i]) for i in indices]]
            ).encode()
        ).hexdigest()
        checkpoint = checkpoints / (signature + ".npz")
        batch = None
        try:
            with np.load(checkpoint, allow_pickle=False) as archive:
                candidate = archive["vectors"]
            if (
                candidate.shape == (len(indices), 384)
                and candidate.dtype == np.float32
                and np.isfinite(candidate).all()
                and np.allclose(np.linalg.norm(candidate, axis=1), 1, atol=1e-4)
            ):
                batch = candidate
        except (OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile):
            pass
        if batch is None:
            if encoder is None:
                encoder = (
                    Encoder(directory=model_path, threads=threads)
                    if model_path
                    else Encoder(threads=threads)
                )
            batch = np.asarray(
                encoder.encode([rows[i]["semantic_text"] for i in indices]), dtype=np.float32
            )
            if (
                batch.shape != (len(indices), 384)
                or not np.isfinite(batch).all()
                or not np.allclose(np.linalg.norm(batch, axis=1), 1, atol=1e-4)
            ):
                raise ValueError("Encoder returned non-finite or non-normalized embeddings")
            temporary = checkpoints / (signature + ".tmp")
            with temporary.open("wb") as stream:
                np.savez(stream, vectors=batch)
            temporary.replace(checkpoint)
            encoded += len(indices)
        output[indices] = batch
        print(f"Prepared {min(start + batch_size, len(changed))}/{len(changed)}", flush=True)
    if not np.isfinite(output).all() or not np.allclose(
        np.linalg.norm(output, axis=1), 1, atol=1e-4
    ):
        raise ValueError("Encoder returned non-finite or non-normalized embeddings")
    manifest = dict(
        model=MODEL,
        model_version=REVISION,
        feature_schema=SCHEMA,
        dimensions=384,
        identifiers=[r["key"] for r in rows],
        content_hashes=hashes,
        dataset_fingerprint=fingerprint(rows),
        generated_at=datetime.now(UTC).isoformat(),
        encoded=encoded,
        checkpoint_reused=len(changed) - encoded,
        reused=len(rows) - len(changed),
    )
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        stage = Path(tmp) / "snapshot"
        stage.mkdir()
        np.save(stage / "vectors.npy", output, allow_pickle=False)
        with (stage / "vectors.npy").open("rb") as stream:
            manifest["array_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        manifest["mapping_sha256"] = hashlib.sha256(
            json.dumps([manifest["identifiers"], hashes, manifest["array_sha256"]]).encode()
        ).hexdigest()
        (stage / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        name = uuid.uuid4().hex
        stage.rename(folder / name)
        pointer = Path(tmp) / "pointer"
        pointer.write_text(json.dumps({"snapshot": name}))
        pointer.replace(folder / "current.json")
    return manifest
