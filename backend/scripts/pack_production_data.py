"""Package the current offline catalog and semantic artifacts for deployment."""

import hashlib
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data"
MODEL = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"


def main():
    global ROOT
    if len(sys.argv) > 2:
        ROOT = Path(sys.argv[2]).resolve()
    target = Path(sys.argv[1]).resolve()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.core.config import Settings
    from scripts.validate_embeddings import validate

    settings = Settings(
        database_path=ROOT / "cinemood.sqlite3", embeddings_path=ROOT / "embeddings"
    )
    validate(settings)
    snapshot = json.loads((ROOT / "embeddings/current.json").read_text())["snapshot"]
    if not snapshot.isalnum():
        raise SystemExit("Invalid snapshot name")
    paths = [Path("cinemood.sqlite3"), Path("embeddings/current.json")]
    paths += [Path("embeddings") / snapshot / name for name in ("manifest.json", "vectors.npy")]
    paths += [Path("models") / MODEL / name for name in ("model.onnx", "tokenizer.json")]
    cross = Path("models/ms-marco-minilm-l6")
    if (ROOT / cross / "onnx/model.onnx").is_file():
        paths += [cross / "onnx/model.onnx", cross / "tokenizer.json"]
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_STORED) as bundle:
        for path in paths:
            bundle.write(ROOT / path, path.as_posix())
    with target.open("rb") as stream:
        print("SHA256", hashlib.file_digest(stream, "sha256").hexdigest())


if __name__ == "__main__":
    main()
