"""Evaluation invariants use synthetic rows, never synthetic human feedback."""

from test_recommender import row

from scripts.evaluate_model import Baseline, measures, satisfies


def test_empty_results_are_not_perfect_constraint_success():
    result = measures([], {"expected_constraints": {}, "expected_emotions": []})
    assert result["constraint_rate"] is None
    assert result["fill_rate"] == 0


def test_language_exclusions_and_unknown_runtime():
    item = row(1, "Example", ["comedy"], language="hi", runtime=None)
    assert satisfies(item, {"original_language": "hi"})
    assert not satisfies(item, {"original_language": "gu"})
    assert not satisfies(item, {"excluded_genres": ["comedy"]})
    assert not satisfies(item, {"maximum_runtime": 90})


def test_diversity_and_duplicates():
    a = row(1, "Same", ["comedy"])
    b = row(2, "Same", ["horror"])
    result = measures([a, b], {"expected_constraints": {}, "expected_emotions": ["funny"]})
    assert result["duplicate_rate"] == 0.5
    assert result["genre_diversity"] == 1


def test_popularity_uses_votes():
    a = row(1, "First", ["comedy"])
    b = row(2, "Second", ["comedy"])
    a["votes"], b["votes"] = 2, 30
    engine = Baseline(rows=[a, b], force_lexical=True)
    engine.method = "popularity"
    assert engine.ranking_scores({0: 0, 1: 0}, {}, None) == {0: 2, 1: 30}


def test_human_metrics_require_labels_and_penalize_short_lists(tmp_path):
    import pandas as pd
    import pytest

    from scripts.evaluate_model import human_metrics

    # These are arithmetic test fixtures, not reported user feedback.
    pd.DataFrame(
        [
            dict(query_id="q", method="hybrid", rank=1, content_id="movie:1"),
            dict(query_id="q", method="genre", rank=1, content_id="movie:2"),
        ]
    ).to_csv(tmp_path / "rankings.csv", index=False)
    pd.DataFrame(
        [
            dict(query_id="q", method="hybrid"),
            dict(query_id="q", method="genre"),
            dict(query_id="q", method="embedding"),
        ]
    ).to_csv(tmp_path / "metrics.csv", index=False)
    labels = tmp_path / "labels.csv"
    pd.DataFrame(
        [
            dict(query_id="q", content_id="movie:1", score=3, rater="fixture"),
            dict(query_id="q", content_id="movie:2", score=None, rater="fixture"),
        ]
    ).to_csv(labels, index=False)
    with pytest.raises(ValueError, match="Complete"):
        human_metrics(tmp_path, labels)
    frame = pd.read_csv(labels)
    frame.loc[1, "score"] = 0
    frame.to_csv(labels, index=False)
    human_metrics(tmp_path, labels)
    results = pd.read_csv(tmp_path / "human_metrics.csv").set_index("method")
    assert results.loc["hybrid", "precision_at_8"] == 1 / 8
    assert results.loc["hybrid", "pooled_ndcg_at_8"] == 1
    assert results.loc["embedding", "precision_at_8"] == 0
