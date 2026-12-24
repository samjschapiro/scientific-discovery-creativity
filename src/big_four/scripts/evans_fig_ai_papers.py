"""Draft panel (Evans house style): where papers written by AI systems (Agents4Science 2025) sit on surprise and
convergence, against human computer science papers of 2025, with honest uncertainty.

Scores come from the Midway builds in scripts/big_four/midway (a4s_*.py): both groups tagged with OpenAlex's V3 concept
tagger in the same way; convergence = gap and loop closing against the 2024 computer science concept network; surprise
metrics = new concept pairs, human-aware accessibility (2026-snapshot author histories), content surprise (Lockhart's
2023 model) and emergence (2023 emerging areas). Only papers tagged computer science are used (AI 280 of 315).

Each metric becomes a percentile among the human papers (mid-rank for ties). Surprise and convergence scores combine
their metrics' normal scores (probit of the percentile), weighted by the pooled factor loadings (new pairs .72, content
surprise .56, emergence .63, accessibility -.72; gap closing .75, loop closing .73), over the metrics a paper has; the
result is again a percentile among the human papers. This is not the full 14-metric factor score: impact and the other
dimensions cannot be measured for 2025 papers yet.

Every row is the AI papers' mean percentile among the human papers (mid-rank ties, so 50 = no difference), with a
bootstrap 95% interval; it is the quantity the Mann-Whitney test compares. Medians are not used because new concept
pairs, gap and loop closing, and hence convergence, are tied at one value for most papers.

  a  surprise (combined) and, beneath it, its four metrics (accessibility reversed, so higher = more surprising)
  b  convergence (combined) and, beneath it, gap and loop closing

Outputs (output_dir): scores.parquet (AI and human papers with percentiles), stats.csv (every comparison: estimate,
interval, two-sided p from Mann-Whitney for percentiles and Holm-adjusted p within each family: the two combined dimensions,
the six constituent metrics, accepted vs not accepted), summary.txt, and the figure.

    uv run python src/big_four/scripts/evans_fig_ai_papers.py configs/big_four/evans_fig_ai_papers.yaml
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import mannwhitneyu, norm

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt

from src.big_four.evans_style import (DIM_COLORS, GREY_LINE, INK, MM, evans_style, panel_letter, save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scores_dir", "papers_path", "surprise_weights", "convergence_weights", "n_boot", "seed"]
TIER = {"outstanding": "Outstanding or spotlight", "spotlight": "Outstanding or spotlight", "accepted": "Other accepted",
        "rejected": "Not accepted", "desk_rejected": "Not accepted", "withdrawn": "Not accepted"}
LABELS = {"S": "Surprise (combined)", "new_pair_frac": "New concept pairs", "surprise_m2023": "Content surprise",
          "emergence": "Emergence", "inaccessibility": "Human-aware\naccessibility (reversed)",
          "C": "Convergence (combined)", "size_H0": "Gap closing", "size_H1": "Loop closing"}
SURPRISE_PARTS = ["new_pair_frac", "surprise_m2023", "emergence", "inaccessibility"]
CONVERGENCE_PARTS = ["size_H0", "size_H1"]


def pct_against(ref, x):
    """Mid-rank percentile (0-100) of each x among the reference values; NaN stays NaN."""
    v = np.sort(ref[~np.isnan(ref)])
    out = 100 * (np.searchsorted(v, x, "left") + np.searchsorted(v, x, "right")) / 2 / len(v)
    return np.where(np.isnan(x), np.nan, out)


def combine(pcts, weights):
    """Loading-weighted mean of probit scores over the metrics a paper has."""
    z = np.column_stack([norm.ppf(np.clip(p / 100, 0.001, 0.999)) for p in pcts])
    w = np.array(weights, float)
    have = ~np.isnan(z)
    num = np.nansum(z * w, axis=1)
    den = (have * np.abs(w)).sum(axis=1)
    return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)


def boot_mean(x, rng, n):
    x = x[~np.isnan(x)]
    m = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), len(x)


def holm(p):
    p = np.asarray(p, float)
    order = np.argsort(p)
    adj = np.empty_like(p)
    running = 0.0
    for r, i in enumerate(order):
        running = max(running, (len(p) - r) * p[i])
        adj[i] = min(1.0, running)
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("config")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    cfg = load_config(args.config)
    missing = [k for k in REQUIRED if k not in cfg]
    if missing:
        raise ValueError(f"FATAL: config missing keys: {missing}")
    out = init_directory(cfg["output_dir"], args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    rng = np.random.default_rng(cfg["seed"])
    S = Path(cfg["scores_dir"])

    d = (pl.read_parquet(S / "convergence.parquet").filter(pl.col("cs"))
         .join(pl.read_parquet(S / "new_pairs.parquet").drop("group"), on="id", how="left")
         .join(pl.read_parquet(S / "accessibility.parquet").drop("group"), on="id", how="left")
         .join(pl.read_parquet(S / "lockhart.parquet").drop("group"), on="id", how="left"))
    st = pl.read_parquet(cfg["papers_path"]).select(pl.col("forum").alias("id"), "status")
    d = d.join(st, on="id", how="left").with_columns(pl.col("status").replace_strict(TIER, default=None).alias("tier"))
    is_h = (d["group"] == "human").to_numpy()

    # Percentiles among human papers. Emergence: reversed rank of distance within the emerging-area subject.
    cols = {}
    for c in ["new_pair_frac", "surprise_m2023", "bridge_med", "size_H0", "size_H1"]:
        x = d[c].cast(pl.Float64).fill_null(np.nan).to_numpy()
        cols[c] = pct_against(x[is_h], x)
    dist = d["emer_distance"].cast(pl.Float64).fill_null(np.nan).to_numpy()
    subj = d["emer_subject"].fill_null("").to_numpy()
    em = np.full(len(d), np.nan)
    for s_ in np.unique(subj[subj != ""]):
        m = subj == s_
        ref = dist[m & is_h]
        if (~np.isnan(ref)).sum() >= 50:
            em[m] = 100 - pct_against(ref, dist[m])
    cols["emergence"] = em
    cols["inaccessibility"] = 100 - cols["bridge_med"]
    sw, cw = cfg["surprise_weights"], cfg["convergence_weights"]
    s_raw = combine([cols["new_pair_frac"], cols["surprise_m2023"], cols["emergence"], cols["bridge_med"]],
                    [sw["new_pair_frac"], sw["content_surprise"], sw["emergence"], sw["accessibility"]])
    c_raw = combine([cols["size_H0"], cols["size_H1"]], [cw["gap"], cw["loop"]])
    cols["S"] = pct_against(s_raw[is_h], s_raw)
    cols["C"] = pct_against(c_raw[is_h], c_raw)
    closes = ((d["size_H0"] > 0) | (d["size_H1"] > 0)).to_numpy()
    d = d.with_columns([pl.Series(f"p_{k}", v) for k, v in cols.items()] + [pl.Series("closes_any", closes)])
    d.write_parquet(out / "scores.parquet")

    h = d.filter(pl.col("group") == "human")
    a = d.filter(pl.col("group") == "a4s")

    # Every row is the AI papers' mean percentile among the human papers (mid-rank ties; 50 = no difference), the
    # quantity the Mann-Whitney test compares. Medians are not used: new concept pairs, gap and loop closing, and so
    # convergence are tied at one value for most papers, which would then be the median of any group.
    rows = []
    def add_pct(family, comp, k, g, ref):
        x, y = g[f"p_{k}"].to_numpy(), ref[f"p_{k}"].to_numpy()
        est, lo, hi, n = boot_mean(x, rng, cfg["n_boot"])
        p = mannwhitneyu(x[~np.isnan(x)], y[~np.isnan(y)], alternative="two-sided").pvalue
        rows.append({"family": family, "comparison": comp, "measure": LABELS[k].replace("\n", " "), "n": n,
                     "estimate": est, "ci_lo": lo, "ci_hi": hi, "reference": float(np.nanmean(y)), "p": p})

    # Holm families: the two combined dimensions (the figure's claims), the constituent metrics, and accepted vs not.
    for k in ["S", "C"]:
        add_pct("dimensions", "AI vs human", k, a, h)
    for k in SURPRISE_PARTS + CONVERGENCE_PARTS:
        add_pct("constituents", "AI vs human", k, a, h)
    acc = a.filter(pl.col("tier").is_in(["Outstanding or spotlight", "Other accepted"]))
    rej = a.filter(pl.col("tier") == "Not accepted")
    for k in ["S", "C"]:
        add_pct("accepted", "AI accepted vs not accepted", k, acc, rej)
    stats = pl.DataFrame(rows)
    stats = pl.concat([f.with_columns(pl.Series("p_holm", holm(f["p"].to_list())))
                       for f in stats.partition_by("family", maintain_order=True)])
    stats.write_csv(out / "stats.csv")
    with pl.Config(tbl_rows=40, tbl_width_chars=200, fmt_str_lengths=40):
        txt = str(stats.with_columns(pl.col(pl.Float64).round(4)))
    tiers = a.group_by("tier").len().sort("tier")
    (out / "summary.txt").write_text(f"AI papers (computer science): {a.height}; human: {h.height}\n"
                                     f"{tiers}\nshare of human papers closing a gap or loop: {h['closes_any'].mean():.3f}\n{txt}\n")
    print(txt)

    # Figure: one panel per dimension, the combined score on top and its metrics beneath.
    evans_style(cfg.get("font", "Gill Sans"))
    groups = [("Surprise", ["S"] + SURPRISE_PARTS), ("Convergence", ["C"] + CONVERGENCE_PARTS)]
    fig = plt.figure(figsize=(130 * MM, 62 * MM))
    pr = stats.filter(pl.col("comparison") == "AI vs human")
    row_h = 0.62 / len(groups[0][1])
    for (dim, keys), x0, lx, letter in zip(groups, [0.29, 0.76], [0.01, 0.49], "ab"):
        ax = fig.add_axes([x0, 0.24 + (len(groups[0][1]) - len(keys)) * row_h, 0.19, row_h * len(keys)])
        for y, k in zip(np.arange(len(keys))[::-1], keys):
            r = pr.filter(pl.col("measure") == LABELS[k].replace("\n", " ")).row(0, named=True)
            col = DIM_COLORS[dim] if k in ("S", "C") else INK
            ax.plot([r["ci_lo"], r["ci_hi"]], [y, y], color=col, lw=1.2, solid_capstyle="butt")
            ax.scatter([r["estimate"]], [y], color=col, s=16 if k in ("S", "C") else 12, zorder=3, lw=0)
        ax.axvline(50, color=GREY_LINE, lw=0.6)
        ax.set_yticks(np.arange(len(keys))[::-1])
        ax.set_yticklabels([LABELS[k] for k in keys])
        ax.get_yticklabels()[0].set_color(DIM_COLORS[dim])
        ax.set_xlim(30, 70); ax.set_xticks([30, 50, 70])
        ax.set_ylim(-0.6, len(keys) - 0.4)
        ax.set_xlabel("Mean percentile")
        ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
        panel_letter(fig, lx, 0.98, letter)   # at the left edge of the panel's longest label
    save_camera_ready(fig, out, "ai_papers", font_scale=cfg.get("font_scale", 1.0), paper_figure=cfg.get("paper_figure"))

if __name__ == "__main__":
    main()
