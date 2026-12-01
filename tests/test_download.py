"""Unit tests for the download script. No network needed."""

import pytest

from src.ingest.download import load_config, pick_resource

SIRENE_RESOURCES = [
    {"title": "Sirene : Fichier StockEtablissement - 01 novembre 2026", "format": "zip"},
    {"title": "Sirene : Fichier StockEtablissement - 01 novembre 2026 (format parquet)"},
    {"title": "Sirene : Fichier StockEtablissementHistorique - 01 novembre 2026 (format parquet)"},
    {"title": "Sirene : Fichier StockUniteLegale - 01 novembre 2026 (format parquet)"},
]


def test_pick_resource_avoids_the_historique_file():
    picked = pick_resource(SIRENE_RESOURCES, "StockEtablissement - .*format parquet")
    assert "Historique" not in picked["title"]
    assert picked["title"].endswith("(format parquet)")


def test_pick_resource_fails_when_ambiguous():
    with pytest.raises(ValueError):
        pick_resource(SIRENE_RESOURCES, "StockEtablissement")


def test_pick_resource_fails_when_missing():
    with pytest.raises(ValueError):
        pick_resource(SIRENE_RESOURCES, "does not exist")


def test_config_is_complete():
    config = load_config()
    assert config["departements"] == ["75", "92", "93", "94"]
    for name, source in config["sources"].items():
        assert source["kind"] in {"datagouv", "url"}, name
        assert source["file"], name
        assert source["pinned_url"].startswith("https://"), name
        if source["kind"] == "datagouv":
            assert source["dataset_id"] and source["title_pattern"], name
