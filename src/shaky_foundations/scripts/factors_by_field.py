"""Does the four-dimension structure of creativity metrics hold in every discipline and era?

For each OpenAlex level-0 field (19) and era (whole window and each sub-period), fit the same factor model as the CS
paper (factors_v9): the same eleven measures, percentile ranks within field x publication year, principal-component
loadings rotated by varimax. Compare every solution with the CS reference loadings by Tucker congruence, after
matching factors one-to-one (Hungarian on |congruence|). Conventional reading: >= .95 same factor, .85-.95 fairly
similar, < .85 different.

Inputs (build_oa_fields.py on Midway3): measures.parquet (one row per work) and fields.parquet (one row per work x
field, with that field's hole sizes; NULL where the field-year has no homology file). A work in several fields enters
each field's analysis. Rows missing any measure are dropped, as in the CS analysis.

Outputs (output_dir): summary.csv (one row per field x era: n, parallel-analysis k, eigenvalues, variance of 4
varimax factors, congruence with each CS factor, plus a compact name of what each matched factor loads on),
loadings.csv (field x era x measure, columns aligned and sign-matched to the CS factors), config.yaml.
Figure (track figures folder): <run>_congruence.{png,pdf}, congruence with each CS factor, one panel per era.

    uv run python src/shaky_foundations/scripts/factors_by_field.py configs/shaky_foundations/factors_by_field.yaml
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
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, match, pca_loadings, pct
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "reference_dir", "factor_names", "measures", "eras", "k",
            "max_n", "parallel_n", "parallel_reps", "seed", "field_labels"]
INK, MUTED = "#0b0b0b", "#52514e"


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["measures_path"], config["fields_path"], Path(config["reference_dir"]) / "loadings.csv"]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    ref = pl.read_csv(Path(config["reference_dir"]) / "loadings.csv")["measure"].to_list()
    if ref != config["measures"]:
        raise ValueError(f"FATAL: measures must match the reference loadings order {ref}")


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
    cols, k, names = config["measures"], config["k"], config["factor_names"]
    ref = pl.read_csv(Path(config["reference_dir"]) / "loadings.csv").drop("measure").to_numpy()

    meas = (pl.read_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_prescience", "l_emergence", "novel_pair_frac",
                    log_citers5=(pl.col("cites5").fill_null(0) + 1).log(), log_refs=(pl.col("nrefs") + 1).log()))
    fields = sorted(config["field_labels"])
    if args.debug:
        fields = fields[:2]
    rows, lrows = [], []
    for f in fields:
        fd = (pl.scan_parquet(config["fields_path"]).filter(pl.col("field") == f)
              .select("wid", "yr", "size_H0", "size_H1").collect()
              .join(meas, on="wid", how="inner").drop_nulls(cols))
        for era, (y0, y1) in config["eras"].items():
            d = fd.filter(pl.col("yr").is_between(y0, y1))
            if d.height > config["max_n"]:
                d = d.sample(config["max_n"], seed=config["seed"])
            if d.height < 5000:
                print(f"{f} {era}: n = {d.height}, skipped")
                continue
            x = pct(d.rename({"yr": "year"}), cols)
            corr = np.corrcoef(x, rowvar=False)
            eig = np.sort(np.linalg.eigvalsh(corr))[::-1]
            sub = x[rng.choice(len(x), min(len(x), config["parallel_n"]), replace=False)]
            null = np.quantile([np.sort(np.linalg.eigvalsh(np.corrcoef(
                np.column_stack([rng.permutation(c) for c in sub.T]), rowvar=False)))[::-1]
                for _ in range(config["parallel_reps"])], 0.95, axis=0)
            pa_k = int(np.argmax(eig <= null)) if (eig <= null).any() else len(eig)
            rot = varimax(pca_loadings(corr, k))
            idx, cong = match(ref, rot)
            sgn = np.sign(np.diag(congruence(ref, rot[:, idx])))
            aligned = rot[:, idx] * sgn
            top = [", ".join(cols[i] for i in np.argsort(-np.abs(aligned[:, j]))[:2]) for j in range(k)]
            r = {"field": f, "era": era, "n": d.height, "pa_k": pa_k,
                 **{f"eig{i + 1}": eig[i] for i in range(5)}, "var4": float((rot ** 2).sum() / len(cols)),
                 **{f"cong_{n}": c for n, c in zip(names, cong)}, **{f"top_{n}": t for n, t in zip(names, top)}}
            rows.append(r)
            for i, m in enumerate(cols):
                lrows.append({"field": f, "era": era, "measure": m, **{n: aligned[i, j] for j, n in enumerate(names)}})
            print(f"{f:22s} {era:10s} n={d.height:>9,} PA k={pa_k}  " + "  ".join(f"{n[:4]} {c:.2f}" for n, c in zip(names, cong)), flush=True)

    S = pl.DataFrame(rows)
    S.write_csv(out / "summary.csv")
    pl.DataFrame(lrows).write_csv(out / "loadings.csv")

    # Figure: congruence with each CS factor; rows = fields, columns = factors, one panel per era.
    eras = list(config["eras"])
    labels = config["field_labels"]
    order = S.filter(pl.col("era") == eras[0]).sort(pl.mean_horizontal([f"cong_{n}" for n in names]), descending=True)["field"].to_list()
    plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42})
    fig, axes = plt.subplots(1, len(eras), figsize=(183 / 25.4, 95 / 25.4), sharey=True)
    cmap = LinearSegmentedColormap.from_list("c", ["#f7f6f3", "#b9d3f0", "#2a78d6", "#123f7a"])
    for ax, era in zip(np.atleast_1d(axes), eras):
        M = np.full((len(order), k), np.nan)
        for i, f in enumerate(order):
            r = S.filter((pl.col("field") == f) & (pl.col("era") == era))
            if r.height:
                M[i] = [r[f"cong_{n}"][0] for n in names]
        ax.imshow(M, cmap=cmap, vmin=0.5, vmax=1.0, aspect="auto")
        for i in range(M.shape[0]):
            for j in range(k):
                if not np.isnan(M[i, j]):
                    ax.text(j, i, f"{M[i, j]:.2f}".lstrip("0"), ha="center", va="center", fontsize=5,
                            color="white" if M[i, j] >= 0.9 else INK)
        ax.set_xticks(range(k), names, rotation=45, ha="left")
        ax.xaxis.tick_top()
        ax.set_title(f"{era} ({config['eras'][era][0]}–{config['eras'][era][1]})", fontsize=6, pad=24)
        ax.tick_params(length=0)
        for s in ax.spines.values():
            s.set_visible(False)
    np.atleast_1d(axes)[0].set_yticks(range(len(order)), [labels[f] for f in order])
    fig.text(0.5, 0.01, "Tucker congruence with the computer-science factor (≥ .95 same, .85–.95 fairly similar)",
             ha="center", fontsize=6, color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    base = figure_path(out, "congruence")
    fig.savefig(base.with_suffix(".png"), dpi=300)
    fig.savefig(base.with_suffix(".pdf"))
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
