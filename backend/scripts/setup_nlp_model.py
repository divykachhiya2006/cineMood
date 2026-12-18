"""Install a pinned public encoder once, validate it on CPU, then publish."""

import sys
import tempfile
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.mini_model import DIRECTORY, MODEL, REVISION, Encoder  # noqa: E402


def setup():
    if DIRECTORY.exists():
        Encoder().encode(["a comforting story"])
        print("Local MiniLM installation verified.")
        return
    DIRECTORY.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=DIRECTORY.parent) as tmp:
        stage = Path(tmp) / "model"
        stage.mkdir()
        for remote in ["tokenizer.json", "onnx/model.onnx", "README.md"]:
            print(f"Downloading {remote}", flush=True)
            url = f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{remote}"
            with httpx.stream("GET", url, follow_redirects=True, timeout=120) as response:
                response.raise_for_status()
                with (stage / Path(remote).name).open("wb") as out:
                    for data in response.iter_bytes():
                        out.write(data)
        vector = Encoder(stage).encode(["a comforting story"])
        if vector.shape != (1, 384):
            raise ValueError("Unexpected encoder output")
        stage.rename(DIRECTORY)
    print("Verified 384-dimensional local CPU inference.")


if __name__ == "__main__":
    setup()
