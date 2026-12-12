"""Papers high on all four factors ("field starters"): how rare they are, which papers they are, and how they differ
from comparable papers on properties not used to build the factors.

A paper is high on all four if its within-year percentile is >= `threshold` on selection, variation, dispersal and
consolidation. Comparable papers: same publication year and within-year citation decile (5-year citers); for shares
that change mechanically with a count (COUNT_ADJUST in factor_profiles.py), also the same log2 bin of that count.
Each property's difference is the group mean of (value - mean of its cell), in standard deviations of the property,
with a bootstrap 95% interval.

Inputs: factor_profiles variables.parquet (per-paper properties), eclipse_scan papers.parquet (titles, citations),
the factor_profiles config (property labels).
Outputs (output_dir): starters.csv (papers high on all four, by citations), rarity.csv (observed vs expected under
independence, per threshold), profile.csv (matched differences), fields.csv (rate per 1,000 by field), summary.txt.
Figure (track figures folder): <run>_profile.

    uv run python src/shaky_foundations/scripts/field_starters.py configs/shaky_foundations/field_starters.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations import nature_style as ns
from src.shaky_foundations.scripts.factor_profiles import COUNT_ADJUST
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "variables_path", "papers_path", "profiles_config", "factor_names", "threshold",
            "rarity_thresholds", "figure_vars", "min_field_n", "n_boot", "seed", "top_n"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for key in ["variables_path", "papers_path", "profiles_config"]:
        if not Path(config[key]).exists():
            raise FileNotFoundError(f"FATAL: {config[key]} missing")


def all_high(names: list[str], t: float) -> pl.Expr:
    return pl.all_horizontal([pl.col(n) >= t for n in names])


def matched_profile(df: pl.DataFrame, props: list[str], n_boot: int, seed: int) -> pl.DataFrame:
    """Starters' mean of (value - cell mean), cell = year x citation decile (x count bin), in s.d. of the property."""
    rng = np.random.default_rng(seed)
    rows = []
    for v in props:
        keys = ["year", "cd"]
        d = df.drop_nulls(v)
        if v in COUNT_ADJUST:
            d = d.with_columns(_bin=pl.col(COUNT_ADJUST[v]).cast(pl.Float64).log(2).floor())
            keys.append("_bin")
        d = d.with_columns(dm=pl.col(v) - pl.col(v).mean().over(keys))
        sd = d[v].std()
        x = d.filter("starter")["dm"].to_numpy()
        boots = rng.choice(x, (n_boot, len(x))).mean(axis=1)
        rows.append({"var": v, "diff_sd": x.mean() / sd, "lo": np.quantile(boots, 0.025) / sd,
                     "hi": np.quantile(boots, 0.975) / sd, "n": len(x)})
    return pl.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    ns.apply()
    names, t = config["factor_names"], config["threshold"]

    labels = {v["col"]: v["label"] for g in load_config(config["profiles_config"])["groups"] for v in g["vars"]}
    var = pl.read_parquet(config["variables_path"])
    meta = (pl.read_parquet(config["papers_path"]).filter("in_factor_sample")
            .select("pid", "title", "cites_total_2025", "log_citers5"))
    df = var.join(meta, on="pid", how="inner")
    if df.height != var.height:
        raise ValueError(f"FATAL: {var.height - df.height} papers in variables_path lack metadata")
    df = df.with_columns(starter=all_high(names, t),
                         cd=(pl.col("log_citers5").rank().over("year") / pl.len().over("year") * 10).floor().clip(0, 9))

    # Rarity: observed vs expected if the four percentiles were independent.
    rar = pl.DataFrame([{"threshold": r, "observed": df.filter(all_high(names, r)).height,
                         "expected_independent": df.height * (1 - r) ** len(names)} for r in config["rarity_thresholds"]])
    rar.write_csv(out / "rarity.csv")

    st = df.filter("starter").sort("cites_total_2025", descending=True)
    st.select("title", "year", "field", "cites_total_2025", *names).write_csv(out / "starters.csv")

    props = [v for v in labels if v in df.columns]
    prof = matched_profile(df, props, config["n_boot"], config["seed"]).sort("diff_sd")
    prof.write_csv(out / "profile.csv")

    fields = (df.group_by("field").agg(n=pl.len(), n_starters=pl.col("starter").sum())
              .filter(pl.col("n") >= config["min_field_n"])
              .with_columns(per1000=pl.col("n_starters") / pl.col("n") * 1000).sort("per1000", descending=True))
    fields.write_csv(out / "fields.csv")

    # Figure: matched differences for selected properties (single column), in the order given in the config.
    fv = config["figure_vars"]
    p = prof.filter(pl.col("var").is_in(list(fv))).with_columns(pl.col("var").replace_strict({k: i for i, k in enumerate(fv)}, default=None).alias("o")).sort("o")
    fig, ax = plt.subplots(figsize=(ns.SINGLE, (14 + 5.2 * len(fv)) * ns.MM), layout="constrained")
    y = np.arange(p.height)
    ax.hlines(y, p["lo"], p["hi"], color=ns.INK, lw=0.9)
    ax.plot(p["diff_sd"], y, "o", color=ns.INK, ms=3.2, mec="white", mew=0.3)
    ax.axvline(0, color=ns.MUTED, lw=0.5, ls=ns.DASH, zorder=0)
    ax.set_yticks(y, [fv[v] for v in p["var"]])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.invert_yaxis()
    ax.set_xlabel("Difference from comparable papers (s.d.)")
    ns.save(fig, out, "profile")

    with pl.Config(tbl_rows=60, tbl_width_chars=220, fmt_str_lengths=80, float_precision=2):
        summ = (f"factor sample {df.height:,}; high on all four (>= {t}): {st.height:,} ({st.height / df.height:.4f})\n"
                f"starters by citation decile (0-9): {st.group_by('cd').len().sort('cd')['len'].to_list()}\n\n"
                f"rarity:\n{rar}\n\nmatched profile (same year x citation decile):\n{prof}\n\n"
                f"fields (>= {config['min_field_n']} papers):\n{fields}\n\n"
                f"top {config['top_n']} by citations:\n{st.select('title', 'year', 'field', 'cites_total_2025', *names).head(config['top_n'])}\n")
        (out / "summary.txt").write_text(summ)
        print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
