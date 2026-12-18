"""Smoke-test a running API: uv run python scripts/check_health.py."""

import argparse
import sys

import httpx


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    try:
        response = httpx.get(
            f"{args.base_url.rstrip('/')}/api/v1/health", timeout=5, trust_env=False
        )
        response.raise_for_status()
        payload = response.json()
        if (
            not isinstance(payload, dict)
            or payload.get("status") != "ok"
            or payload.get("service") != "cinemood-api"
            or not isinstance(payload.get("version"), str)
        ):
            raise ValueError("Unexpected health response")
    except (httpx.HTTPError, ValueError) as error:
        print(f"Health check failed: {error}", file=sys.stderr)
        return 1
    print(f"CineMood API is healthy (version {payload['version']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
