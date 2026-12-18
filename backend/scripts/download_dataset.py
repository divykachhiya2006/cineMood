"""Download and validate movie and TVMaze series snapshots."""

import argparse
import os

from acquire_tvmaze import acquire as acquire_series
from catalog import ROOT, SOURCES, acquire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    os.environ.setdefault("KAGGLEHUB_CACHE", str(ROOT / "data/cache"))
    failed = False
    for kind in SOURCES:
        try:
            if kind == "series":
                acquire_series(refresh=args.refresh)
            else:
                acquire(kind, refresh=args.refresh)
        except RuntimeError as exc:
            print(exc, flush=True)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
