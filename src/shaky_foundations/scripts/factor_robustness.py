"""Robustness checks for the variation / selection / retention factor structure (BVSR report).

Re-runs the factor analysis under alternative samples, methods and measure sets, and asks of each whether the
report's four claims survive:
  1. Structure: the baseline factors reappear (Tucker congruence of matched loadings; >= .95 = same factor,
     .85-.95 = fair similarity, < .85 = different).
  2. Independence: selection and variation are unrelated (Spearman of their factor scores; under promax, the
     estimated factor correlation, which varimax cannot show because it forces factors to be uncorrelated).
  3. Landmarks: landmark papers are high on selection and spread on variation.
  4. Blindness: where citations load (on the citation-structure factors, not on selection or variation).

Factors in each specification are matched to the baseline by the assignment that maximises total |congruence|
(Hungarian), with signs aligned. Measures absent from a specification are left out of its congruence.

Outputs (output_dir): specs.csv (one row per specification), promax_phi.csv, bootstrap.csv, landmarks.csv,
summary.txt. Figure: data/shaky_foundations/figures/factor_robustness_v1_congruence.{png,pdf}.

    uv run python src/shaky_foundations/scripts/factor_robustness.py configs/shaky_foundations/factor_robustness.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr
from sklearn.decomposition import FactorAnalysis

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import add_derived, varimax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "extra_measures_paths", "baseline_loadings", "landmarks_config", "measures",
            "factor_names", "k", "bootstrap_n", "seed", "subfields", "swaps", "year_splits"]
INK, MUTED = "#0b0b0b", "#52514e"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["baseline_loadings"], config["landmarks_config"],
              *config["extra_measures_paths"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")


def pct(df: pl.DataFrame, cols: list[str], groups: tuple[str, ...] = ("year",)) -> np.ndarray:
    """Percentile rank (rank - 1/2) / n within each group; groups=() ranks over the whole sample."""
    over = (lambda e: e.over(list(groups))) if groups else (lambda e: e)
    return df.select([((over(pl.col(c).rank("average")) - 0.5) / over(pl.col(c).count())).alias(c)
                      for c in cols]).to_numpy()


def pca_loadings(corr: np.ndarray, k: int) -> np.ndarray:
    val, vec = np.linalg.eigh(corr)
    o = np.argsort(val)[::-1][:k]
    return vec[:, o] * np.sqrt(val[o])


def promax(load: np.ndarray, power: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """Promax as in R's stats::promax: varimax, then an oblique fit to the powered target. Returns pattern, phi."""
    v = varimax(load)
    target = np.abs(v) ** power * np.sign(v)
    u = np.linalg.lstsq(v, target, rcond=None)[0]
    u = u @ np.diag(np.sqrt(np.diag(np.linalg.inv(u.T @ u))))
    return v @ u, np.linalg.inv(u.T @ u)


def congruence(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Tucker congruence between every column of a and every column of b."""
    return (a.T @ b) / np.outer(np.sqrt((a ** 2).sum(0)), np.sqrt((b ** 2).sum(0)))


def match(base: np.ndarray, new: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each baseline factor: index of the matched new factor (-1 if none) and its signed-aligned congruence."""
    c = congruence(base, new)
    r, s = linear_sum_assignment(-np.abs(c))
    idx, cong = np.full(base.shape[1], -1), np.full(base.shape[1], np.nan)
    idx[r], cong[r] = s, np.abs(c[r, s])
    return idx, cong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"] + ("_debug" if args.debug else ""), overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")
    rng = np.random.default_rng(config["seed"])
    cols, k = config["measures"], config["k"]
    fnames = [config["factor_names"][f"F{i + 1}"] for i in range(k)]

    raw = add_derived(pl.read_parquet(config["measures_path"]))
    for extra in config["extra_measures_paths"]:
        raw = raw.join(pl.read_parquet(extra).drop("n_pairs"), on="pid", how="left")
    raw = raw.filter(pl.col("in_random_sample"))
    venue_map = {v: s for s, vs in config["subfields"].items() for v in vs}
    raw = raw.with_columns(subfield=pl.col("venue").replace_strict(venue_map, default="other venues"),
                           t=pl.col("title").str.to_lowercase().str.strip_chars())
    if args.debug:
        raw = raw.sample(n=30000, seed=config["seed"])
    lms = load_config(config["landmarks_config"])["landmarks"]
    lm = pl.DataFrame({"t": [l["title"].lower().strip() for l in lms], "label": [l["label"] for l in lms]})

    # Baseline: same sample and transform as analyze_factors.py; must reproduce the published loadings.
    base_df = raw.drop_nulls(cols)
    base_x = pct(base_df, cols)
    base = pca_loadings(np.corrcoef(base_x, rowvar=False), k)
    base = varimax(base)
    pub = pl.read_csv(config["baseline_loadings"]).drop("measure").to_numpy()
    idx, cong = match(pub, base)
    if not (np.all(idx == np.arange(k)) and np.all(cong > 0.9999)) and not args.debug:
        raise ValueError(f"FATAL: baseline re-run does not reproduce {config['baseline_loadings']}: {cong}")
    base = pub  # published orientation and order
    cit = cols.index("log_citers5")

    def run(name: str, family: str, df: pl.DataFrame, use: list[str], kk: int = k, method: str = "pca",
            groups: tuple[str, ...] = ("year",), raw_values: bool = False, partial: str | None = None) -> dict:
        df = df.drop_nulls(use + ([partial] if partial else []))
        x = df.select(use).to_numpy().astype(float) if raw_values else pct(df, use, groups)
        if partial:  # remove the linear effect of a nuisance variable (its within-year percentile)
            z = pct(df, [partial], groups)[:, 0]
            zc = z - z.mean()
            x = x - np.outer(zc, (zc @ (x - x.mean(0))) / (zc @ zc))
        corr = np.corrcoef(x, rowvar=False)
        phi = None
        if method == "ml":
            xs = (x - x.mean(0)) / x.std(0)
            load = FactorAnalysis(n_components=kk, rotation="varimax", random_state=0).fit(xs).components_.T
        elif method == "promax":
            load, phi = promax(pca_loadings(corr, kk))
        else:
            load = varimax(pca_loadings(corr, kk))
        rows = [cols.index(c) if c in cols else None for c in use]
        keep = [i for i, r in enumerate(rows) if r is not None]
        b = base[[rows[i] for i in keep]]
        mi, mc = match(b, load[keep])
        sign = np.array([np.sign(congruence(b[:, [j]], load[keep][:, [mi[j]]])[0, 0]) if mi[j] >= 0 else 1
                         for j in range(k)])
        # Regression factor scores; percentiles across the specification's sample.
        # Regression weights R^-1 S, with S = pattern @ phi the structure matrix (S = loadings when orthogonal).
        w = np.linalg.solve(corr, load if phi is None else load @ phi)
        s = ((x - x.mean(0)) / x.std(0)) @ w
        res = {"spec": name, "family": family, "n": df.height, "k": kk, "method": method}
        for j, f in enumerate(fnames):
            res[f"cong_{f}"] = mc[j]
        sel, var = fnames.index("Selection"), fnames.index("Variation")
        if mi[sel] >= 0 and mi[var] >= 0:
            ssel, svar = sign[sel] * s[:, mi[sel]], sign[var] * s[:, mi[var]]
            res["rho_sel_var_scores"] = spearmanr(ssel, svar).statistic
            if phi is not None:
                res["phi_sel_var"] = sign[sel] * sign[var] * phi[mi[sel], mi[var]]
            ci = use.index("log_citers5") if "log_citers5" in use else None
            if ci is not None:
                for f in fnames:
                    j = fnames.index(f)
                    res[f"cit_load_{f}"] = sign[j] * load[ci, mi[j]] if mi[j] >= 0 else np.nan
            rank = lambda v: (np.argsort(np.argsort(v)) + 0.5) / len(v)
            sc = df.select("t").with_columns(sel_pct=pl.Series(rank(ssel)), var_pct=pl.Series(rank(svar)))
            hits = sc.join(lm, on="t", how="inner")
            res["n_landmarks"] = hits.height
            if hits.height:
                res["lm_sel_top_quartile"] = int((hits["sel_pct"] >= 0.75).sum())
                res["lm_var_bottom_third"] = int((hits["var_pct"] < 1 / 3).sum())
                res["lm_min_sel_pct"] = hits["sel_pct"].min()
                lm_rows.extend({"spec": name, **r} for r in hits.drop("t").iter_rows(named=True))
        if phi is not None:
            matched = [j for j in range(k) if mi[j] >= 0]
            order = [mi[j] for j in matched]
            p = phi[np.ix_(order, order)] * np.outer(sign[matched], sign[matched])
            pl.DataFrame(p, schema=[fnames[j] for j in range(k) if mi[j] >= 0]) \
                .insert_column(0, pl.Series("factor", [fnames[j] for j in range(k) if mi[j] >= 0])) \
                .write_csv(out / "promax_phi.csv")
        print(f"{name:<40} n={df.height:>7,}  " + "  ".join(f"{f[:3]} {mc[j]:.2f}" for j, f in enumerate(fnames)))
        return res

    lm_rows: list[dict] = []
    specs = [run("baseline", "baseline", raw, cols)]
    # Sample.
    for lo, hi in config["year_splits"]:
        specs.append(run(f"years {lo}-{hi}", "sample", raw.filter(pl.col("year").is_between(lo, hi)), cols))
    for sf in list(config["subfields"]) + ["other venues"]:
        specs.append(run(f"subfield: {sf}", "sample", raw.filter(pl.col("subfield") == sf), cols))
    # Method.
    specs += [run("ML factor analysis", "method", raw, cols, method="ml"),
              run("promax (oblique)", "method", raw, cols, method="promax"),
              run("pooled percentiles (not within-year)", "method", raw, cols, groups=()),
              run("within subfield x year percentiles", "method", raw, cols, groups=("subfield", "year")),
              run("raw values (Pearson)", "method", raw, cols, raw_values=True),
              run("3 factors", "method", raw, cols, kk=3),
              run("5 factors", "method", raw, cols, kk=5)]
    # Measures.
    for c in cols:
        specs.append(run(f"drop {c}", "measures", raw, [m for m in cols if m != c]))
    for name, sw in config["swaps"].items():
        specs.append(run(f"swap {name}", "measures", raw, [sw.get(m, m) for m in cols]))
    specs.append(run("drop Fang F/G (no >=5-citation filter)", "measures", raw,
                     [m for m in cols if m not in ("fang_f", "fang_g")]))
    specs.append(run("partial out # distinct concepts", "measures", raw, cols, partial="n_unique_concepts"))
    res = pl.DataFrame(specs, infer_schema_length=None)
    res.write_csv(out / "specs.csv")
    pl.DataFrame(lm_rows).write_csv(out / "landmarks.csv")

    # Bootstrap: resample papers, re-estimate, match to baseline.
    boots = []
    for _ in range(config["bootstrap_n"]):
        xb = base_x[rng.integers(0, len(base_x), len(base_x))]
        _, c = match(base, varimax(pca_loadings(np.corrcoef(xb, rowvar=False), k)))
        boots.append(dict(zip([f"cong_{f}" for f in fnames], c)))
    boot = pl.DataFrame(boots)
    boot.write_csv(out / "bootstrap.csv")

    # Figure: congruence of every specification with the baseline factors.
    show = res.filter(pl.col("spec") != "baseline")
    m = show.select([f"cong_{f}" for f in fnames]).to_numpy()
    cmap = LinearSegmentedColormap.from_list("seq", ["#d0453a", "#f2e7c9", "#f0efec", "#84b9f3", "#1b64be"])
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    fig, ax = plt.subplots(figsize=(6.4, 0.24 * len(show) + 1.2), facecolor="white")
    cmap.set_bad("white")
    ax.imshow(np.ma.masked_invalid(m), cmap=cmap, vmin=0.6, vmax=1.0, aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            ax.text(j, i, "—" if np.isnan(m[i, j]) else f"{m[i, j]:.2f}", ha="center", va="center", fontsize=6.5,
                    color=INK, weight="bold" if m[i, j] < 0.85 else "normal")
    ax.set_xticks(range(k), fnames, fontsize=7.5)
    ax.xaxis.tick_top()
    ax.set_yticks(range(len(show)), show["spec"].to_list(), fontsize=6.8)
    fam = show["family"].to_list()
    for i in range(1, len(fam)):
        if fam[i] != fam[i - 1]:
            ax.axhline(i - 0.5, color="white", lw=3)
    ax.tick_params(length=0, colors=INK)
    for sp in ax.spines.values():
        sp.set_visible(False)
    fig.tight_layout()
    base_path = figure_path(out, "congruence")
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(base_path.with_suffix(f".{ext}"), dpi=dpi, facecolor="white")
    plt.close(fig)

    with pl.Config(tbl_rows=60, tbl_cols=30, tbl_width_chars=260, float_precision=2):
        summ = (f"{res}\n\nbootstrap congruence (n={config['bootstrap_n']}): min "
                + ", ".join(f"{f} {boot[f'cong_{f}'].min():.3f}" for f in fnames)
                + (f"\n\npromax factor correlations:\n{pl.read_csv(out / 'promax_phi.csv')}"
                   if (out / "promax_phi.csv").exists() else ""))
    (out / "summary.txt").write_text(summ + "\n")
    print(summ)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
