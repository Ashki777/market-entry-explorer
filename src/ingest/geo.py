"""Fetch commune names, population and boundaries from geo.api.gouv.fr.

Usage (from the project root):
    python -m src.ingest.geo

Writes:
    data/raw/communes.csv          one row per commune: code, name, departement, population
    data/marts/communes.geojson    boundaries for the dashboard maps (small, committed)

Paris is replaced by its 20 arrondissements (codes 75101-75120), because DVF and
Sirene both use arrondissement codes, and Paris as one unit would hide everything.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from typing import Any

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
MARTS_DIR = ROOT / "data" / "marts"
BASE = "https://geo.api.gouv.fr"
FIELDS = "nom,code,codeDepartement,population,contour"
PARIS = "75056"


def get_geojson(url: str) -> list[dict[str, Any]]:
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    return resp.json().get("features", [])


def communes_of(dep: str) -> list[dict[str, Any]]:
    return get_geojson(f"{BASE}/departements/{dep}/communes?fields={FIELDS}&format=geojson&geometry=contour")


def paris_arrondissements() -> list[dict[str, Any]]:
    """Paris arrondissements. Check this endpoint first if Paris looks wrong on the map."""
    return get_geojson(
        f"{BASE}/communes?codeDepartement=75&type=arrondissement-municipal"
        f"&fields={FIELDS}&format=geojson&geometry=contour"
    )


def round_coords(geometry: dict[str, Any], digits: int = 5) -> dict[str, Any]:
    """Round coordinates (about 1 m precision) to keep the GeoJSON small."""

    def rnd(x: Any) -> Any:
        if isinstance(x, list):
            return [rnd(v) for v in x]
        return round(x, digits) if isinstance(x, float) else x

    return {**geometry, "coordinates": rnd(geometry["coordinates"])}


def main() -> int:
    with open(ROOT / "config" / "sources.yaml", encoding="utf-8") as f:
        deps = yaml.safe_load(f)["departements"]

    features: list[dict[str, Any]] = []
    for dep in deps:
        feats = communes_of(dep)
        print(f"[geo] departement {dep}: {len(feats)} communes")
        features.extend(feats)

    if "75" in deps:
        arr = paris_arrondissements()
        if arr:
            features = [f for f in features if f["properties"]["code"] != PARIS] + arr
            print(f"[geo] Paris replaced by {len(arr)} arrondissements")
        else:
            print("[warn] no Paris arrondissements returned; Paris stays as one commune (75056)")

    for f in features:
        f["geometry"] = round_coords(f["geometry"])

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MARTS_DIR.mkdir(parents=True, exist_ok=True)

    with open(RAW_DIR / "communes.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["code_commune", "nom_commune", "code_departement", "population"])
        for feat in features:
            p = feat["properties"]
            dep = p.get("codeDepartement") or p["code"][:2]
            writer.writerow([p["code"], p["nom"], dep, p.get("population")])

    geojson = {"type": "FeatureCollection", "features": features}
    out = MARTS_DIR / "communes.geojson"
    out.write_text(json.dumps(geojson, ensure_ascii=False), encoding="utf-8")
    print(f"[geo] {len(features)} areas written; map file is {out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
