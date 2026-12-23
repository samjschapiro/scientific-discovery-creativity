"""Camera-ready figure: the four dimensions of award-winning papers over time.

Two figures (config `figures`): CS best papers alone, coloured by dimension, and all award sets together. A line
(config `sets`) may pool several set/award_type keys through `members`.
One panel per dimension (impact, surprise, disruption: median within-field-year percentile; convergence: share of
papers closing a gap, against the share for all papers of the same fields and years). Each award set is smoothed over
publication years with a centred rolling window (its own `window`, wider for small sets); years whose window holds
fewer than `min_n` papers are dropped. Medians carry bootstrap 95%
intervals, shares Wilson intervals. In each set's colour, dashed: the median (50) or the gap-closing share of all papers in its fields and years.

Inputs: award_profile's award_papers.parquet (scores already within field-year, pooled loadings) and the 19-field
fields.parquet for gap-closing base rates. Evans-lab house style (Gill Sans, panel titles, open axes, continuous yearly lines, grey baselines), 183 mm wide,
PDF + 600 dpi PNG. Output goes to data/shaky_foundations/figures/ with the run name as prefix.

    uv run python src/shaky_foundations/scripts/award_trends_figure.py configs/shaky_foundations/award_trends_figure.yaml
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

from src.shaky_foundations.evans_style import scale_fonts
from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.nature_figures import INK, MM

GREY_LINE = "#9a9a9a"
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "fields_path", "sets", "figures", "min_n", "n_boot", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["award_papers_path"], config["fields_path"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def summarise(a: pl.DataFrame, base: pl.DataFrame, sets: list[dict], min_n: int, n_boot: int, rng) -> pl.DataFrame:
    """Per award set and publication year: centred rolling window of +-`window` years (per set). Medians with
    bootstrap CIs, gap share with Wilson CI, and the gap-closing share of all papers in the same fields and years."""
    a = a.join(base, on=["field", "yr"], how="left")
    rows = []
    for x in sets:
        g, h = a.filter(pl.col("key") == x["key"]), x["window"]
        for y in range(int(g["yr"].min()), int(g["yr"].max()) + 1):
            b = g.filter((pl.col("yr") >= y - h) & (pl.col("yr") <= y + h))
            n = len(b)
            if n < min_n:
                continue
            r = {"key": x["key"], "yr": y, "n": n}
            for d in ["Impact", "Surprise", "Disruption"]:
                v = b[d].to_numpy() * 100
                boot = np.median(v[rng.integers(0, n, (n_boot, n))], axis=1)
                r[d], r[f"{d}_lo"], r[f"{d}_hi"] = float(np.median(v)), *np.percentile(boot, [2.5, 97.5]).tolist()
            k = int(b["gap"].sum())
            lo_, hi_ = wilson(k, n)
            r["gap"], r["gap_lo"], r["gap_hi"] = 100 * k / n, 100 * lo_, 100 * hi_
            r["gap_base"] = 100 * float(b["gap_base"].mean())
            rows.append(r)
    return pl.DataFrame(rows)


def save(fig, out: Path, name: str, font_scale: float = 1.0, paper_figure: str | None = None) -> None:
    """Evans-style camera-ready figures go to data/shaky_foundations/figures/camera_ready/."""
    if font_scale != 1.0:
        scale_fonts(fig, font_scale)
    base = figure_path(paper_figure or out, name, camera_ready=True)
    fig.savefig(base.with_suffix(".pdf"))
    fig.savefig(base.with_suffix(".png"), dpi=600)
    plt.close(fig)
    print(f"  {base}.{{pdf,png}}")


def evans_style(font: str) -> None:
    """House style of Evans-lab figures: Gill Sans, panel titles, open axes, no grid, outward ticks."""
    plt.rcParams.update({
        "font.family": font, "font.size": 7, "axes.labelsize": 7.5, "axes.titlesize": 8.5, "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5, "legend.fontsize": 6.2, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
        "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.direction": "out",
        "ytick.direction": "out", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "figure.facecolor": "white",
        "legend.frameon": False})


PANELS = [("Impact", "Impact"), ("Surprise", "Surprise"), ("Disruption", "Disruption"), ("gap", "Convergence")]


def plot(out: Path, f: dict, sets: list[dict], s: pl.DataFrame, a: pl.DataFrame, cfg: dict) -> None:
    """f['color_by'] == 'dimension': one set, each panel in its dimension's colour (cfg['dimension_colors']);
    otherwise one line per set in the set's colour and line style. Grey: all papers of the same fields and years."""
    by_dim = f.get("color_by") == "dimension"
    fig, axes = plt.subplots(1, 4, figsize=(183 * MM, (58 if by_dim else 72) * MM))
    fig.subplots_adjust(left=0.08, right=0.99, bottom=0.19 if by_dim else 0.33, top=0.84, wspace=0.42)
    for i, (ax, (col, title)) in enumerate(zip(axes, PANELS)):
        for x in sets:
            b = s.filter(pl.col("key") == x["key"])
            c = cfg["dimension_colors"][col] if by_dim else x["color"]
            ls = x.get("ls", "-")
            if col == "gap":
                ax.plot(b["yr"], b["gap_base"], color=GREY_LINE, lw=0.8, ls=ls, zorder=1)
            ax.fill_between(b["yr"], b[f"{col}_lo"], b[f"{col}_hi"], color=c, alpha=0.16 if by_dim else 0.07, lw=0,
                            zorder=2)
            ax.plot(b["yr"], b[col], color=c, lw=1.4, ls=ls, zorder=3, label=x["label"])
        if col != "gap":
            ax.axhline(50, color=GREY_LINE, lw=0.8, zorder=1)
            ax.set_ylim(0, 100)
            ax.set_yticks([0, 25, 50, 75, 100])
        else:
            ax.set_ylim(0, 60)
            ax.set_yticks([0, 20, 40, 60])
        ax.set_xlim(1993, 2019)
        ax.set_xticks([1995, 2005, 2015])
        ax.set_title(title, pad=4)
        ax.text(-0.2 if i == 0 else -0.12, 1.1, "abcd"[i], transform=ax.transAxes, fontsize=13, va="bottom")
    axes[0].set_ylabel("Median percentile")
    axes[3].set_ylabel("Share closing a gap (%)", labelpad=1)
    fig.text(0.5, 0.03 if by_dim else 0.19, "Publication Year", ha="center", fontsize=8.5)
    if f.get("note"):
        axes[2].text(0.97, 0.97, f["note"], transform=axes[2].transAxes, ha="right", va="top", fontsize=6)
    from matplotlib.lines import Line2D
    if by_dim:
        x = sets[0]
        n = int(a.filter(pl.col("key") == x["key"]).height)
        axes[1].legend([Line2D([], [], color=INK, lw=1.4), Line2D([], [], color=GREY_LINE, lw=0.8)],
                       [f'{x["label"]} (n = {n:,})', "All papers, same\nfield and year"], loc="lower left",
                       handlelength=1.4, borderaxespad=0.2)
    else:
        h = [Line2D([], [], color=x["color"], lw=1.4, ls=x.get("ls", "-")) for x in sets]
        lab = [f'{x["label"]} ({a.filter(pl.col("key") == x["key"]).height})' for x in sets]
        h.append(Line2D([], [], color=GREY_LINE, lw=0.8))
        lab.append("All papers, same fields and years")
        fig.legend(h, lab, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.0), handlelength=2.4,
                   columnspacing=2.0)
    save(fig, out, f["name"], font_scale=cfg.get("font_scale", 1.0), paper_figure=f.get("paper_figure"))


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

    sets = config["sets"]
    a = pl.read_parquet(config["award_papers_path"]).drop_nulls(["Disruption", "field"])
    # a line may pool several set/award_type keys (`members`); a paper is counted once per line
    member = {m: x["key"] for x in sets for m in x.get("members", [x["key"]])}
    a = a.with_columns(pl.concat_str(["set", "award_type"], separator="/").replace_strict(member, default=None).alias("key")) \
         .drop_nulls("key").unique(["key", "wid"])
    fy = a.select("field", "yr").unique()
    base = (pl.scan_parquet(config["fields_path"]).filter(pl.col("size_H0").is_not_null())
            .join(fy.lazy(), on=["field", "yr"], how="semi")
            .group_by("field", "yr").agg((pl.col("size_H0") > 0).mean().alias("gap_base")).collect())
    s = summarise(a, base, sets, config["min_n"], config["n_boot"], rng)
    s.write_csv(out / "bins.csv")
    pl.Config.set_tbl_rows(40)
    print(s.group_by("key").agg(pl.col("yr").min().alias("first"), pl.col("yr").max().alias("last"),
                                pl.col("n").min().alias("min_n")))
    print("papers per set:", a.group_by("key").len().rows())

    evans_style(config.get("font", "Gill Sans"))
    by_key = {x["key"]: x for x in sets}
    for f in config["figures"]:
        plot(out, f, [by_key[k] for k in f["sets"]], s, a, config)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
