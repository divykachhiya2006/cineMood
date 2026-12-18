"""Profile validated Kaggle snapshots in bounded Pandas chunks."""

import argparse
import json
import sqlite3
import tempfile
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

import numpy as np
import pandas as pd
from catalog import RAW, ROOT, SOURCES, active

FIELDS = {
    "genres": ("genres", "genre"),
    "language": ("original_language", "language"),
    "year": ("release_date", "first_air_date"),
    "rating": ("vote_average", "rating"),
    "runtime": ("runtime", "episode_run_time", "episode_runtime"),
    "poster": ("poster_path", "poster"),
    "backdrop": ("backdrop_path", "backdrop"),
    "overview": ("overview",),
    "keywords": ("keywords", "keyword"),
}


def profile_file(path, chunk_size):
    missing = Counter()
    types = defaultdict(set)
    counts = defaultdict(Counter)
    presence = Counter()
    rows = total_memory = peak = 0
    with (
        tempfile.TemporaryDirectory() as tmp,
        closing(sqlite3.connect(Path(tmp) / "seen.db")) as db,
    ):
        db.execute("CREATE TABLE fingerprints (hash BLOB PRIMARY KEY) WITHOUT ROWID")
        db.execute("CREATE TABLE ids (id TEXT PRIMARY KEY) WITHOUT ROWID")
        valid_ids = 0
        for frame in pd.read_csv(path, chunksize=chunk_size, dtype=str, keep_default_na=False):
            size = int(frame.memory_usage(deep=True, index=False).sum())
            total_memory += size
            peak = max(peak, size)
            rows += len(frame)
            hashes = pd.util.hash_pandas_object(frame, index=False).to_numpy()
            db.executemany(
                "INSERT OR IGNORE INTO fingerprints VALUES (?)", ((h.tobytes(),) for h in hashes)
            )
            original = list(frame.columns)
            frame = frame.replace(r"^\s*$", pd.NA, regex=True)
            for name in original:
                col = frame[name]
                missing[name] += int(col.isna().sum())
                observed = col.dropna()
                if len(observed):
                    numeric = pd.to_numeric(observed, errors="coerce")
                    dtype = (
                        "string"
                        if numeric.isna().any()
                        else "integer"
                        if numeric.mod(1).eq(0).all()
                        else "float"
                    )
                    types[name].add(dtype)
            frame.columns = [c.strip().lower() for c in original]
            ids = frame["id"].dropna()
            valid_ids += len(ids)
            db.executemany("INSERT OR IGNORE INTO ids VALUES (?)", ((x,) for x in ids))
            fields = {
                k: next((n for n in aliases if n in frame), None) for k, aliases in FIELDS.items()
            }
            for key, name in fields.items():
                if name is None:
                    continue
                values = frame[name].dropna().str.strip()
                values = values[~values.str.lower().isin(["[]", "{}", "null", "none", "nan"])]
                presence[key] += len(values)
                if key == "genres":
                    values = values.str.split(r"[,|]").explode().str.strip()
                elif key == "year":
                    values = values.str.extract(r"^(\d{4})(?:-|$)", expand=False).dropna()
                elif key in {"runtime", "rating"}:
                    values = pd.to_numeric(values.str.strip("[]"), errors="coerce").dropna()
                    if key == "rating":
                        values = np.floor(values[values.between(0, 10)]).astype(int).astype(str)
                    else:
                        values = pd.cut(
                            values,
                            [0, 30, 60, 90, 120, 180, np.inf],
                            labels=["1–30", "31–60", "61–90", "91–120", "121–180", "181+"],
                        ).dropna()
                elif key != "language":
                    continue
                counts[key].update(
                    {str(k): int(v) for k, v in values.value_counts().items() if k and v}
                )
            db.commit()
        unique = db.execute("SELECT count(*) FROM fingerprints").fetchone()[0]
        unique_ids = db.execute("SELECT count(*) FROM ids").fetchone()[0]

    return {
        "file": path.name,
        "rows": rows,
        "columns": original,
        "inferred_types": {
            c: (
                "string"
                if "string" in types[c]
                else "float"
                if "float" in types[c]
                else "integer"
                if types[c]
                else "unknown"
            )
            for c in original
        },
        "missing": dict(missing),
        "duplicate_rows": rows - unique,
        "duplicate_ids": valid_ids - unique_ids,
        "fields": fields,
        "available": {k: presence[k] if n else None for k, n in fields.items()},
        "distributions": dict(counts),
        "total_chunk_bytes": total_memory,
        "peak_chunk_bytes": peak,
    }


def render(results, docs):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import seaborn as sns

    sns.set_theme(style="whitegrid")
    lines = [
        "# CineMood dataset analysis",
        "",
        "Each CSV is profiled independently. Duplicates count repeated full-row 64-bit Pandas "
        "fingerprints and repeated nonempty IDs across chunks within that file. Missing counts "
        "include empty and whitespace-only cells. Inferred types describe observed values. "
        "Memory measures decoded string frames before normalization. Rating bins start at the "
        "labeled integer, including source zeros. Runtime bins count positive minutes.",
        "",
    ]
    for kind, data in results.items():
        lines.extend(
            [
                f"## {kind.title()}",
                "",
                (
                    f"Source [Kaggle listing](https://www.kaggle.com/datasets/{SOURCES[kind]})."
                    if kind == "movies"
                    else "Source [TVMaze public API](https://www.tvmaze.com/api)."
                ),
                "",
            ]
        )
        if "unavailable" in data:
            lines.extend([data["unavailable"], ""])
            continue
        m = data["manifest"]
        lines.extend(
            [
                f"Version {m['version']}, retrieved {m['downloaded_at']}. License: {m['license']}.",
                "",
            ]
        )
        for i, p in enumerate(data["profiles"]):
            lines.extend(
                [
                    f"### {p['file']}",
                    "",
                    f"{p['rows']:,} records, {p['duplicate_rows']:,} duplicate rows, "
                    f"{p['duplicate_ids']:,} repeated IDs. "
                    f"Peak chunk memory {p['peak_chunk_bytes']:,} bytes. "
                    f"Cumulative frame memory {p['total_chunk_bytes']:,} bytes.",
                    "",
                    "| Column | Inferred type | Missing |",
                    "|---|---|---:|",
                ]
            )
            lines.extend(
                f"| {col} | {p['inferred_types'][col]} | {p['missing'][col]:,} |"
                for col in p["columns"]
            )
            lines.extend(["", "| Field | Source column | Available rows |", "|---|---|---:|"])
            for key, name in p["fields"].items():
                lines.append(
                    f"| {key} | {name or 'Absent'} | {p['available'][key] if name else 'Unknown'} |"
                )
            fig, axes = plt.subplots(3, 2, figsize=(13, 12), layout="constrained")
            for ax, key in zip(
                axes.flat, ["genres", "language", "year", "rating", "runtime"], strict=False
            ):
                dist = p["distributions"].get(key, {})
                items = (
                    Counter(dist).most_common(12)
                    if key in {"genres", "language"}
                    else sorted(dist.items(), key=lambda x: int(x[0].split("–")[0].rstrip("+")))
                )
                if items:
                    labels, values = zip(*items, strict=True)
                    ax.bar(range(len(items)), values, color="#bc5839")
                    ticks = list(range(0, len(items), max(1, len(items) // 10)))
                    ax.set_xticks(ticks, [labels[t] for t in ticks], rotation=40, ha="right")
                ax.set_title(key.title())
                ax.set_ylabel("Records")
            axes.flat[-1].set_visible(False)
            chart = f"dataset-{kind}-{i + 1}.png"
            fig.savefig(docs / chart, dpi=120)
            plt.close(fig)
            lines.extend(["", f"![{kind} distributions]({chart})", ""])
    (docs / "dataset-analysis.md").write_text("\n".join(lines), encoding="utf8")


def analyze(chunk_size=10000):
    results = {}
    for kind in SOURCES:
        folder = RAW / kind
        if not (folder / "current.json").exists():
            results[kind] = {
                "source": SOURCES[kind],
                "unavailable": "No validated local snapshot available.",
            }
            continue
        m = active(folder)
        profiles = []
        for f in m["files"]:
            print(f"Profiling {kind}/{f['path']}", flush=True)
            profiles.append(profile_file(folder / m["snapshot"] / f["path"], chunk_size))
        results[kind] = {"manifest": m, "profiles": profiles}
    output = ROOT / "data/processed"
    output.mkdir(parents=True, exist_ok=True)
    render(results, ROOT.parent / "docs")
    (output / "dataset_profile.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chunk-size", type=int, default=10000)
    args = parser.parse_args()
    if args.chunk_size < 1:
        parser.error("chunk size must be positive")
    analyze(args.chunk_size)
