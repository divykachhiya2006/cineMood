"""Render measured algorithm comparison charts from a completed run."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1] / "evaluation/final-v2"

with (ROOT / "summary.csv").open(encoding="utf-8-sig", newline="") as stream:
    holdout = [r for r in csv.DictReader(stream) if r["split"] == "holdout"]

for field, label, filename in (
    ("mean_latency_seconds", "Mean latency (seconds)", "latency.png"),
    ("diversity", "Intra-list genre diversity", "diversity.png"),
    ("catalog_coverage", "Catalog coverage", "coverage.png"),
):
    fig, axis = plt.subplots(figsize=(9, 4))
    axis.bar(
        [row["algorithm"] for row in holdout],
        [float(row[field]) if row[field] else 0 for row in holdout],
    )
    axis.set_ylabel(label)
    axis.tick_params(axis="x", rotation=35)
    fig.tight_layout()
    fig.savefig(ROOT / filename, dpi=140)
    plt.close(fig)
