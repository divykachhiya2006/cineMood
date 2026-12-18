"""Summarize saved measurements without changing timed recommendation runs."""

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.recommender.artifacts import catalog
from scripts.evaluate_model import ROOT, charts


def summarize():
    output = ROOT / "final"
    rows = {r["key"]: r for r in catalog()}
    queries = {q["id"]: q for q in json.loads((ROOT / "queries.json").read_text())}
    ranks = pd.read_csv(output / "rankings.csv")
    metrics = pd.read_csv(output / "metrics.csv")
    for index, m in metrics.iterrows():
        if m["method"] == "hybrid_original":
            continue
        group = ranks[(ranks.query_id == m.query_id) & (ranks.method == m["method"])]
        items = [rows[key] for key in group.content_id]
        emotions = queries[m.query_id]["expected_emotions"]
        if items and emotions:
            metrics.loc[index, "preference_matching_rate"] = sum(
                all(r["emotions"].get(e, 0) >= 0.5 for e in emotions) for r in items
            ) / len(items)
        if items:
            metrics.loc[index, "mean_vote_count"] = sum(r.get("votes") or 0 for r in items) / len(
                items
            )
    metrics.to_csv(output / "metrics.csv", index=False)
    charts(output)
    summary = pd.read_csv(output / "summary.csv")
    lines = [
        "",
        "## Measured holdout results",
        "",
        "| Method | Constraints | Fill | Emotion proxy | Diversity | Seconds | Coverage |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for _, r in summary.iterrows():
        lines.append(
            f"| {r['method']} | {r.constraint_rate:.3f} | {r.fill_rate:.3f} | "
            f"{r.preference_proxy:.3f} | {r.genre_diversity:.3f} | "
            f"{r.latency_s:.3f} | {r.catalog_coverage:.4f} |"
        )
    metadata = json.loads((output / "experiment.json").read_text())
    lines += ["", "## Development trials", ""]
    for t in metadata["trials"]:
        lines.append(f"- {t['configuration']} objective {t['objective']:.6f}")
    lines += [
        "",
        "Selected configuration is " + metadata["selected"]["configuration"] + ".",
        "",
        "Catalog fingerprint is " + metadata["catalog_fingerprint"] + ".",
    ]
    (output / "measured-report.md").write_text("\n".join(lines), encoding="utf8")


if __name__ == "__main__":
    summarize()
