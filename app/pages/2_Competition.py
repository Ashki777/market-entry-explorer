from __future__ import annotations

import plotly.express as px
import streamlit as st
from common import DEP_LABELS, area_map, footer, load, setup_page

setup_page("Competition")
areas, dyn, dyn_dep = load("areas"), load("cafe_dynamics"), load("cafe_dynamics_by_dep")

st.title("Competition: cafés already serving each area")

by_dep = areas.groupby("code_departement")[["open_cafes", "population"]].sum()
cols = st.columns(4)
for col, (dep, row) in zip(cols, by_dep.iterrows(), strict=True):
    col.metric(
        DEP_LABELS[dep],
        f"{row['open_cafes'] / row['population'] * 10_000:.1f}",
        "cafés per 10,000 residents",
        delta_color="off",
    )

min_pop = st.slider("Minimum population", 0, 100_000, 20_000, step=5_000, key="comp_min_pop")
view = areas[areas["population"] >= min_pop]
left, right = st.columns([3, 2])
with left:
    st.plotly_chart(
        area_map(view, "cafes_per_10k", "Cafés per 10,000", scale="Oranges", hover=["open_cafes", "population"]),
        width="stretch",
    )
with right:
    st.markdown("**Least served suburban towns**")
    table = view[view["code_departement"] != "75"].nsmallest(12, "cafes_per_10k")
    st.dataframe(
        table[["nom_commune", "population", "open_cafes", "cafes_per_10k"]].round(1),
        hide_index=True,
        width="stretch",
        column_config={"nom_commune": "Town", "open_cafes": "Open cafés", "cafes_per_10k": "Per 10,000"},
    )

st.subheader("Is the café market growing?")
choice = st.selectbox(
    "Area", ["All four départements", *DEP_LABELS], format_func=lambda d: DEP_LABELS.get(d, d), key="dyn_area"
)
data = dyn if choice == "All four départements" else dyn_dep[dyn_dep["code_departement"] == choice]
long = data.melt(id_vars="year", value_vars=["openings", "closures"], var_name="flow", value_name="cafés")
fig = px.line(
    long,
    x="year",
    y="cafés",
    color="flow",
    markers=True,
    color_discrete_map={"openings": "#55A868", "closures": "#C44E52"},
)
fig.update_layout(height=380, margin={"l": 0, "r": 0, "t": 10, "b": 0}, legend_title="")
st.plotly_chart(fig, width="stretch")
st.markdown(
    "Openings collapsed in 2020–2021 (COVID) and closures exceeded openings in 2021. Since 2022 the "
    "market has recovered: in 2025 about 740 cafés opened against 440 closures, the strongest year in the series."
)
with st.expander("Methodology"):
    st.markdown(
        "- Cafés = Sirene establishments with NAF code 56.30Z (*débits de boissons*), which includes bars.\n"
        "- Openings use the creation date; closures use the date of the closed status. "
        "Placeholder dates (1 January 1900) are excluded; 2026 is partial and not shown.\n"
        "- Pierrefitte-sur-Seine (93059) is counted in Saint-Denis (93066), following their 2025 merger."
    )
footer()
