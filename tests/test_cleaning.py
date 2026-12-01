"""Unit tests for the DVF cleaning rules, on a small hand-made sales table."""

import numpy as np
import pandas as pd

from src.cleaning import clean_shop_sales, log_iqr_bounds
from src.data import SHOP


def sale(id_, type_local, price, surface, nature="Vente"):
    return {
        "id_mutation": id_,
        "type_local": type_local,
        "valeur_fonciere": price,
        "surface_reelle_bati": surface,
        "nature_mutation": nature,
        "code_commune": "93006",
    }


def test_only_shops_sold_alone_are_kept():
    dvf = pd.DataFrame(
        [
            sale("A", SHOP, 300_000, 50),  # shop alone: kept
            sale("B", SHOP, 500_000, 40),  # shop + apartment: dropped
            sale("B", "Appartement", 500_000, 30),
            sale("C", SHOP, 400_000, 60),  # shop + cellar: kept
            sale("C", "Dépendance", 400_000, 0),
            sale("D", SHOP, 250_000, 45, nature="Adjudication"),  # auction: dropped
            sale("E", SHOP, np.nan, 45),  # no price: dropped
            sale("F", SHOP, 200_000, 0),  # no floor area: dropped
        ]
    )
    clean, funnel = clean_shop_sales(dvf)
    assert sorted(clean["id_mutation"]) == ["A", "C"]
    assert funnel["sales_left"].iloc[-1] == 2


def test_log_iqr_bounds_are_positive_on_skewed_data():
    rng = np.random.default_rng(0)
    prices = pd.Series(rng.lognormal(mean=8.7, sigma=0.6, size=5_000))
    lower, upper = log_iqr_bounds(prices)
    assert 0 < lower < prices.median() < upper
