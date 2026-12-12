"""How the four factors relate to each other and to citations, over time and across fields.

For each group (publication-year bins over the whole factor sample; OpenAlex fields and computer-science subfields
with >= min_n papers), measures are ranked within group x year and a k-factor promax solution is fitted. Its
factors are matched to the published (factors_dir) factors by Tucker congruence, with signs aligned. Reported:
  - phi: the promax correlation of every pair of factors (k(k-1)/2 pairs)
  - citations: the correlation of five-year citations (`citation_measure`) with each factor, i.e. the structure
    coefficient (pattern x phi). Citations are one of the ten measures the factors are built from, so their
    correlation with consolidation (loading ~0.8) is partly by construction.
Bootstrap 95% intervals resample papers within the group and refit (bootstrap_n draws).

Outputs (output_dir): relations.csv (one row per group), summary.txt.
Figures (track figures folder): <run>_time (relations by period), <run>_fields (relations by field, heat map).

    uv run python src/shaky_foundations/scripts/factor_relations.py configs/shaky_foundations/factor_relations.yaml
"""

import argparse
import shutil
import sys
from itertools import combinations
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations import nature_style as st
from src.shaky_foundations.scripts.analyze_factors import add_derived
from src.shaky_foundations.scripts.factor_robustness import congruence, pca_loadings, pct, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "factors_dir", "factor_names", "citation_measure",
            "bins", "fields_path", "min_n", "cs_field", "field_labels", "bootstrap_n", "seed"]


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["fields_path"], Path(config["factors_dir"]) / "loadings.csv",
              *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def relations(x: np.ndarray, base: np.ndarray, names: list[str], cit: int) -> dict:
    """Promax fit on x; phi for every factor pair and citations' structure coefficient on each factor (NaN if two
    published factors match the same group factor)."""
    k = base.shape[1]
    P, phi = promax(pca_loadings(np.corrcoef(x, rowvar=False), k))
    c = congruence(base, P)
    pb = np.abs(c).argmax(axis=1)
    ps = np.sign(c[np.arange(k), pb])
    res = {"matched": len(set(pb)) == k}
    S = P @ phi
    for (i, a), (j, b) in combinations(enumerate(names), 2):
        res[f"{a}~{b}"] = ps[i] * ps[j] * phi[pb[i], pb[j]] if res["matched"] else np.nan
    for i, a in enumerate(names):
        res[f"{a}~Citations"] = ps[i] * S[cit, pb[i]] if res["matched"] else np.nan
    return res


def with_ci(x: np.ndarray, base: np.ndarray, names: list[str], cit: int, boot: int, rng) -> dict:
    est = relations(x, base, names, cit)
    draws = [relations(x[rng.integers(0, len(x), len(x))], base, names, cit) for _ in range(boot)]
    for key in [k for k in est if "~" in k]:
        v = np.array([d[key] for d in draws])
        est[key + "_lo"], est[key + "_hi"] = np.nanpercentile(v, [2.5, 97.5])
    return est


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])
    st.apply()

    loadings = pl.read_csv(Path(config["factors_dir"]) / "loadings.csv")
    cols = loadings["measure"].to_list()
    base = loadings.drop("measure").to_numpy()
    names = [config["factor_names"][f"F{i + 1}"] for i in range(base.shape[1])]
    cit = cols.index(config["citation_measure"])
    pairs = [f"{a}~{b}" for a, b in combinations(names, 2)]
    citk = [f"{a}~Citations" for a in names]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    df = raw.filter(pl.col("in_random_sample") & pl.col("fang_f").is_not_null() & pl.col("cd").is_not_null()).drop_nulls(cols)
    if not np.allclose(np.corrcoef(pct(df, cols), rowvar=False),
                       pl.read_csv(Path(config["factors_dir"]) / "spearman.csv").drop("measure").to_numpy(), atol=1e-6):
        raise ValueError("FATAL: rebuilt correlation matrix differs from the saved factor run")
    df = df.join(pl.read_parquet(config["fields_path"]).unique("openalex_id").select("openalex_id", "field", "subfield"),
                 on="openalex_id", how="left")

    groups = [("all", "All papers", None, df)]
    for lo, hi in config["bins"]:
        groups.append(("period", f"{lo}–{hi}", (lo + hi) / 2, df.filter(pl.col("year").is_between(lo, hi))))
    big = df.filter(pl.col("field").is_not_null()).group_by("field").len().filter(pl.col("len") >= config["min_n"])
    for f in big.sort("len", descending=True)["field"]:
        groups.append(("field", f, None, df.filter(pl.col("field") == f)))
    cs = df.filter(pl.col("field") == config["cs_field"])
    for s in cs.group_by("subfield").len().filter(pl.col("len") >= config["min_n"]).sort("len", descending=True)["subfield"]:
        groups.append(("cs subfield", s, None, cs.filter(pl.col("subfield") == s)))

    rows = []
    for level, name, mid, g in groups:
        rows.append({"level": level, "group": name, "mid": mid, "n": g.height,
                     **with_ci(pct(g, cols), base, names, cit, config["bootstrap_n"], rng)})
        print(f"{level:<12} {name[:40]:<40} n={g.height:>7,} " + " ".join(f"{rows[-1][k]:+.2f}" for k in pairs + citk), flush=True)
    res = pl.DataFrame(rows, infer_schema_length=None)
    res.write_csv(out / "relations.csv")

    short = {"Selection": "Sel.", "Variation": "Var.", "Dispersal": "Disp.", "Consolidation": "Cons."}

    # Figure: over time. Top row, the six factor correlations; bottom row, each factor with citations.
    per = res.filter(pl.col("level") == "period").sort("mid")
    allp = res.filter(pl.col("level") == "all").row(0, named=True)
    fig = plt.figure(figsize=(st.DOUBLE, 82 * st.MM), layout="constrained")
    sf_top, sf_bot = fig.subfigures(2, 1)
    x = per["mid"].to_numpy()
    top = list(sf_top.subplots(1, 6))
    bot = list(sf_bot.subplots(1, 6))
    for ax in bot[4:]:
        ax.set_visible(False)
    bot = bot[:4]
    for ax, key in zip(top + bot, pairs + citk):
        a, b = key.split("~")
        col = st.FACTOR_COLORS[a] if b == "Citations" else st.INK
        ax.fill_between(x, per[key + "_lo"], per[key + "_hi"], color=col, alpha=0.15, lw=0)
        ax.plot(x, per[key], color=col, lw=1.0, marker=st.FACTOR_MARKERS[a] if b == "Citations" else "o", ms=2.6,
                mec="white", mew=0.3)
        ax.axhline(0, color=st.MUTED, lw=0.5, ls=st.DASH, zorder=0)
        ax.set_title(f"{a} – {b}" if b == "Citations" else f"{short[a]} – {short[b]}", fontsize=6, loc="left")
        ax.set_xticks([1995, 2005, 2015])
        ax.set_xlim(1992, 2020)
    lo_t = min(min(per[k + "_lo"].min() for k in pairs), -0.05)
    hi_t = max(per[k + "_hi"].max() for k in pairs)
    for ax in top:
        ax.set_ylim(lo_t - 0.03, hi_t + 0.03)
    for ax in top[1:]:
        ax.tick_params(labelleft=False)
    for ax in bot:
        ax.set_ylim(min(min(per[k + "_lo"].min() for k in citk), -0.05) - 0.03, 1.0)
    for ax in bot[1:]:
        ax.tick_params(labelleft=False)
    top[0].set_ylabel("Factor correlation (φ)")
    bot[0].set_ylabel("Correlation with citations")
    st.panel_label(top[0], "a", dx_pt=26)
    st.panel_label(bot[0], "b", dx_pt=26)
    st.save(fig, out, "time")

    # Figure: by field (heat map; rows groups, columns the ten relations; values printed).
    fr = res.filter(pl.col("level").is_in(["all", "field", "cs subfield"]))
    lab = config["field_labels"]
    rlabels = [f"{lab.get(g, g)} ({n:,})" for g, n in zip(fr["group"], fr["n"])]
    keys = pairs + citk
    m = fr.select(keys).to_numpy().astype(float)
    cmap = LinearSegmentedColormap.from_list("div", st.DIVERGING)
    fig, ax = plt.subplots(figsize=(st.DOUBLE * 0.8, (len(rlabels) * 4.6 + 22) * st.MM), layout="constrained")
    ax.imshow(np.clip(m, -0.5, 0.5), cmap=cmap, vmin=-0.5, vmax=0.5, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            if np.isfinite(m[i, j]):
                ax.text(j, i, f"{m[i, j]:.2f}".replace("-", "−"), ha="center", va="center", fontsize=5,
                        color="white" if abs(m[i, j]) > 0.45 else st.INK)
    ax.set_xticks(range(len(keys)), [f"{short[k.split('~')[0]]} –\n{short[k.split('~')[1]]}" if not k.endswith("Citations")
                                     else f"{short[k.split('~')[0]]} –\ncitations" for k in keys], rotation=0, fontsize=5)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(rlabels)), rlabels)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.axvline(len(pairs) - 0.5, color="white", lw=2)
    nf = 1 + fr.filter(pl.col("level") == "field").height
    for yy in [0.5, nf - 0.5]:
        ax.axhline(yy, color="white", lw=2)
    st.save(fig, out, "fields")

    with pl.Config(tbl_rows=60, tbl_width_chars=260, float_precision=2, fmt_str_lengths=40):
        summ = (f"factor sample: {df.height:,}\n\nfactor correlations (promax phi) and correlation with citations "
                f"(structure coefficient):\n{res.select(['level', 'group', 'n', 'matched'] + keys)}\n\n"
                f"95% bootstrap intervals ({config['bootstrap_n']} draws), periods:\n"
                f"{per.select(['group'] + [c for k in keys for c in (k + '_lo', k + '_hi')])}\n")
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
