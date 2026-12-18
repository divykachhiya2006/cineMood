"""Optional local CPU cross-encoder for a bounded candidate shortlist."""

from pathlib import Path
from threading import Lock

import numpy as np

from app.core.config import BACKEND_ROOT

MODEL_ID = "cross-encoder/ms-marco-MiniLM-L6-v2"
MODEL_DIR = BACKEND_ROOT / "data/models/ms-marco-minilm-l6"


class CrossEncoder:
    def __init__(self, directory=MODEL_DIR):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        directory = Path(directory)
        graph = directory / "onnx/model.onnx"
        if not graph.exists():
            graph = directory / "model.onnx"
        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        self.session = ort.InferenceSession(str(graph), options, providers=["CPUExecutionProvider"])
        self.lock = Lock()

    def score(self, query, descriptions):
        scores = []
        with self.lock:
            for start in range(0, len(descriptions), 8):
                batch = descriptions[start : start + 8]
                tokens = self.tokenizer.encode_batch([(query, text) for text in batch])
                inputs = {
                    "input_ids": np.asarray([t.ids for t in tokens], dtype=np.int64),
                    "attention_mask": np.asarray(
                        [t.attention_mask for t in tokens], dtype=np.int64
                    ),
                    "token_type_ids": np.asarray([t.type_ids for t in tokens], dtype=np.int64),
                }
                logits = self.session.run(
                    None, {i.name: inputs[i.name] for i in self.session.get_inputs()}
                )[0].reshape(-1)
                scores.extend(1 / (1 + np.exp(-np.clip(logits, -30, 30))))
        return np.asarray(scores, dtype=np.float32)


def load_reranker():
    """The caller owns the lifecycle and handles missing local artifacts."""
    return CrossEncoder()
