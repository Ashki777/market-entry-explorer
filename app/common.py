"""Shared loading, labels and map helpers for the dashboard pages."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MARTS = ROOT / "data" / "marts"
DEP_LABELS = {
    "75": "Paris (75)",
    "92": "Hauts-de-Seine (92)",
    "93": "Seine-Saint-Denis (93)",
    "94": "Val-de-Marne (94)",
}
SOURCES = (
    "Sources: INSEE Sirene (stock of 1 Nov 2026), DVF géolocalisées 2022–2025 (DGFiP, Etalab), "
    "INSEE Filosofi 2023, INSEE population via geo.api.gouv.fr. Licence Ouverte 2.0."
)


def setup_page(title: str) -> None:
    st.set_page_config(page_title=f"{title} · Market Entry Explorer", layout="wide")


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(MARTS / f"{name}.parquet")


@st.cache_data
def geojson() -> dict:
    return json.loads((MARTS / "communes.geojson").read_text(encoding="utf-8"))


def area_map(df: pd.DataFrame, column: str, label: str, scale: str = "Blues", hover: list[str] | None = None):
    fig = px.choropleth_map(
        df,
        geojson=geojson(),
        locations="code_commune",
        featureidkey="properties.code",
        color=column,
        hover_name="nom_commune",
        hover_data=hover,
        color_continuous_scale=scale,
        labels={column: label},
        map_style="carto-positron",
        center={"lat": 48.85, "lon": 2.40},
        zoom=9.2,
        opacity=0.75,
        height=520,
    )
    fig.update_layout(margin={"l": 0, "r": 0, "t": 0, "b": 0})
    return fig


def footer() -> None:
    st.divider()
    st.caption(SOURCES + " Code and methodology: github.com/Ashki777/market-entry-explorer")
