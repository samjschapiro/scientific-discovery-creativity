"""Load and score works on the 14-metric, five-dimension model (metrics14.parquet + pooled14 loadings).

Scoring as before (award_profile.py): within-field-year percentile ranks of the metrics, standardised, regression
scores z @ R^-1 @ L with R the field's own correlation matrix and L the pooled loadings (all five columns, so the
reference-list method factor absorbs its own variance), then each dimension's percentile within field-year.
Callers keep the four named dimensions; the reference-list factor is a method factor and is not interpreted.
"""

import numpy as np
import polars as pl

NAMED = ["Disruption", "Surprise", "Impact", "Convergence"]


def read_loadings(path: str) -> tuple[list[str], list[str], np.ndarray]:
    lo = pl.read_csv(path)
    dims = [c for c in lo.columns if c != "measure"]
    return lo["measure"].to_list(), dims, lo.select(dims).to_numpy()


def load_field(metrics_path: str, field: str, years: list[int], metrics: list[str]) -> pl.DataFrame:
    """One field's works: wid, yr, gap (raw gap-closing flag), all_cites and the metric columns (raw values)."""
    y0, y1 = years
    return (pl.scan_parquet(metrics_path).filter((pl.col("field") == field) & pl.col("yr").is_between(y0, y1))
            .select("wid", "yr", "gap", "all_cites", *metrics).collect())


def score(d: pl.DataFrame, metrics: list[str], dims: list[str], L: np.ndarray) -> pl.DataFrame:
    """Dimension percentiles (0-1, within year) for the rows of d, in d's order: wid, yr, gap, all_cites, *dims."""
    r = d.with_columns([((pl.col(c).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(c) for c in metrics])
    x = r.select(metrics).to_numpy()
    s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(np.corrcoef(x, rowvar=False), L)
    return (pl.concat([d.select("wid", "yr", "gap", "all_cites"), pl.DataFrame({k: s[:, j] for j, k in enumerate(dims)})],
                      how="horizontal")
            .with_columns([((pl.col(k).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(k) for k in dims]))
