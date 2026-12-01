"""Location scoring: weighted percentile ranks (see notebooks/04_scoring.ipynb).

Pure pandas/numpy so the dashboard, the notebook and the tests share the exact same logic.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# column: (label, higher_is_better)
CRITERIA: dict[str, tuple[str, bool]] = {
    "density": ("Footfall", True),
    "median_income": ("Spending power", True),
    "cafes_per_10k": ("Low competition", False),
    "median_price_m2": ("Affordable premises", False),
}
DEFAULT_WEIGHTS: dict[str, float] = {
    "density": 0.30,
    "median_income": 0.30,
    "cafes_per_10k": 0.20,
    "median_price_m2": 0.20,
}
MIN_POPULATION = 20_000


def candidates(areas: pd.DataFrame) -> pd.DataFrame:
    """Suburban towns (not Paris) with enough residents and a reliable shop price."""
    keep = (areas["code_departement"] != "75") & (areas["population"] >= MIN_POPULATION) & areas["reliable"]
    return areas[keep].copy()


def add_ranks(df: pd.DataFrame) -> pd.DataFrame:
    """Percentile rank of each criterion, oriented so that 1 is always best."""
    out = df.copy()
    n = len(out)
    for col, (_, higher_is_better) in CRITERIA.items():
        rank = out[col].rank(pct=True)
        out[f"r_{col}"] = rank if higher_is_better else 1 - rank + 1 / n
    return out


def score(df: pd.DataFrame, weights: dict[str, float]) -> pd.Series:
    """Weighted average of the percentile ranks. Weights are normalised to sum to 1."""
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("At least one weight must be positive")
    return sum((w / total) * df[f"r_{col}"] for col, w in weights.items())


def rank_towns(areas: pd.DataFrame, weights: dict[str, float] | None = None) -> pd.DataFrame:
    """Candidates with their ranks and score, best first (rank 1 = best)."""
    ranked = add_ranks(candidates(areas))
    ranked["score"] = score(ranked, weights or DEFAULT_WEIGHTS)
    ranked = ranked.sort_values("score", ascending=False).reset_index(drop=True)
    ranked.insert(0, "rank", ranked.index + 1)
    return ranked


def top3_frequency(areas: pd.DataFrame, n_draws: int = 2_000, seed: int = 42) -> pd.Series:
    """Share of random weightings (Dirichlet) under which each town ranks in the top 3."""
    ranked = add_ranks(candidates(areas))
    rng = np.random.default_rng(seed)
    counts = pd.Series(0, index=ranked["code_commune"].values)
    for w in rng.dirichlet(np.ones(len(CRITERIA)), size=n_draws):
        s = score(ranked, dict(zip(CRITERIA, w, strict=True)))
        counts[ranked.loc[s.nlargest(3).index, "code_commune"].values] += 1
    return (counts / n_draws).sort_values(ascending=False)
