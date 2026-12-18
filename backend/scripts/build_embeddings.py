"""Build or incrementally update catalog embeddings."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.artifacts import build  # noqa: E402

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()
    result = build(batch_size=args.batch_size, threads=args.threads)
    print({k: result[k] for k in ("encoded", "reused", "dimensions", "dataset_fingerprint")})
