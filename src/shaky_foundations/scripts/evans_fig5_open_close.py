"""Paper Figure 5 (Evans house style): how papers that open a gap differ from papers that close one.

Papers are restricted to those Kedrick et al. (2025) labelled (their replication figure2_real.csv, MAG paper ids,
which equal OpenAlex work ids for these years), and grouped per (paper, field):
  opens a gap        Kedrick gap opener (always introduces a new concept pair)
  new pair only      introduces a new concept pair but opens no gap (Kedrick's comparison group)
  closes a gap       fills a gap in the field's concept map (size_H0 > 0; Luo & Evans) and is not an opener
  neither            none of the above
Paper ids that Kedrick's file labels inconsistently are dropped.

  a  median percentile - 50 on each dimension per group (bootstrap 95% CI)
  b  distributions (reflected kernel density) of disruption, surprise and impact percentiles per group

Dimension scores are computed as award_profile computes them: within-field-year percentile ranks of the ten metrics,
regression scores on the pooled loadings with each field's own correlation matrix, then the percentile of each score
within field and year (all papers of the field, before restricting to Kedrick-labelled ones).

    uv run python src/shaky_foundations/scripts/evans_fig5_open_close.py configs/shaky_foundations/evans_fig5_open_close.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import duckdb
import numpy as np
import polars as pl

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from src.shaky_foundations.evans_style import (DIM_COLORS, DIM_ORDER, GREY_LINE, GREY_TEXT, INK, MM, evans_style,
                                               panel_letter, save_camera_ready)
from src.shaky_foundations.scripts.award_profile import COLS, rank_within
from src.shaky_foundations import metrics14 as m14
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "loadings_path", "kedrick_path", "years", "groups",
            "n_boot", "kde_n", "bandwidth", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["measures_path", "fields_path", "loadings_path", "kedrick_path", "metrics_path"]:
        if k not in config:
            continue
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")


def kedrick_labels(path: str, cache: Path) -> pl.DataFrame:
    """paperid -> class (opens / newpair / none), dropping ids with conflicting labels."""
    if not cache.exists():
        duckdb.connect().execute(f"""
            COPY (SELECT paperid AS wid,
                         CASE WHEN max(GapOpenersWithNovelPair) = 1 THEN 'opens'
                              WHEN max(NonGapOpenersWithNovelPair) = 1 THEN 'newpair' ELSE 'none' END AS kclass
                  FROM read_csv_auto('{path}') GROUP BY paperid
                  HAVING count(DISTINCT (GapOpenersWithNovelPair, NonGapOpenersWithNovelPair,
                                         NonGapOpenersWithoutNovelPair)) = 1) TO '{cache}' (FORMAT PARQUET)""")
    return pl.read_parquet(cache)


def kde01(x: np.ndarray, grid: np.ndarray, bw: float) -> np.ndarray:
    xs = np.concatenate([x, -x, 2 - x])
    return np.exp(-0.5 * ((grid[:, None] - xs[None, :]) / bw) ** 2).sum(1) / (len(x) * bw * np.sqrt(2 * np.pi))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    validate_config(config)
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])

    kl = kedrick_labels(config["kedrick_path"], out / "kedrick_labels.parquet")
    print("Kedrick labels:", kl.group_by("kclass").len().sort("kclass").rows(), flush=True)
    rot = None if "metrics_path" in config else pl.read_csv(config["loadings_path"]).select(DIM_ORDER).to_numpy()
    y0, y1 = config["years"]
    meas = (pl.scan_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    fields = sorted(pl.scan_parquet(config["fields_path"]).select("field").unique().collect()["field"].to_list())
    parts = []
    use14 = "metrics_path" in config   # 14-metric, five-dimension model; reference-list method factor dropped
    if use14:
        mets, all_dims, L = m14.read_loadings(config["loadings_path"])
    for f in fields:
        if use14:
            d = m14.load_field(config["metrics_path"], f, config["years"], mets)
            sc = (m14.score(d, mets, all_dims, L).select("wid", "yr", pl.col("gap").alias("closes"), *DIM_ORDER)
                  .join(kl, on="wid", how="inner").with_columns(pl.lit(f).alias("field")))
            parts.append(sc)
            print(f"  {f}: {d.height:,} scored, {sc.height:,} with a Kedrick label", flush=True)
            continue
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").join(meas, on="wid", how="inner").drop_nulls(COLS).collect())
        r = rank_within(d, COLS, ["yr"])
        x = r.select(COLS).to_numpy()
        s = ((x - x.mean(0)) / x.std(0)) @ np.linalg.solve(np.corrcoef(x, rowvar=False), rot)
        sc = (pl.DataFrame({"wid": d["wid"], "yr": d["yr"], "closes": d["size_H0"] > 0,
                            **{k: s[:, j] for j, k in enumerate(DIM_ORDER)}})
              .with_columns([((pl.col(k).rank("average").over("yr") - 0.5) / pl.len().over("yr")).alias(k)
                             for k in DIM_ORDER])
              .join(kl, on="wid", how="inner").with_columns(pl.lit(f).alias("field")))
        parts.append(sc)
        print(f"  {f}: {d.height:,} scored, {sc.height:,} with a Kedrick label", flush=True)
    p = pl.concat(parts).with_columns(
        pl.when(pl.col("kclass") == "opens").then(pl.lit("opens"))
        .when(pl.col("kclass") == "newpair").then(pl.lit("newpair"))
        .when(pl.col("closes")).then(pl.lit("closes")).otherwise(pl.lit("neither")).alias("group"))
    p.select("wid", "field", "yr", "group", "closes", *DIM_ORDER).write_parquet(out / "papers.parquet")
    print(p.group_by("group").len().sort("group").rows())
    print("openers that also close a gap:", round(float(p.filter(pl.col("group") == "opens")["closes"].mean()), 3))

    groups = config["groups"]
    rows = []
    for g in groups:
        sub = p.filter(pl.col("group") == g["key"])
        n = sub.height
        r = {"group": g["key"], "n": n}
        for d in DIM_ORDER:
            v = sub[d].to_numpy() * 100
            m = min(n, 20000)  # bootstrap on a subsample for large groups: CI of the median is already tiny
            boot = [np.median(rng.choice(v, m)) for _ in range(config["n_boot"])]
            r[d] = float(np.median(v)) - 50
            lo, hi = np.percentile(boot, [2.5, 97.5]) - 50
            scale = np.sqrt(m / n)  # rescale the subsample CI half-width to the full group
            r[f"{d}_lo"], r[f"{d}_hi"] = r[d] - (r[d] - lo) * scale, r[d] + (hi - r[d]) * scale
        rows.append(r)
    summ = pl.DataFrame(rows)
    summ.write_csv(out / "summary.csv")
    print(summ.select("group", "n", *[pl.col(c).round(1) for c in DIM_ORDER]))

    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 118 * MM))
    panel_letter(fig, 0.005, 0.995, "a")
    axa = fig.add_axes([0.08, 0.58, 0.9, 0.34])
    wbar = 0.8 / len(groups)
    for j, g in enumerate(groups):
        r = summ.filter(pl.col("group") == g["key"]).to_dicts()[0]
        xs = np.arange(len(DIM_ORDER)) + (j - (len(groups) - 1) / 2) * wbar
        axa.bar(xs, [r[d] for d in DIM_ORDER], width=wbar * 0.9, color=g["color"], lw=0,
                label=f'{g["label"]} ({r["n"]:,})', hatch=g.get("hatch"), ec="white")
        axa.vlines(xs, [r[f"{d}_lo"] for d in DIM_ORDER], [r[f"{d}_hi"] for d in DIM_ORDER], color=INK, lw=0.5)
    axa.axhline(0, color=INK, lw=0.6)
    axa.set_xticks(range(len(DIM_ORDER)), DIM_ORDER)
    for t, d in zip(axa.get_xticklabels(), DIM_ORDER):
        t.set_color(DIM_COLORS[d])
    axa.tick_params(axis="x", length=0)
    axa.spines["bottom"].set_visible(False)
    axa.set_ylabel("Median percentile − 50")
    axa.set_title("Opening a gap and closing one leave different signatures", pad=6)
    axa.legend(loc="upper left", ncol=4, fontsize=6.2, handlelength=1.2, columnspacing=1.4, bbox_to_anchor=(0, 1.0))
    lo_ = summ.select([pl.col(f"{d}_lo") for d in DIM_ORDER]).min_horizontal().min()
    hi_ = summ.select([pl.col(f"{d}_hi") for d in DIM_ORDER]).max_horizontal().max()
    axa.set_ylim(min(lo_, 0) * 1.3 - 2, hi_ * 1.3)

    panel_letter(fig, 0.005, 0.44, "b")
    grid = np.linspace(0, 1, 201)
    for i, d in enumerate(DIM_ORDER):
        ax = fig.add_axes([0.08 + i * 0.235, 0.09, 0.2, 0.27])
        for g in groups:
            v = p.filter(pl.col("group") == g["key"])[d].to_numpy()
            if len(v) > config["kde_n"]:
                v = rng.choice(v, config["kde_n"], replace=False)
            ax.plot(grid * 100, kde01(v, grid, config["bandwidth"]), color=g["color"], lw=1.3, ls=g.get("ls", "-"))
        ax.axhline(1, color=GREY_LINE, lw=0.8, ls=(0, (2, 1.5)))
        ax.set_xlim(0, 100)
        ax.set_xticks([0, 50, 100])
        ax.set_ylim(0, None)
        ax.set_title(d, color=DIM_COLORS[d], pad=4)
        if i == 0:
            ax.set_ylabel("Density")
    fig.text(0.53, 0.025, "Percentile within field and year", ha="center", fontsize=7.5)
    fig.text(0.985, 0.005, "Colours as in a. Dashed: all papers (uniform).", ha="right", fontsize=6, color=GREY_TEXT)
    save_camera_ready(fig, out, "open_close")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
