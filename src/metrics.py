"""Competition and market-dynamics metrics (see notebooks/03_competition.ipynb)."""

from __future__ import annotations

import pandas as pd

from src.data import CAFE_NAF

FIRST_YEAR, LAST_FULL_YEAR = 2015, 2025


def cafes(sirene: pd.DataFrame) -> pd.DataFrame:
    return sirene[sirene["naf"] == CAFE_NAF]


def competition_per_area(sirene: pd.DataFrame, communes: pd.DataFrame) -> pd.DataFrame:
    """Open cafés and cafés per 10,000 residents for every area."""
    open_counts = cafes(sirene).query("status == 'A'").groupby("code_commune").size()
    out = communes[["code_commune", "population"]].copy()
    out["open_cafes"] = out["code_commune"].map(open_counts).fillna(0).astype(int)
    out["cafes_per_10k"] = out["open_cafes"] / out["population"] * 10_000
    return out.drop(columns="population")


def dynamics(sirene: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Café openings and closures per year (placeholder 1900 dates excluded).

    With by="code_departement" (or another column present in the input), counts are split by group.
    """
    c = cafes(sirene)
    years = range(FIRST_YEAR, LAST_FULL_YEAR + 1)
    opened = c[c["date_created"].dt.year > 1900].assign(year=lambda d: d["date_created"].dt.year)
    closed = c[c["status"] == "F"].assign(year=lambda d: d["date_status"].dt.year)
    keys = ["year"] + ([by] if by else [])
    out = (
        pd.concat({"openings": opened.groupby(keys).size(), "closures": closed.groupby(keys).size()}, axis=1)
        .fillna(0)
        .astype(int)
        .reset_index()
    )
    out = out[out["year"].isin(years)]
    out["net"] = out["openings"] - out["closures"]
    return out.sort_values(keys).reset_index(drop=True)
