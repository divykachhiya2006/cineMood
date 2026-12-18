"""Checks for judgment gating and evaluation split integrity."""

import json
import math

import pytest

from scripts import label_engine_results as labeling
from scripts.final_engine_evaluation import queries
from scripts.label_engine_results import calculate_metrics


def test_final_holdout_is_disjoint_from_reviewed_queries():
    suite = queries()
    assert len(suite) >= 100
    assert len({q["id"] for q in suite}) == len(suite)
    development = {q["text"] for q in suite if q["split"] == "development"}
    holdout = {q["text"] for q in suite if q["split"] == "holdout"}
    assert development.isdisjoint(holdout)
    assert len(holdout) == 24


def judgments():
    return [
        {
            "query_id": "q",
            "algorithm": "a",
            "content_id": f"movie:{i}",
            "rank": str(i),
            "human_relevance_rating": str(score),
        }
        for i, score in enumerate([0, 3, 2], 1)
    ]


def test_judged_metrics_use_fixed_k_and_graded_discount():
    result = calculate_metrics(
        judgments(), [{"query_id": "q", "algorithm": "a", "split": "holdout", "returned": 3}]
    )[0]
    assert result["precision_at_5"] == pytest.approx(2 / 5)
    assert result["precision_at_8"] == pytest.approx(2 / 8)
    assert result["ndcg_at_8"] == pytest.approx(
        (7 / math.log2(3) + 3 / math.log2(4)) / (7 + 3 / math.log2(3))
    )


def test_incomplete_pool_blocks_metrics_and_empty_rankings_get_zero():
    rows = judgments()
    runs = [{"query_id": "q", "algorithm": "empty", "split": "holdout", "returned": 0}]
    assert calculate_metrics(rows, runs)[0]["precision_at_8"] == 0
    rows[-1]["human_relevance_rating"] = ""
    assert calculate_metrics(rows, runs) == []


def test_conflicting_or_invalid_labels_are_rejected():
    rows = judgments()
    rows.append(dict(rows[0], algorithm="b", human_relevance_rating="3"))
    with pytest.raises(ValueError, match="Conflicting"):
        calculate_metrics(rows, [])
    rows = judgments()
    rows[0]["human_relevance_rating"] = "excellent"
    with pytest.raises(ValueError, match="Ratings"):
        calculate_metrics(rows, [])


def test_labeling_defaults_to_development_and_copies_shared_judgments(tmp_path, monkeypatch):
    monkeypatch.setattr(labeling, "ROOT", tmp_path)
    (tmp_path / "queries.json").write_text(
        json.dumps([{"id": "dev", "split": "development"}, {"id": "held", "split": "holdout"}])
    )
    rows = [
        dict(
            query_id=query,
            algorithm=algorithm,
            content_id="movie:1",
            user_query="A comedy",
            selected_mood="happy",
            recommended_title="Example",
            media_type="movie",
            genres="comedy",
            overview="Friends on a trip",
            human_relevance_rating="",
        )
        for query, algorithm in [("dev", "a"), ("dev", "b"), ("held", "a")]
    ]
    path = tmp_path / "labels.csv"
    labeling.save(path, rows)
    monkeypatch.setattr("builtins.input", lambda _: "2")
    labeling.label(path)
    assert [row["human_relevance_rating"] for row in labeling.read(path)] == ["2", "2", ""]
