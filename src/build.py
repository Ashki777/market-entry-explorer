"""Build the small tables the dashboard reads (data/marts/), from the raw data.

Usage (from the project root):  python -m src.build
"""

from __future__ import annotations

import sys

from src.cleaning import clean_shop_sales, price_per_area
from src.data import ROOT, load_communes, load_dvf, load_income, load_sirene_food
from src.metrics import competition_per_area, dynamics
from src.scoring import rank_towns, top3_frequency

MARTS = ROOT / "data" / "marts"


def main() -> int:
    MARTS.mkdir(parents=True, exist_ok=True)
    communes = load_communes()
    sirene = load_sirene_food()
    dvf = load_dvf()

    clean, funnel = clean_shop_sales(dvf)
    prices = price_per_area(clean, communes)
    competition = competition_per_area(sirene, communes)

    areas = (
        communes.merge(load_income(), on="code_commune", how="left")
        .merge(competition, on="code_commune", how="left")
        .merge(prices, on="code_commune", how="left")
    )
    ranking = rank_towns(areas)
    robust = top3_frequency(areas).rename("top3_share").rename_axis("code_commune").reset_index()
    ranking = ranking.merge(robust, on="code_commune", how="left")

    sirene_dep = sirene.assign(code_departement=sirene["code_commune"].str[:2])
    outputs = {
        "areas": areas,
        "scores": ranking,
        "price_funnel": funnel,
        "cafe_dynamics": dynamics(sirene),
        "cafe_dynamics_by_dep": dynamics(sirene_dep, by="code_departement"),
    }
    for name, df in outputs.items():
        df.to_parquet(MARTS / f"{name}.parquet", index=False)
        print(f"[mart] {name}: {len(df):,} rows -> data/marts/{name}.parquet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
