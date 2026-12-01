# Market Entry Explorer

[![Tests and lint](https://github.com/Ashki777/market-entry-explorer/actions/workflows/ci.yml/badge.svg)](https://github.com/Ashki777/market-entry-explorer/actions/workflows/ci.yml)

**Where should a specialty coffee chain open its next 3 shops in the Paris inner suburbs?**

An end-to-end analysis of footfall, spending power, competition and commercial property prices across the
142 areas of Paris and its inner suburbs (Hauts-de-Seine, Seine-Saint-Denis, Val-de-Marne), built on French
open data and delivered as an interactive dashboard.

**Live dashboard:** [market-entry-explorer-paris-coffee-shops.streamlit.app](https://market-entry-explorer-paris-coffee-shops.streamlit.app/)

## Recommendation

| Town | Why | Key numbers |
| --- | --- | --- |
| **Bourg-la-Reine** (92) | Most robust choice: in the top 3 under 34% of random weightings, more than any other town | €38,150 median income · 1.9 cafés per 10,000 residents · €4,657/m² |
| **Issy-les-Moulineaux** (92) | Largest market among the top candidates, plus daytime office workers | 67,700 residents · 16,000 per km² · €37,740 median income |
| **Fontenay-aux-Roses** (92) | Low-cost option: cheapest premises in the top 10, few cafés | €2,542/m² · 2.9 cafés per 10,000 · €30,640 median income |

Neuilly-sur-Seine ranks 3rd with the default weights thanks to the highest incomes (€56,030), but its shop
premises cost almost Paris prices (€9,849/m²). It is kept as an alternative for a premium flagship.
Full reasoning: [decision memo](reports/decision_memo.md).

## Key findings

1. **The suburbs are far less saturated.** Paris has 15.6 open cafés per 10,000 residents; the inner suburbs
   have 3.5 to 5.4. High-income towns such as Antony and Clamart have only 1.7.
2. **Shop premises cost two to three times less outside Paris.** Median prices per m² (2022–2025): Paris
   €9,160, Hauts-de-Seine €4,560, Val-de-Marne €3,200, Seine-Saint-Denis €2,900.
3. **The café market has recovered from COVID.** Closures exceeded openings in 2021, but 2025 was the best
   year since 2015, with 744 openings for 439 closures.
4. **The recommendation depends on priorities.** No town is in the top 3 under more than 34% of random
   weightings, so the dashboard lets the user set the weights and see the ranking change.

<p align="center">
  <img src="reports/figures/income_vs_cafes.png" width="49%" alt="Spending power vs café density">
  <img src="reports/figures/top15_scores.png" width="49%" alt="Top 15 towns and score breakdown">
</p>
<p align="center">
  <img src="reports/figures/shop_price_by_departement.png" width="49%" alt="Shop price per m² by département">
  <img src="reports/figures/cafe_openings_closures.png" width="49%" alt="Café openings and closures per year">
</p>

## Method

| Step | What | Where |
| --- | --- | --- |
| 1. Profiling | Checked each source and documented 8 data-quality issues (multi-property sales, a 2025 commune merger, placeholder dates, outliers…) | [`01_data_profiling`](notebooks/01_data_profiling.ipynb) |
| 2. Property cost | Cleaned 27,059 shop sales down to 14,270 reliable ones with 6 documented rules; median price per area | [`02_dvf_cleaning`](notebooks/02_dvf_cleaning.ipynb) |
| 3. Competition | Open cafés per 10,000 residents; openings and closures per year | [`03_competition`](notebooks/03_competition.ipynb) |
| 4. Scoring | Weighted percentile ranks on 4 criteria for 90 candidate towns; sensitivity analysis over 2,000 random weightings | [`04_scoring`](notebooks/04_scoring.ipynb) |

The same logic runs in the pipeline (`src/`), so the notebooks, the dashboard and the tests share one
implementation.

## Architecture

```
data.gouv.fr · insee.fr · geo.api.gouv.fr
        │  src/ingest/      download pinned releases into data/raw/   (git-ignored, ~3.5 GB)
        ▼
   src/data.py              read the large files with DuckDB, filter to the study area, fix commune codes
        │
   src/cleaning.py          DVF cleaning rules
   src/metrics.py           competition and market dynamics
   src/scoring.py           weighted scoring and sensitivity analysis
        │  src/build.py
        ▼
   data/marts/*.parquet     small tables (< 1 MB), committed, the only data the dashboard reads
        │
        ▼
   app/                     Streamlit dashboard: Summary, Demand, Competition, Property cost, Scoring
```

## Run it yourself

Requires Python 3.11+. The dashboard alone needs no download, since the marts are committed:

```bash
pip install -r requirements.txt
streamlit run app/Home.py
```

To rebuild everything from the raw data (about 4 GB of free disk space), on Windows PowerShell:

```powershell
.\run.ps1 setup    # virtual environment and all dependencies
.\run.ps1 data     # download the raw data (pinned releases, ~3.5 GB)
.\run.ps1 build    # clean the data and rebuild data/marts/
.\run.ps1 test     # 19 unit and data tests
.\run.ps1 app      # open the dashboard
```

Or with Docker: `docker build -t market-entry-explorer . && docker run -p 8501:8501 market-entry-explorer`

## Data sources

All data is published under the Licence Ouverte / Open Licence 2.0. Exact releases are pinned in
[`config/sources.yaml`](config/sources.yaml).

| Source | Producer | Release | Used for |
| --- | --- | --- | --- |
| [Base Sirene, stock of establishments](https://www.data.gouv.fr/datasets/base-sirene-des-entreprises-et-de-leurs-etablissements-siren-siret) | INSEE | 1 November 2026 | Cafés, openings and closures |
| [DVF géolocalisées](https://www.data.gouv.fr/datasets/demandes-de-valeurs-foncieres-geolocalisees) | DGFiP, Etalab | Sales 2022–2025 | Shop prices |
| [Filosofi](https://www.insee.fr/fr/statistiques/8984752) | INSEE | 2023 incomes | Spending power |
| [geo.api.gouv.fr](https://geo.api.gouv.fr) | INSEE, Etalab | Current | Population, boundaries |

## Limitations

- DVF prices are **sale prices**, not rents: they rank areas by cost but do not give the cost of a lease.
- NAF code 56.30Z groups specialty cafés with bars; it measures general competition, not direct competitors.
- Income and population describe **residents**, which understates demand in business districts.
- The analysis works at town level; choosing a street needs local footfall and transport data.

## Project structure

```
app/            Streamlit dashboard (Home.py + pages/)
config/         pinned data sources
data/marts/     small tables read by the dashboard (committed)
notebooks/      the analysis, step by step (01 to 04)
reports/        decision memo and figures
src/            pipeline: ingest, data loading, cleaning, metrics, scoring, build
tests/          unit tests (cleaning, scoring, download) and data tests (marts)
```

---
Built by [Ashkan Abbasian](https://www.linkedin.com/in/ashkanabbasian) · Master's in Data Science & AI, emlyon business school
