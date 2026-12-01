"""Data tests on the built marts (data/marts/), which are committed and read by the dashboard."""

from pathlib import Path

import pandas as pd
import pytest

MARTS = Path(__file__).resolve().parents[1] / "data" / "marts"
pytestmark = pytest.mark.skipif(not (MARTS / "areas.parquet").exists(), reason="run the pipeline first")


@pytest.fixture(scope="module")
def areas():
    return pd.read_parquet(MARTS / "areas.parquet")


def test_one_row_per_area(areas):
    assert len(areas) == 142
    assert areas["code_commune"].is_unique


def test_only_study_departements(areas):
    assert set(areas["code_departement"]) == {"75", "92", "93", "94"}


def test_population_is_plausible(areas):
    assert (areas["population"] > 0).all()
    assert 6_000_000 < areas["population"].sum() < 8_000_000


def test_every_area_has_income_and_competition(areas):
    assert areas["median_income"].notna().all()
    assert areas["open_cafes"].notna().all()


def test_prices_only_where_reliable(areas):
    reliable = areas[areas["reliable"]]
    assert reliable["median_price_m2"].between(500, 60_000).all()
    assert (reliable["n_sales"] >= 10).all()


def test_cleaning_funnel_never_grows():
    funnel = pd.read_parquet(MARTS / "price_funnel.parquet")
    steps = funnel["sales_left"].iloc[1:]
    assert steps.is_monotonic_decreasing


def test_scores_are_ranked_and_bounded():
    scores = pd.read_parquet(MARTS / "scores.parquet")
    assert scores["score"].between(0, 1).all()
    assert scores["score"].is_monotonic_decreasing
    assert (scores["code_departement"] != "75").all()
