"""Shared data loaders for the notebooks and the dashboard.

Every loader returns a pandas DataFrame restricted to the study area
(départements 75, 92, 93, 94) and applies the commune-code fixes below,
so all analyses start from the same, consistent data.

The large raw files are read once with DuckDB and cached as small parquet
extracts in data/raw/work/ (git-ignored). Pass refresh=True to rebuild them.
"""

from __future__ import annotations

import json
import math
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
WORK = RAW / "work"
DEPARTEMENTS = ("75", "92", "93", "94")

# Communes that merged after some datasets were produced: old code -> current code.
# Pierrefitte-sur-Seine (93059) merged into Saint-Denis (93066) on 1 January 2025.
MERGED_COMMUNES = {"93059": "93066"}

SHOP = "Local industriel. commercial ou assimilé"
CAFE_NAF = "56.30Z"  # Débits de boissons (cafés and bars)


def _fix_codes(df: pd.DataFrame, column: str = "code_commune") -> pd.DataFrame:
    df[column] = df[column].replace(MERGED_COMMUNES)
    return df


def _deps_sql() -> str:
    return ", ".join(f"'{d}'" for d in DEPARTEMENTS)


def load_communes() -> pd.DataFrame:
    """One row per area (commune or Paris arrondissement): name, département, population, area."""
    df = pd.read_csv(RAW / "communes.csv", dtype={"code_commune": str, "code_departement": str})
    df["area_km2"] = df["code_commune"].map(_area_km2())
    df["density"] = df["population"] / df["area_km2"]
    return df


def _area_km2() -> dict[str, float]:
    """Surface of each area in km², computed from its boundary (equirectangular approximation, <1% error)."""
    geojson = json.loads((ROOT / "data" / "marts" / "communes.geojson").read_text(encoding="utf-8"))

    def ring_area(ring: list) -> float:
        lat0 = math.radians(sum(p[1] for p in ring) / len(ring))
        xy = [(math.radians(x) * 6371.0088 * math.cos(lat0), math.radians(y) * 6371.0088) for x, y in ring]
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(xy, xy[1:], strict=False))) / 2

    areas = {}
    for feature in geojson["features"]:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        areas[feature["properties"]["code"]] = sum(
            ring_area(poly[0]) - sum(ring_area(hole) for hole in poly[1:]) for poly in polygons
        )
    return areas


def load_income() -> pd.DataFrame:
    """INSEE Filosofi 2023: median standard of living (EUR/year) and poverty rate (%) per area."""
    path = RAW / "filosofi_communes.csv"
    if not path.exists():
        _build_income(path)
    return pd.read_csv(path, dtype={"code_commune": str})


def _build_income(path: Path) -> None:
    zip_path = RAW / "filosofi_2023_cc_csv.zip"
    with zipfile.ZipFile(zip_path) as z:
        data = pd.read_csv(z.open("DS_FILOSOFI_CC_2023_data.csv"), sep=";", dtype=str)
    codes = load_communes()["code_commune"]
    keep = (
        data["GEO"].isin(codes)
        & data["GEO_OBJECT"].isin(["COM", "ARM"])
        & data["FILOSOFI_MEASURE"].isin(["MED_SL", "PR_MD60"])
    )
    wide = data[keep].pivot_table(index="GEO", columns="FILOSOFI_MEASURE", values="OBS_VALUE", aggfunc="first")
    wide = wide.rename(columns={"MED_SL": "median_income", "PR_MD60": "poverty_rate"})
    wide = wide.rename_axis("code_commune").reset_index()[["code_commune", "median_income", "poverty_rate"]]
    wide.to_csv(path, index=False)


def load_sirene_food(refresh: bool = False) -> pd.DataFrame:
    """Sirene establishments with a food-and-drink NAF code (56.xx), open or closed."""
    path = WORK / "sirene_food_4deps.parquet"
    if refresh or not path.exists():
        WORK.mkdir(parents=True, exist_ok=True)
        source = (RAW / "sirene_etablissements.parquet").as_posix()
        df = duckdb.sql(f"""
            SELECT siret,
                   codeCommuneEtablissement        AS code_commune,
                   activitePrincipaleEtablissement AS naf,
                   etatAdministratifEtablissement  AS status,       -- A = active, F = closed
                   dateCreationEtablissement       AS date_created,
                   dateDebut                       AS date_status,  -- start of the current status
                   enseigne1Etablissement          AS shop_name
            FROM '{source}'
            WHERE left(codeCommuneEtablissement, 2) IN ({_deps_sql()})
              AND activitePrincipaleEtablissement LIKE '56.%'
        """).df()
        df.to_parquet(path)
    return _fix_codes(pd.read_parquet(path))


def load_dvf(refresh: bool = False) -> pd.DataFrame:
    """DVF property sales 2022-2025, all property types, one row per property in a sale."""
    path = WORK / "dvf_4deps.parquet"
    if refresh or not path.exists():
        WORK.mkdir(parents=True, exist_ok=True)
        source = (RAW / "dvf_*.csv.gz").as_posix()
        df = duckdb.sql(f"""
            SELECT id_mutation, date_mutation, nature_mutation, valeur_fonciere,
                   code_commune, code_departement, type_local, surface_reelle_bati, nombre_lots
            FROM read_csv('{source}', quote='"', union_by_name = true)
            WHERE code_departement IN ({_deps_sql()})
        """).df()
        df.to_parquet(path)
    return _fix_codes(pd.read_parquet(path))
