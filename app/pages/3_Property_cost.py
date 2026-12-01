from __future__ import annotations

import plotly.express as px
import streamlit as st
from common import DEP_LABELS, area_map, footer, load, setup_page

setup_page("Property cost")
areas, funnel = load("areas"), load("price_funnel")

st.title("Property cost: shop prices per m²")
min_sales = st.slider("Minimum number of sales to show an area's price", 5, 50, 10, key="price_min_sales")
view = areas[areas["n_sales"] >= min_sales]
st.caption(f"{len(view)} of {len(areas)} areas have at least {min_sales} clean shop sales.")

left, right = st.columns([3, 2])
with left:
    st.plotly_chart(
        area_map(view, "median_price_m2", "€ per m²", scale="Purples", hover=["n_sales"]),
        width="stretch",
    )
with right:
    med = view.groupby("code_departement")["median_price_m2"].median().rename(index=DEP_LABELS)
    fig = px.bar(
        med,
        orientation="h",
        labels={"value": "€ per m²", "code_departement": ""},
        title="Median across areas, by département",
    )
    fig.update_layout(height=300, showlegend=False, margin={"l": 0, "r": 0, "t": 40, "b": 0})
    st.plotly_chart(fig, width="stretch")
    st.markdown(
        "Shop premises in Seine-Saint-Denis cost about **a third** of Paris prices, "
        "and Val-de-Marne is close behind. Hauts-de-Seine sits in between."
    )

st.subheader("How the prices were cleaned")
st.dataframe(
    funnel,
    hide_index=True,
    width="stretch",
    column_config={"step": "Step", "sales_left": "Sales left", "removed": "Removed"},
)
with st.expander("Why these rules?"):
    st.markdown(
        "- **One shop sold alone:** in DVF a sale can combine several properties (e.g. a shop, an apartment "
        "and a cellar) for one total price, which cannot be attributed to the shop.\n"
        "- **Normal sales only:** auctions, swaps, expropriations and off-plan sales do not reflect market prices.\n"
        "- **Outliers:** prices per m² are right-skewed, so the IQR rule is applied to their logarithm "
        "(kept range ≈ €600 to €51,000 per m²).\n"
        "- **Note:** these are sale prices, not rents. They indicate relative cost between areas."
    )
footer()
