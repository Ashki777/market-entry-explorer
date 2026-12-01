from __future__ import annotations

import plotly.express as px
import streamlit as st
from common import DEP_LABELS, area_map, footer, load, setup_page

setup_page("Demand")
areas = load("areas")

st.title("Demand: footfall and spending power")
METRICS = {
    "density": ("Residents per km²", "Blues"),
    "population": ("Residents", "Blues"),
    "median_income": ("Median income (€/year)", "Greens"),
    "poverty_rate": ("Poverty rate (%)", "Reds"),
}
metric = st.radio("Measure", list(METRICS), format_func=lambda m: METRICS[m][0], horizontal=True, key="demand_metric")
label, scale = METRICS[metric]
deps = st.multiselect(
    "Départements", list(DEP_LABELS), default=list(DEP_LABELS), format_func=DEP_LABELS.get, key="demand_deps"
)
view = areas[areas["code_departement"].isin(deps)]

left, right = st.columns([3, 2])
with left:
    st.plotly_chart(area_map(view, metric, label, scale=scale, hover=["population"]), width="stretch")
with right:
    top = view.nlargest(15, metric).iloc[::-1]
    fig = px.bar(top, x=metric, y="nom_commune", orientation="h", labels={metric: label, "nom_commune": ""})
    fig.update_layout(height=520, margin={"l": 0, "r": 0, "t": 30, "b": 0}, title=f"Top 15: {label.lower()}")
    st.plotly_chart(fig, width="stretch")

st.markdown(
    "Paris arrondissements are far denser than most suburbs, but the towns bordering Paris "
    "(Levallois-Perret, Vincennes, Montrouge) reach similar densities. Incomes vary much more: "
    "the median ranges from about €16,500 in Clichy-sous-Bois to €56,000 in Neuilly-sur-Seine."
)
with st.expander("Methodology"):
    st.markdown(
        "- Population: INSEE legal population via geo.api.gouv.fr. Area in km² computed from each boundary.\n"
        "- Income: Filosofi 2023 *niveau de vie*: disposable income per consumption unit, after taxes and "
        "benefits, adjusted for household size."
    )
footer()
