"""Market Entry Explorer: summary page. Run with: streamlit run app/Home.py"""

from __future__ import annotations

import streamlit as st
from common import DEP_LABELS, area_map, footer, load, setup_page

setup_page("Summary")
areas, scores, funnel = load("areas"), load("scores"), load("price_funnel")

st.title("Market Entry Explorer")
st.markdown(
    "**Where should a specialty coffee chain open its next 3 shops in the Paris inner suburbs?** "
    "This dashboard combines footfall, spending power, competition and shop prices for the "
    "142 areas of Paris and its inner suburbs (départements 92, 93 and 94)."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Areas analysed", f"{len(areas)}")
c2.metric("Candidate suburban towns", f"{len(scores)}")
c3.metric("Open cafés and bars", f"{int(areas['open_cafes'].sum()):,}")
c4.metric("Clean shop sales 2022–2025", f"{int(funnel['sales_left'].iloc[-1]):,}")

st.subheader("Recommendation")
RECOMMENDED = {
    "Bourg-la-Reine": "The most robust choice: good incomes, very few cafés, moderate premises.",
    "Issy-les-Moulineaux": "The largest market: dense, wealthy, with office workers during the day.",
    "Fontenay-aux-Roses": "The low-cost option: cheapest premises in the top 10 and few cafés.",
}
picks = scores.set_index("nom_commune").loc[list(RECOMMENDED)]
for col, (name, town) in zip(st.columns(3), picks.iterrows(), strict=True):
    with col, st.container(border=True):
        st.markdown(f"### {name}")
        st.caption(f"{DEP_LABELS[town['code_departement']]} · rank {int(town['rank'])} with default weights")
        st.write(RECOMMENDED[name])
        st.markdown(
            f"- **{town['density']:,.0f}** residents per km²\n"
            f"- **€{town['median_income']:,.0f}** median income\n"
            f"- **{town['cafes_per_10k']:.1f}** cafés per 10,000 residents\n"
            f"- **€{town['median_price_m2']:,.0f}** per m² for shop premises\n"
            f"- In the top 3 under **{town['top3_share']:.0%}** of random weightings"
        )

st.info(
    "**Why not Neuilly-sur-Seine?** It ranks 3rd with the default weights thanks to the highest incomes "
    "of all candidates, but its premises cost almost Paris prices (about €9,850 per m²) and it reaches the "
    "top 3 under fewer weightings than Fontenay-aux-Roses. It remains an option for a premium flagship. "
    "Test your own priorities on the **Scoring** page."
)

st.subheader("Location score by town")
st.plotly_chart(
    area_map(scores, "score", "Score", scale="Viridis", hover=["rank"]),
    width="stretch",
)
st.caption("Only candidate towns are coloured: suburbs with 20,000+ residents and a reliable shop price.")

with st.expander("How to read this dashboard"):
    st.markdown(
        "- **Demand**: where people live and how much they earn.\n"
        "- **Competition**: how many cafés already serve each area, and how the market evolves.\n"
        "- **Property cost**: median price per m² of shop premises, after cleaning.\n"
        "- **Scoring**: combine the four criteria with your own weights and see the ranking change."
    )
footer()
