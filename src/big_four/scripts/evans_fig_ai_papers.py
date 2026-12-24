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

About 92% of papers close neither a gap nor a loop, so they share one convergence value; in panel a they are spread at
random across the band below the first paper that closes one (random tie-breaking). Opener-like and closer-like are
therefore defined by closing, not by convergence thirds: top third on surprise and closing nothing (opener-like) or
closing a gap or loop (closer-like).

  a  AI papers on the plane, coloured by status at the venue (outstanding or spotlight, other accepted, not accepted)
  b  AI papers' median percentile on surprise and on three of its metrics (new concept pairs, zero for most papers, is
     shown as a share in c instead), with bootstrap 95% intervals (50 = typical
     human paper; accessibility is shown reversed, so that higher means more surprising throughout)
  c  shares of AI papers (with Wilson 95% intervals) against the human share (grey tick)

Outputs (output_dir): scores.parquet (AI and human papers with percentiles), stats.csv (every comparison: estimate,
interval, two-sided p from Mann-Whitney for percentiles and Fisher's exact test for shares, Holm-adjusted p over the
whole table), summary.txt, and the figure.

    uv run python src/big_four/scripts/evans_fig_ai_papers.py configs/big_four/evans_fig_ai_papers.yaml
"""
import argparse
import shutil
import sys
from pathlib import Path

import numpy as np
import polars as pl
from scipy.stats import fisher_exact, mannwhitneyu, norm

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

import matplotlib.pyplot as plt

from src.big_four.evans_style import (DIM_COLORS, GREY_LINE, GREY_TEXT, INK, MM, RED, evans_style, panel_letter,
                                      save_camera_ready)
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "scores_dir", "papers_path", "surprise_weights", "convergence_weights", "n_boot", "seed"]
TIER = {"outstanding": "Outstanding or spotlight", "spotlight": "Outstanding or spotlight", "accepted": "Other accepted",
        "rejected": "Not accepted", "desk_rejected": "Not accepted", "withdrawn": "Not accepted"}
TIER_STYLE = {"Not accepted": dict(color=GREY_LINE, s=7, zorder=2), "Other accepted": dict(color=INK, s=9, zorder=3),
              "Outstanding or spotlight": dict(color=RED, s=16, zorder=4)}
LABELS = {"S": "Surprise (combined)", "new_pair_frac": "New concept pairs", "surprise_m2023": "Content surprise",
          "emergence": "Emergence", "inaccessibility": "Human-aware\naccessibility (reversed)",
          "C": "Convergence (combined)"}
# Convergence is tied at one value for the ~93% of papers that close nothing, so its median is that tie value for any
# group; it is summarised by the mean percentile (mid-rank ties), the quantity the rank test compares.
MEAN_KEYS = {"C"}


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


def boot_median(x, rng, n):
    x = x[~np.isnan(x)]
    m = np.median(rng.choice(x, size=(n, len(x)), replace=True), axis=1)
    return float(np.median(x)), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), len(x)


def boot_mean(x, rng, n):
    x = x[~np.isnan(x)]
    m = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5)), len(x)


def wilson(k, n, z=1.96):
    p = k / n
    c = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (p + z * z / (2 * n) - c) / (1 + z * z / n), (p + z * z / (2 * n) + c) / (1 + z * z / n)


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
    top_s = lambda g: g["p_S"] > 200 / 3
    shares = {
        "closes_gap": lambda g: g["size_H0"] > 0,
        "opener_like": lambda g: top_s(g) & ~g["closes_any"],
        "closer_like": lambda g: top_s(g) & g["closes_any"],
        "any_new_pair": lambda g: g["new_pair_frac"].fill_null(0) > 0,
    }
    share_labels = {"closes_gap": "Close a gap", "opener_like": "Opener-like", "closer_like": "Closer-like",
                    "any_new_pair": "Any new concept pair"}

    rows = []
    def add_pct(comp, k, g, ref):
        x, y = g[f"p_{k}"].to_numpy(), ref[f"p_{k}"].to_numpy()
        use_mean = k in MEAN_KEYS
        med, lo, hi, n = (boot_mean if use_mean else boot_median)(x, rng, cfg["n_boot"])
        p = mannwhitneyu(x[~np.isnan(x)], y[~np.isnan(y)], alternative="two-sided").pvalue
        rows.append({"comparison": comp, "measure": LABELS[k], "kind": "mean percentile" if use_mean else
                     "median percentile", "n": n, "estimate": med, "ci_lo": lo, "ci_hi": hi,
                     "reference": float(np.nanmean(y) if use_mean else np.nanmedian(y)), "p": p})
    def add_share(comp, k, g, ref):
        kk, n = int(shares[k](g).sum()), g.height
        kr, nr = int(shares[k](ref).sum()), ref.height
        lo, hi = wilson(kk, n)
        p = fisher_exact([[kk, n - kk], [kr, nr - kr]]).pvalue
        rows.append({"comparison": comp, "measure": share_labels[k], "kind": "share %", "n": n, "estimate": 100 * kk / n,
                     "ci_lo": 100 * lo, "ci_hi": 100 * hi, "reference": 100 * kr / nr, "p": p})

    for k in LABELS:
        add_pct("AI vs human", k, a, h)
    for k in shares:
        add_share("AI vs human", k, a, h)
    acc = a.filter(pl.col("tier").is_in(["Outstanding or spotlight", "Other accepted"]))
    rej = a.filter(pl.col("tier") == "Not accepted")
    for k in ["S", "C"]:
        add_pct("AI accepted vs not accepted", k, acc, rej)
    for k in shares:
        add_share("AI accepted vs not accepted", k, acc, rej)
    stats = pl.DataFrame(rows).with_columns(pl.Series("p_holm", holm([r["p"] for r in rows])))
    stats.write_csv(out / "stats.csv")
    with pl.Config(tbl_rows=40, tbl_width_chars=200, fmt_str_lengths=40):
        txt = str(stats.with_columns(pl.col(pl.Float64).round(4)))
    tiers = a.group_by("tier").len().sort("tier")
    (out / "summary.txt").write_text(f"AI papers (computer science): {a.height}; human: {h.height}\n"
                                     f"{tiers}\nshare of human papers closing a gap or loop: {h['closes_any'].mean():.3f}\n{txt}\n")
    print(txt)

    # Figure.
    evans_style(cfg.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(183 * MM, 74 * MM))
    c_min = float(np.nanmin(a.filter(pl.col("closes_any"))["p_C"].to_numpy().tolist()
                            + h.filter(pl.col("closes_any"))["p_C"].to_numpy().tolist()))
    ax = fig.add_axes([0.065, 0.30, 0.26, 0.60])
    for tier in ["Not accepted", "Other accepted", "Outstanding or spotlight"]:
        g = a.filter(pl.col("tier") == tier)
        x = g["p_C"].to_numpy().copy()
        nc = ~g["closes_any"].to_numpy()
        x[nc] = rng.uniform(0, c_min - 1, nc.sum())      # random tie-breaking within the shared band
        ax.scatter(x, g["p_S"].to_numpy(), lw=0, label=f"{tier} ({g.height})", **TIER_STYLE[tier])
    ax.axvline(c_min, color=INK, lw=0.8, ls=(0, (3, 2)))
    ax.axhline(200 / 3, color=GREY_LINE, lw=0.6)
    ax.text(c_min - 1.5, 101.5, "Close a gap or loop", ha="right", va="bottom", fontsize=6)
    ax.annotate("", xy=(100, 104.5), xytext=(c_min, 104.5), annotation_clip=False,
                arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.7, mutation_scale=6, shrinkA=0, shrinkB=0))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100)
    ax.set_xticks([0, 50, 100]); ax.set_yticks([0, 50, 100])
    ax.set_xlabel("Convergence, percentile", color=DIM_COLORS["Convergence"])
    ax.set_ylabel("Surprise, percentile", color=DIM_COLORS["Surprise"])
    ax.legend(loc="upper left", bbox_to_anchor=(-0.2, -0.27), ncol=3, handletextpad=0.1, borderaxespad=0, fontsize=6,
              columnspacing=1.2)
    panel_letter(fig, 0.005, 0.98, "a")

    ax = fig.add_axes([0.56, 0.30, 0.16, 0.60])
    pr = stats.filter((pl.col("comparison") == "AI vs human") & pl.col("kind").str.ends_with("percentile")
                      & (pl.col("measure") != LABELS["new_pair_frac"]))  # mostly zero: shown as a share in c
    ys = np.arange(pr.height)[::-1]
    for y, r in zip(ys, pr.iter_rows(named=True)):
        col = {LABELS["S"]: DIM_COLORS["Surprise"], LABELS["C"]: DIM_COLORS["Convergence"]}.get(r["measure"], INK)
        ax.plot([r["ci_lo"], r["ci_hi"]], [y, y], color=col, lw=1.2, solid_capstyle="butt")
        ax.scatter([r["estimate"]], [y], color=col, s=14, zorder=3, lw=0)
    ax.axvline(50, color=GREY_LINE, lw=0.6)
    ax.set_yticks(ys); ax.set_yticklabels(pr["measure"].to_list())
    ax.set_xlim(20, 80); ax.set_xticks([25, 50, 75])
    ax.set_ylim(-0.6, pr.height - 0.4)
    ax.set_xlabel("AI papers, percentile")
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    panel_letter(fig, 0.40, 0.98, "b")   # at the left edge of the longest tick label

    ax = fig.add_axes([0.85, 0.30, 0.14, 0.60])
    sr = stats.filter((pl.col("comparison") == "AI vs human") & (pl.col("kind") == "share %"))
    ys = np.arange(sr.height)[::-1]
    for y, r in zip(ys, sr.iter_rows(named=True)):
        ax.plot([r["ci_lo"], r["ci_hi"]], [y, y], color=INK, lw=1.2, solid_capstyle="butt")
        ax.scatter([r["estimate"]], [y], color=INK, s=14, zorder=3, lw=0)
        ax.plot([r["reference"]] * 2, [y - 0.28, y + 0.28], color=GREY_TEXT, lw=1.4)
    ax.set_yticks(ys); ax.set_yticklabels(sr["measure"].to_list())
    ax.set_xlim(0, 45); ax.set_xticks([0, 20, 40])
    ax.set_ylim(-0.6, sr.height - 0.4)
    ax.set_xlabel("Share of papers, %")
    ax.spines["left"].set_visible(False); ax.tick_params(axis="y", length=0)
    panel_letter(fig, 0.70, 0.98, "c")
    save_camera_ready(fig, out, "ai_papers", font_scale=cfg.get("font_scale", 1.0), paper_figure=cfg.get("paper_figure"))


if __name__ == "__main__":
    main()
