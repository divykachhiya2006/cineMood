"""Download optional public cross-encoder artifacts for offline CPU evaluation."""

from huggingface_hub import snapshot_download

from app.recommender.reranker import MODEL_DIR, MODEL_ID, CrossEncoder

if __name__ == "__main__":
    snapshot_download(
        MODEL_ID,
        local_dir=MODEL_DIR,
        allow_patterns=["tokenizer.json", "onnx/model.onnx", "README.md"],
    )
    model = CrossEncoder()
    print(model.score("a peaceful story", ["Friends share a quiet afternoon."]))
