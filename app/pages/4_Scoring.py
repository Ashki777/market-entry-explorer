from __future__ import annotations

import plotly.express as px
import streamlit as st
from common import area_map, footer, load, setup_page

from src.scoring import CRITERIA, DEFAULT_WEIGHTS, rank_towns

setup_page("Scoring")
areas, robust = load("areas"), load("scores")[["code_commune", "top3_share"]]

st.title("Scoring: choose your priorities")
st.markdown(
    "Each criterion is converted to a percentile rank among the 90 candidate towns (1 = best), "
    "then combined with the weights below. Weights are rescaled to sum to 100%."
)

cols = st.columns(4)
weights = {
    col: c.slider(label, 0, 100, int(DEFAULT_WEIGHTS[col] * 100), step=5, key=f"w_{col}")
    for c, (col, (label, _)) in zip(cols, CRITERIA.items(), strict=True)
}
if sum(weights.values()) == 0:
    st.warning("Set at least one weight above zero.")
    st.stop()

ranked = rank_towns(areas, weights).merge(robust, on="code_commune", how="left")
top3 = ranked.head(3)["nom_commune"].tolist()
st.success(f"**Top 3 with these weights:** {', '.join(top3)}")

left, right = st.columns([2, 3])
with left:
    show = ranked[
        [
            "rank",
            "nom_commune",
            "code_departement",
            "score",
            "density",
            "median_income",
            "cafes_per_10k",
            "median_price_m2",
        ]
    ].head(20)
    st.dataframe(
        show.round({"score": 3, "density": 0, "median_income": 0, "cafes_per_10k": 1, "median_price_m2": 0}),
        hide_index=True,
        width="stretch",
        height=560,
        column_config={
            "nom_commune": "Town",
            "code_departement": "Dép.",
            "density": "Res./km²",
            "median_income": "Income €",
            "cafes_per_10k": "Cafés/10k",
            "median_price_m2": "€/m²",
        },
    )
    st.download_button(
        "Download the full ranking (CSV)",
        ranked.to_csv(index=False).encode("utf-8"),
        "ranking.csv",
        "text/csv",
    )
with right:
    st.plotly_chart(area_map(ranked, "score", "Score", scale="Viridis", hover=["rank"]), width="stretch")

st.subheader("How robust is each town?")
st.markdown(
    "Share of 2,000 random weightings under which the town ranks in the top 3. "
    "A high share means the town is a good choice whatever the exact priorities."
)
rob = ranked.nlargest(10, "top3_share").iloc[::-1]
fig = px.bar(
    rob,
    x="top3_share",
    y="nom_commune",
    orientation="h",
    labels={"top3_share": "Share of weightings in top 3", "nom_commune": ""},
)
fig.update_layout(height=380, xaxis_tickformat=".0%", margin={"l": 0, "r": 0, "t": 10, "b": 0})
st.plotly_chart(fig, width="stretch")
footer()
