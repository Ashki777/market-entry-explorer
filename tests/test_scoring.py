"""Unit tests for the scoring logic, on a small hand-made table."""

import pandas as pd
import pytest

from src.scoring import DEFAULT_WEIGHTS, rank_towns, score, top3_frequency


def make_areas() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "code_commune": ["92001", "92002", "93001", "94001", "75101"],
            "nom_commune": ["Dense rich", "Cheap quiet", "Average", "Expensive crowded", "Paris"],
            "code_departement": ["92", "92", "93", "94", "75"],
            "population": [50_000, 40_000, 30_000, 60_000, 20_000],
            "density": [20_000, 5_000, 10_000, 15_000, 30_000],
            "median_income": [40_000, 25_000, 30_000, 35_000, 50_000],
            "cafes_per_10k": [3.0, 1.0, 4.0, 9.0, 15.0],
            "median_price_m2": [5_000, 2_000, 3_000, 9_000, 9_000],
            "reliable": [True, True, True, True, True],
        }
    )


def test_paris_is_excluded():
    assert "75101" not in set(rank_towns(make_areas())["code_commune"])


def test_ranking_is_sorted_and_numbered():
    ranked = rank_towns(make_areas())
    assert ranked["score"].is_monotonic_decreasing
    assert list(ranked["rank"]) == [1, 2, 3, 4]


def test_weights_change_the_winner():
    areas = make_areas()
    footfall_only = {"density": 1, "median_income": 0, "cafes_per_10k": 0, "median_price_m2": 0}
    cost_only = {"density": 0, "median_income": 0, "cafes_per_10k": 0, "median_price_m2": 1}
    assert rank_towns(areas, footfall_only).iloc[0]["nom_commune"] == "Dense rich"
    assert rank_towns(areas, cost_only).iloc[0]["nom_commune"] == "Cheap quiet"


def test_weights_are_normalised():
    ranked = rank_towns(make_areas())
    doubled = {k: 2 * v for k, v in DEFAULT_WEIGHTS.items()}
    pd.testing.assert_series_equal(score(ranked, doubled), score(ranked, DEFAULT_WEIGHTS))


def test_zero_weights_are_rejected():
    with pytest.raises(ValueError):
        score(rank_towns(make_areas()), dict.fromkeys(DEFAULT_WEIGHTS, 0))


def test_top3_frequencies_sum_to_three():
    shares = top3_frequency(make_areas(), n_draws=200)
    assert shares.sum() == pytest.approx(3.0)
