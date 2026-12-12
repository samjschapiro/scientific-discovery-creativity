"""What did each high-displacement paper displace? The references whose audience it took over.

For focal paper p (year T) and each reference r of p inside the corpus (references outside the corpus have no year
or citation history here, so they are counted but not ranked):

  pre_r   corpus papers citing r in [T - w, T - 1]
  post_r  corpus papers citing r in [T + 1, T + w]
  growth  log((post_r + 1) / (pre_r + 1))
  expected growth: the median growth, over the same windows, of every corpus paper published in the same year as r
          with a similar pre count (same floor(log2(pre)) bin). This removes ageing and corpus growth.
  excess  growth - expected (negative: r lost more of its audience than comparable papers did)
  co      papers in the post window citing both p and r (shared audience)
  bypass  share of p's post-window citers that do not cite r

A reference counts as displaced by p when it had an established audience (pre_r >= min_pre), shares an audience
with p (co >= min_cocite), and its growth fell short of expected by more than `min_shortfall` (log units). The
`top_k` largest shortfalls are listed per paper. This is
association, not proof: other papers may have drawn r's audience away too, and the bypass share says how far p's
own users did without r.

Focal papers: every landmark in the factor sample, plus the most-cited notable papers high on displacement.
Landmarks low on displacement serve as a check: their references should show little excess decline.

Outputs (output_dir): references.parquet (every in-corpus reference of every focal paper with its metrics),
displaced.csv (top_k per focal paper), focal.csv (per paper summary), summary.txt.
Figure (track figures folder): <run>_eclipse (yearly citations of the `figure_n` clearest cases, one per focal
paper: a focal paper and the reference whose audience fell furthest short of expected).

    uv run python src/shaky_foundations/scripts/displaced_references.py configs/shaky_foundations/displaced_references.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import matplotlib.ticker
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.data import open_lacuna
from src.shaky_foundations.figures import figure_path
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "lacuna_dir", "lacuna_package", "landmarks_config", "landmark_scores_path",
            "notable_scores_path", "window_years", "min_pre", "min_cocite", "top_k", "hi", "notable_top_n",
            "min_shortfall", "figure_n", "figure_min_pre", "figure_max_year"]
INK, MUTED, GRID, BLUE, ORANGE = "#0b0b0b", "#52514e", "#e6e5e1", "#257de0", "#f47230"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["landmarks_config"], config["landmark_scores_path"], config["notable_scores_path"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def focal_papers(con, config: dict) -> pl.DataFrame:
    """Landmarks (all) + top notable papers high on displacement, resolved to canonical pids by title and year."""
    lms = load_config(config["landmarks_config"])["landmarks"]
    lscore = pl.read_csv(config["landmark_scores_path"]).select("label", "year", disp=pl.col("F3_pct"),
                                                                sel=pl.col("F1_pct"), var=pl.col("F2_pct"))
    lm = (pl.DataFrame({"t": [l["title"].lower().strip() for l in lms], "label": [l["label"] for l in lms]})
          .join(lscore, on="label").with_columns(kind=pl.lit("landmark")))
    lab = set(lm["label"])
    notable = (pl.read_parquet(config["notable_scores_path"])
               .filter(pl.col("Dispersal") >= config["hi"]).sort("cites_total_2025", descending=True)
               .with_columns(t=pl.col("title").str.to_lowercase().str.strip_chars()))
    notable = notable.filter(~pl.col("t").is_in(lm["t"].to_list())).head(config["notable_top_n"])
    nb = notable.select("t", "year", label=pl.col("title"), disp=pl.col("Dispersal"), sel=pl.col("Selection"),
                        var=pl.col("Variation"), kind=pl.lit("notable"))
    want = pl.concat([lm.select(nb.columns), nb], how="vertical_relaxed")
    con.register("want", want.to_arrow())
    got = con.sql("""
        SELECT w.*, p.pid, p.title, p.cites_total_2025, p.n_refs_total, p.n_refs_internal
        FROM want w JOIN papers p ON lower(trim(p.title)) = w.t AND p.year = w.year AND p.pid = p.canonical_pid
        QUALIFY row_number() OVER (PARTITION BY w.t ORDER BY p.cites_total_2025 DESC, p.pid) = 1
    """).pl()
    missing = set(want["label"]) - set(got["label"])
    if missing:
        print(f"note: focal papers not resolved to a pid: {sorted(missing)}")
    if not lab & set(got["label"]):
        raise ValueError("FATAL: no landmark resolved")
    return got


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    w, min_pre = int(config["window_years"]), int(config["min_pre"])

    con = open_lacuna(config["lacuna_dir"], config["lacuna_package"])
    focal = focal_papers(con, config)
    con.register("focal", focal.select("pid", "year", "label").to_arrow())
    print(f"focal papers: {focal.height}")

    # Baseline: per focal year T, every corpus paper's pre/post counts -> median growth by (pub year, pre bin).
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE counts AS
        SELECT T.year AS T, c.cited_pid AS r, any_value(c.cited_year) AS r_year,
               count(DISTINCT c.citing_pid) FILTER (WHERE c.citing_year BETWEEN T.year - {w} AND T.year - 1) AS pre,
               count(DISTINCT c.citing_pid) FILTER (WHERE c.citing_year BETWEEN T.year + 1 AND T.year + {w}) AS post
        FROM (SELECT DISTINCT year FROM focal) T JOIN citations c ON c.cited_year <= T.year - 1
        GROUP BY T.year, c.cited_pid
    """)
    con.execute(f"""
        CREATE OR REPLACE TEMP TABLE baseline AS
        SELECT T, r_year, floor(log2(pre))::INT AS bin, median(ln((post + 1.0) / (pre + 1.0))) AS expected, count(*) AS n_base
        FROM counts WHERE pre >= {min_pre} GROUP BY ALL
    """)

    # Each focal paper's in-corpus references, with shared audience in the post window.
    refs = con.sql(f"""
        WITH fr AS (SELECT f.pid AS p, f.year AS T, f.label, c.cited_pid AS r FROM focal f
                    JOIN citations c ON c.citing_pid = f.pid),
             pc AS (SELECT f.pid AS p, c.citing_pid AS q FROM focal f JOIN citations c ON c.cited_pid = f.pid
                    WHERE c.citing_year BETWEEN f.year + 1 AND f.year + {w}),
             co AS (SELECT fr.p, fr.r, count(DISTINCT pc.q) AS co
                    FROM fr JOIN pc ON pc.p = fr.p JOIN citations c ON c.citing_pid = pc.q AND c.cited_pid = fr.r
                    GROUP BY ALL),
             np AS (SELECT p, count(DISTINCT q) AS n_post_citers FROM pc GROUP BY p)
        SELECT fr.p AS pid, fr.label, fr.T, fr.r, pr.title AS r_title, k.r_year, k.pre, k.post,
               ln((k.post + 1.0) / (k.pre + 1.0)) AS growth, b.expected, b.n_base,
               coalesce(co.co, 0) AS co, np.n_post_citers
        FROM fr JOIN counts k ON k.T = fr.T AND k.r = fr.r
        JOIN papers pr ON pr.pid = fr.r
        LEFT JOIN baseline b ON b.T = fr.T AND b.r_year = k.r_year AND b.bin = floor(log2(greatest(k.pre, 1)))::INT
        LEFT JOIN co ON co.p = fr.p AND co.r = fr.r
        LEFT JOIN np ON np.p = fr.p
    """).pl().with_columns(excess=pl.col("growth") - pl.col("expected"),
                            bypass=1 - pl.col("co") / pl.col("n_post_citers"))
    refs.write_parquet(out / "references.parquet")

    elig = refs.filter((pl.col("pre") >= min_pre) & (pl.col("co") >= config["min_cocite"]) & pl.col("expected").is_not_null())
    displaced = (elig.filter(pl.col("excess") < -config["min_shortfall"]).sort("excess")
                 .group_by("pid", maintain_order=True).head(config["top_k"])
                 .with_columns(change=(pl.col("growth").exp() - 1), expected_change=(pl.col("expected").exp() - 1)))
    displaced = displaced.join(focal.select("pid", "kind", "disp"), on="pid").sort(["disp", "excess"], descending=[True, False])
    displaced.select("label", "kind", "disp", "T", "r_title", "r_year", "pre", "post", "change", "expected_change",
                     "excess", "co", "bypass").write_csv(out / "displaced.csv")

    # Per focal paper: share of established, co-cited references that declined beyond expectation.
    per = (elig.group_by("pid").agg(n_elig=pl.len(), share_declined=(pl.col("excess") < 0).mean(),
                                    n_displaced=(pl.col("excess") < -config["min_shortfall"]).sum(),
                                    median_excess=pl.col("excess").median()))
    focal_sum = (focal.join(per, on="pid", how="left")
                 .with_columns(internal_share=pl.col("n_refs_internal") / pl.col("n_refs_total"))
                 .sort("disp", descending=True))
    focal_sum.drop("t").write_csv(out / "focal.csv")
    lmk = focal_sum.filter(pl.col("kind") == "landmark")
    rho = lmk.drop_nulls("median_excess").select(pl.corr("disp", "median_excess", method="spearman")).item()

    # Figure: the clearest eclipses (largest shortfall, established references), one per focal paper and reference.
    # Each line is scaled to its own peak, so the timing of the crossover is visible whatever the sizes.
    pairs = (displaced.filter(pl.col("pre") >= config["figure_min_pre"]).sort("excess")
             .group_by("pid", maintain_order=True).head(1).unique("r", keep="first", maintain_order=True)
             .head(config["figure_n"]).select("pid", "label", "T", "r", "r_title", "r_year", "disp", "change",
                                              "expected_change"))
    ids = pairs["pid"].to_list() + pairs["r"].to_list()
    yearly = con.sql(f"""SELECT cited_pid AS id, citing_year AS y, count(*) AS n FROM citations
                         WHERE cited_pid IN ({','.join(map(str, ids))}) AND citing_year <= {int(config['figure_max_year'])}
                         GROUP BY ALL""").pl()
    size = con.sql(f"""SELECT year AS y, count(*) AS N FROM papers WHERE pid = canonical_pid
                       AND year <= {int(config['figure_max_year'])} GROUP BY year""").pl()
    yearly = yearly.join(size, on="y").with_columns(rate=pl.col("n") / pl.col("N"))
    short = lambda t, k: t if len(t) <= k else t[:k - 1].rstrip() + "…"
    n, ncol = pairs.height, 3
    nrow = int(np.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(7.2, 2.0 * nrow + 0.35), facecolor="white", squeeze=False)
    for ax, r in zip(axes.flat, pairs.iter_rows(named=True)):
        for pid, col in [(r["pid"], BLUE), (r["r"], ORANGE)]:
            d = yearly.filter((pl.col("id") == pid) & (pl.col("y") >= r["T"] - 8)).sort("y")
            ax.plot(d["y"], d["rate"] / d["rate"].max(), color=col, lw=1.6)
        ax.axvline(r["T"], color=GRID, lw=0.8, zorder=0)
        ax.set_title(f"{short(r['label'], 30)} ({r['T']})", fontsize=7, color=BLUE, loc="left", pad=24)
        ax.text(0, 1.10, f"{short(r['r_title'], 40)} ({r['r_year']})", transform=ax.transAxes, fontsize=6,
                color=ORANGE, va="bottom")
        ax.text(0, 1.02, f"displ. {r['disp']:.2f}; ref. {r['change']:+.0%} vs {r['expected_change']:+.0%} expected"
                .replace("-", "−"), transform=ax.transAxes, fontsize=5.6, color=MUTED, va="bottom")
        ax.xaxis.set_major_locator(matplotlib.ticker.MaxNLocator(3, integer=True))
        ax.set_yticks([0, 0.5, 1])
        ax.tick_params(labelsize=6, colors=MUTED, length=0)
        for sp in ["top", "right"]:
            ax.spines[sp].set_visible(False)
        for sp in ["left", "bottom"]:
            ax.spines[sp].set_color(GRID)
        ax.grid(axis="y", color=GRID, lw=0.5)
        ax.set_ylim(0, 1.05)
    for ax in list(axes.flat)[n:]:
        ax.set_visible(False)
    fig.text(0.01, 0.995, "Citations per corpus paper each year, as a share of each line's peak:", fontsize=7,
             color=MUTED, va="top")
    fig.text(0.60, 0.995, "focal paper", fontsize=7, color=BLUE, va="top", weight="bold")
    fig.text(0.71, 0.995, "reference", fontsize=7, color=ORANGE, va="top", weight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=1.2)
    b = figure_path(out, "eclipse")
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(b.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)

    with pl.Config(tbl_rows=200, tbl_width_chars=260, fmt_str_lengths=60, float_precision=2):
        summ = (f"focal papers: {focal.height}; in-corpus reference pairs: {refs.height:,}; eligible "
                f"(pre >= {min_pre}, co >= {config['min_cocite']}): {elig.height:,}\n"
                f"landmarks: Spearman(displacement pct, median excess of eligible refs) = {rho:.2f}\n\n"
                f"{focal_sum.select('label', 'kind', 'year', 'disp', 'internal_share', 'n_elig', 'share_declined', 'n_displaced', 'median_excess')}\n\n"
                f"{displaced.select('label', 'r_title', 'r_year', 'pre', 'post', 'change', 'expected_change', 'co', 'bypass')}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
