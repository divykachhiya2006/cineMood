"""Lightweight readiness checks without triggering model downloads or request-time encoding."""

import json
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.database.catalog_repo import check_catalog_readiness
from app.recommender.artifacts import SCHEMA
from app.services.mini_model import MODEL, REVISION


def _check_model_files(model_path: Path) -> tuple[bool, str | None]:
    if not model_path.is_dir():
        return False, "Local MiniLM model directory is missing; TF-IDF fallback active."
    if not (model_path / "model.onnx").is_file() or not (model_path / "tokenizer.json").is_file():
        return False, "Local MiniLM model files are incomplete; TF-IDF fallback active."
    return True, None


def _check_embeddings_metadata(
    embeddings_path: Path, expected_count: int
) -> tuple[bool, str | None]:
    pointer_path = embeddings_path / "current.json"
    if not pointer_path.is_file():
        return False, "Semantic embedding index is missing; TF-IDF fallback active."
    try:
        pointer = json.loads(pointer_path.read_text(encoding="utf8"))
        snapshot_dir = embeddings_path / pointer["snapshot"]
        manifest = json.loads((snapshot_dir / "manifest.json").read_text(encoding="utf8"))
        if not (snapshot_dir / "vectors.npy").is_file():
            return False, "Semantic embedding vectors file is missing; TF-IDF fallback active."
        if (
            manifest.get("model"),
            manifest.get("model_version"),
            manifest.get("feature_schema"),
        ) != (MODEL, REVISION, SCHEMA):
            return (
                False,
                "Semantic embeddings do not match pinned model revision; TF-IDF fallback active.",
            )
        if len(manifest.get("identifiers", [])) != expected_count:
            return (
                False,
                "Semantic embeddings are out of sync with catalog size; TF-IDF fallback active.",
            )
    except (OSError, ValueError, KeyError, TypeError):
        return False, "Semantic embedding manifest is unreadable; TF-IDF fallback active."
    return True, None


def evaluate_readiness(
    settings: Settings,
    *,
    loaded_engine: Any = None,
) -> dict[str, Any]:
    """Check catalog availability and local ML/embedding readiness without blocking startup."""
    catalog_ok, counts, catalog_error = check_catalog_readiness(settings.database_path)
    total_titles = sum(counts.values())
    warnings: list[str] = []

    if not catalog_ok:
        return {
            "status": "unavailable",
            "ready": False,
            "service": "cinemood-api",
            "version": "0.1.0",
            "recommendation_mode": None,
            "catalog_available": False,
            "model_available": False,
            "embeddings_available": False,
            "catalog_counts": counts,
            "total_titles": total_titles,
            "warnings": [catalog_error] if catalog_error else ["Catalog unavailable"],
            "detail": catalog_error or "Catalog unavailable",
        }

    model_ok, model_warning = _check_model_files(settings.model_path)
    embeddings_ok, embeddings_warning = _check_embeddings_metadata(
        settings.embeddings_path, total_titles
    )

    if loaded_engine is not None:
        if getattr(loaded_engine, "vectors", None) is None:
            embeddings_ok = False
        if getattr(loaded_engine, "encoder", None) is None:
            model_ok = False
        for notice in getattr(loaded_engine, "notice", []):
            warnings.append(notice)

    if model_warning:
        warnings.append(model_warning)
    if embeddings_warning:
        warnings.append(embeddings_warning)

    semantic_ready = model_ok and embeddings_ok
    mode = "semantic" if semantic_ready else "tfidf"
    status = "ready" if semantic_ready else "degraded"
    return {
        "status": status,
        "ready": semantic_ready or settings.environment != "production",
        "service": "cinemood-api",
        "version": "0.1.0",
        "recommendation_mode": mode,
        "catalog_available": True,
        "model_available": model_ok,
        "embeddings_available": embeddings_ok,
        "catalog_counts": counts,
        "total_titles": total_titles,
        "warnings": list(dict.fromkeys(warnings)),
        "detail": None if semantic_ready else "Semantic model unavailable; using TF-IDF fallback.",
    }
