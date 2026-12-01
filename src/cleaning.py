"""Cleaning rules for DVF shop prices (see notebooks/02_dvf_cleaning.ipynb for the reasoning)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.data import SHOP

MIN_SALES_PER_AREA = 10


def clean_shop_sales(dvf: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Apply rules 1-5 and return (clean shop sales with price_m2, funnel table)."""
    shops = dvf[dvf["type_local"] == SHOP]
    funnel = [
        ("Shop rows in DVF", len(shops)),
        ("Distinct sales involving a shop", shops["id_mutation"].nunique()),
    ]

    # Rule 1: one shop sold alone (cellars ignored), judged on all rows of the sale
    no_cellars = dvf[dvf["type_local"] != "Dépendance"]
    per_sale = no_cellars.groupby("id_mutation")["type_local"].agg(
        n_properties="size", n_shops=lambda s: (s == SHOP).sum()
    )
    alone = per_sale.index[(per_sale["n_properties"] == 1) & (per_sale["n_shops"] == 1)]
    clean = shops[shops["id_mutation"].isin(alone)].copy()
    funnel.append(("Rule 1: one shop sold alone", len(clean)))

    # Rule 2: normal sales only
    clean = clean[clean["nature_mutation"] == "Vente"]
    funnel.append(("Rule 2: normal sales (Vente)", len(clean)))

    # Rules 3 and 4: price and floor area present
    clean = clean[clean["valeur_fonciere"].notna()]
    funnel.append(("Rule 3: price not missing", len(clean)))
    clean = clean[clean["surface_reelle_bati"].fillna(0) > 0].copy()
    funnel.append(("Rule 4: floor area > 0", len(clean)))

    # Rule 5: outliers, IQR rule on log(price per m2)
    clean["price_m2"] = clean["valeur_fonciere"] / clean["surface_reelle_bati"]
    lower, upper = log_iqr_bounds(clean["price_m2"])
    clean = clean[clean["price_m2"].between(lower, upper)]
    funnel.append(("Rule 5: price per m² within bounds", len(clean)))

    funnel_df = pd.DataFrame(funnel, columns=["step", "sales_left"])
    funnel_df["removed"] = (-funnel_df["sales_left"].diff()).astype("Int64")
    funnel_df.loc[:1, "removed"] = pd.NA
    return clean, funnel_df


def log_iqr_bounds(values: pd.Series, k: float = 1.5) -> tuple[float, float]:
    """IQR bounds computed on the log scale and converted back (suited to right-skewed prices)."""
    log_v = np.log(values.astype(float))
    q1, q3 = log_v.quantile([0.25, 0.75])
    iqr = q3 - q1
    return float(np.exp(q1 - k * iqr)), float(np.exp(q3 + k * iqr))


def price_per_area(clean: pd.DataFrame, communes: pd.DataFrame) -> pd.DataFrame:
    """Median price per m2 for every area; rule 6 flags areas with too few sales."""
    out = (
        clean.groupby("code_commune")
        .agg(n_sales=("price_m2", "size"), median_price_m2=("price_m2", "median"))
        .reindex(communes["code_commune"])
        .fillna({"n_sales": 0})
        .reset_index()
    )
    out["n_sales"] = out["n_sales"].astype(int)
    out["median_price_m2"] = out["median_price_m2"].astype(float)
    out["reliable"] = out["n_sales"] >= MIN_SALES_PER_AREA
    return out
