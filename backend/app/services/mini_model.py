"""Local inference with the publisher's ONNX encoder and WordPiece tokenizer."""

from pathlib import Path
from threading import Lock

import numpy as np

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIRECTORY = Path(__file__).resolve().parents[2] / "data/models" / REVISION


class Encoder:
    def __init__(self, directory=DIRECTORY, threads=2):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        self.tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        options = ort.SessionOptions()
        if threads < 1:
            raise ValueError("Thread count must be positive")
        options.intra_op_num_threads = threads
        self.session = ort.InferenceSession(
            str(directory / "model.onnx"), options, providers=["CPUExecutionProvider"]
        )
        self.lock = Lock()

    def encode(self, texts):
        with self.lock:
            tokens = self.tokenizer.encode_batch(texts)
            inputs = {
                "input_ids": np.array([t.ids for t in tokens], dtype=np.int64),
                "attention_mask": np.array([t.attention_mask for t in tokens], dtype=np.int64),
                "token_type_ids": np.array([t.type_ids for t in tokens], dtype=np.int64),
            }
            hidden = self.session.run(
                None, {i.name: inputs[i.name] for i in self.session.get_inputs()}
            )[0]
        mask = inputs["attention_mask"][:, :, None]
        pooled = (hidden * mask).sum(axis=1) / mask.sum(axis=1)
        return pooled / np.maximum(np.linalg.norm(pooled, axis=1, keepdims=True), 1e-12)
