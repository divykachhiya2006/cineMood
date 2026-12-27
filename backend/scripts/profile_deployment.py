"""Run in a fresh process with psutil installed. Measures semantic cold and warm RSS."""

import json
import os
import threading
import time

import psutil

process = psutil.Process(os.getpid())
peak = 0
stop = threading.Event()


def sample():
    global peak
    while not stop.is_set():
        peak = max(peak, process.memory_info().rss)
        stop.wait(0.01)


def main():
    monitor = threading.Thread(target=sample, daemon=True)
    monitor.start()
    results = []
    try:
        start = time.perf_counter()
        from app.core.config import Settings
        from app.models.recommendations import RecommendationRequest
        from app.recommender.engine import get_engine_for_settings

        engine = get_engine_for_settings(Settings())
        startup = time.perf_counter() - start
        initialized = process.memory_info().rss / 2**20
        for media in ("movie", "series", "both"):
            start = time.perf_counter()
            response = engine.recommend(RecommendationRequest(mood="happy", media_type=media))
            results.append(
                {
                    "media": media,
                    "mode": response["mode"],
                    "ids": [r["id"] for r in response["results"]],
                    "seconds": round(time.perf_counter() - start, 3),
                    "rss_mib": round(process.memory_info().rss / 2**20, 1),
                }
            )
    finally:
        stop.set()
        monitor.join()
    print(
        json.dumps(
            {
                "initialization_seconds": round(startup, 3),
                "initialized_rss_mib": round(initialized, 1),
                "sampled_peak_mib": round(peak / 2**20, 1),
                "requests": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
