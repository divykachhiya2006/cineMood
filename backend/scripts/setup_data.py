"""Acquire, clean, balance, build and validate the local CineMood catalog."""

import os

from acquire_tvmaze import acquire as acquire_series
from build_database import build
from catalog import RAW, ROOT, SOURCES, acquire
from preprocess_dataset import parser, prepare


def main():
    cli = parser()
    cli.add_argument("--refresh", action="store_true")
    args = cli.parse_args()
    os.environ.setdefault("KAGGLEHUB_CACHE", str(ROOT / "data/cache"))
    for kind in SOURCES:
        try:
            if kind == "series":
                acquire_series(
                    refresh=args.refresh,
                    cutoff=args.as_of,
                    minimum_eligible=max(6500, int(args.series * 1.3)),
                )
            else:
                acquire(kind, refresh=args.refresh)
        except RuntimeError as exc:
            print(exc, flush=True)
            if args.refresh and (RAW / kind / "current.json").exists():
                raise
    prepare(args)
    print("Validated catalog", build())


if __name__ == "__main__":
    main()
