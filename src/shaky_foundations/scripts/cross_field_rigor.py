"""How well does the four-dimension structure recur across fields, judged against noise, chance, and alternatives?

Extends factors_by_field (one point estimate per field, CS as the reference) along the lines of standard cross-group
factor comparison. Same eleven measures, percentile ranks within field x publication year, PCA loadings + varimax,
factors matched one-to-one by Hungarian assignment on |Tucker congruence|.

1. Reference: an equal-weight pooled solution (pooled_n papers from every field), so no field is privileged. Each
   field's solution is compared with it (and with the published CS solution, factors_v9), and every pair of fields
   is compared after both are aligned to the pooled factors (19 x 19 matrix per factor).
2. Uncertainty and benchmarks: bootstrap 95% CIs (papers resampled within field); a split-half ceiling (two random
   halves of the same field compared with each other); a chance floor (each measure permuted independently, which
   removes all shared structure, then fitted and matched the same way; 95th percentile reported).
3. Annual resolution: every field x year (up to annual_n papers) compared with the pooled target, bootstrap CIs.
4. Measurement invariance: multi-group confirmatory factor analysis on the field correlation matrices (ML). Pattern =
   pooled varimax loadings with |loading| >= cfa_threshold. Configural (same pattern, all parameters free per field)
   vs metric (loadings equal across fields; factor variances and covariances free except in a reference field).
   Repeated as ESEM (every loading free, the standard remedy when simple-structure CFA misfits because of
   cross-loadings), for all fields and without the four with the lowest Convergence congruence.
   Judged by CFI and RMSEA (Chen 2007: a drop in CFI > .01 with a rise in RMSEA > .015 rejects metric invariance).
   The scalar step (equal intercepts) is not informative here: every measure is a within-field-year percentile,
   so its mean is 0.5 in every field by construction.
5. Diagnostics: congruence when each measure is left out in turn (from both field and pooled), and the matrix of
   correlation differences (field minus pooled).
7. Robustness, each field vs the pooled solution computed the same way: promax pattern instead of varimax; five
   factors (the four pooled factors matched among five); percentiles within year only (across all fields, not within
   field); papers with at least five citations in five years only (re-ranked).

Inputs: measures.parquet and fields.parquet from build_oa_fields.py (Midway3 job 65358306); factors_v9 loadings.
Outputs (output_dir): field_summary.csv, pairwise.csv, annual.csv, invariance.csv, leave_one_out.csv,
corr_diff.csv, robustness.csv, five_factor_loadings.csv, pooled_loadings.csv, config.yaml. Figures: <run>_{annual,pairwise}.{png,pdf}.

    uv run python src/shaky_foundations/scripts/cross_field_rigor.py configs/shaky_foundations/cross_field_rigor.yaml
"""

import argparse
import shutil
import sys
from pathlib import Path

import matplotlib
import numpy as np
import polars as pl
from scipy.optimize import minimize

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.shaky_foundations.scripts.analyze_factors import varimax
from src.shaky_foundations.scripts.factor_robustness import congruence, match, pca_loadings, promax
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "measures_path", "fields_path", "reference_dir", "factor_names", "measures", "years",
            "field_n", "pooled_n", "annual_n", "annual_min_n", "n_boot", "n_boot_annual", "n_split", "n_floor",
            "cfa_threshold", "cfa_n", "cfa_reference", "seed", "field_labels"]
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e7e6e2"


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
    if config["cfa_reference"] not in config["field_labels"]:
        raise ValueError("FATAL: cfa_reference must be one of field_labels")


def rank_within(df: pl.DataFrame, cols: list[str], by: list[str]) -> pl.DataFrame:
    return df.with_columns([((pl.col(c).rank("average").over(by) - 0.5) / pl.col(c).count().over(by)).alias(c)
                            for c in cols])


def solve(x: np.ndarray, k: int, rotation: str = "varimax") -> np.ndarray:
    corr = np.corrcoef(x, rowvar=False)
    load = pca_loadings(corr, k)
    return promax(load)[0] if rotation == "promax" else varimax(load)


def align(target: np.ndarray, sol: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Columns of sol matched and sign-aligned to target's columns; returns (aligned, per-factor congruence)."""
    idx, cong = match(target, sol)
    a = sol[:, idx]
    return a * np.sign(np.diag(congruence(target, a))), cong


def boot_cong(x: np.ndarray, target: np.ndarray, k: int, reps: int, rng) -> np.ndarray:
    return np.array([align(target, solve(x[rng.integers(0, len(x), len(x))], k))[1] for _ in range(reps)])


# ---------------- multi-group CFA / ESEM (ML on correlation matrices, analytic gradients) ----------------
def _group(S: np.ndarray, L: np.ndarray, c: np.ndarray, th: np.ndarray, unit: bool):
    """ML discrepancy for one group and its gradients w.r.t. loadings L, Cholesky entries c of phi, log-uniquenesses."""
    k = L.shape[1]
    tri = np.tril_indices(k)
    C = np.zeros((k, k))
    C[tri] = c
    norms = np.linalg.norm(C, axis=1, keepdims=True)
    Ct = C / norms if unit else C
    phi = Ct @ Ct.T
    sig = L @ phi @ L.T + np.diag(np.exp(th))
    sgn, ld = np.linalg.slogdet(sig)
    if sgn <= 0:
        return 1e6, np.zeros_like(L), np.zeros_like(c), np.zeros_like(th)
    inv = np.linalg.inv(sig)
    f = ld + np.trace(inv @ S) - np.linalg.slogdet(S)[1] - len(S)
    Gm = inv - inv @ S @ inv
    gL = 2 * Gm @ L @ phi
    gC = 2 * (L.T @ Gm @ L) @ Ct
    if unit:
        gC = (gC - (gC * Ct).sum(1, keepdims=True) * Ct) / norms
    return f, gL, gC[tri], np.diag(Gm) * np.exp(th)


def fit_cfa(S_list: list[np.ndarray], ns: list[int], pattern: np.ndarray, start: np.ndarray, metric: bool,
            ref: int) -> tuple[float, int]:
    """Returns (chi-square, df). Configural: every parameter free per group (factor variances 1). Metric: loadings
    shared; factor variances fixed to 1 only in group ref. A full pattern (every loading free) is the ESEM / EFA case:
    the optimiser is over-parameterised there, so df subtracts the k(k-1)/2 rotational indeterminacy."""
    esem = bool(pattern.all())
    p, k = pattern.shape
    nl, nc, G = int(pattern.sum()), k * (k + 1) // 2, len(S_list)
    c0 = np.eye(k)[np.tril_indices(k)]
    th0 = np.log(np.clip(1 - (start ** 2).sum(1), 0.1, 0.95))
    N = sum(ns)

    def lam(v):
        L = np.zeros((p, k))
        L[pattern] = v
        return L

    def run(groups, shared):
        def f(x):
            L = lam(x[:nl])
            tot, gl, g = 0.0, np.zeros((p, k)), np.zeros_like(x)
            for j, (gi, S, n) in enumerate(groups):
                o = (nl if shared else 0) + j * (nc + p) + (0 if shared else nl)
                fv, gL, gC, gT = _group(S, L, x[o:o + nc], x[o + nc:o + nc + p], unit=(gi == ref) or not metric)
                w = (n - 1) / N
                tot += w * fv
                gl += w * gL
                g[o:o + nc], g[o + nc:o + nc + p] = w * gC, w * gT
            g[:nl] = gl[pattern]
            return tot, g
        x0 = np.r_[start[pattern], np.tile(np.r_[c0, th0], len(groups))]
        r = minimize(f, x0, jac=True, method="L-BFGS-B", options={"maxiter": 20000, "ftol": 1e-14, "gtol": 1e-9})
        if not r.success:
            print(f"  optimiser: {r.message}", flush=True)
        return r.fun * N

    if not metric:
        chi = sum(run([(g, S, n)], False) for g, (S, n) in enumerate(zip(S_list, ns)))
        npar = G * (nl + p - k * (k - 1) // 2) if esem else G * (nl + k * (k - 1) // 2 + p)
    else:
        chi = run([(g, S, n) for g, (S, n) in enumerate(zip(S_list, ns))], True)
        npar = (nl - k * (k - 1) // 2 if esem else nl + k * (k - 1) // 2) + (G - 1) * nc + G * p
    return chi, G * p * (p + 1) // 2 - npar


def fit_indices(chi: float, df: int, chi0: float, df0: int, n_total: int, G: int) -> dict:
    cfi = 1 - max(chi - df, 0) / max(chi0 - df0, chi - df, 1e-12)
    rmsea = np.sqrt(G) * np.sqrt(max(chi - df, 0) / (df * n_total))
    rmsea0 = np.sqrt(G) * np.sqrt(max(chi0 - df0, 0) / (df0 * n_total))   # Kenny et al. 2015: CFI is
    return {"chi2": chi, "df": df, "CFI": cfi, "RMSEA": rmsea, "RMSEA_null": rmsea0}  # uninformative if < .158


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
    cols, names, labels = config["measures"], config["factor_names"], config["field_labels"]
    k, p = len(names), len(cols)
    y0, y1 = config["years"]
    cs_ref = pl.read_csv(Path(config["reference_dir"]) / "loadings.csv").drop("measure").to_numpy()
    fields = sorted(labels)
    if args.debug:
        for key in ["n_boot", "n_boot_annual", "n_split", "n_floor"]:
            config[key] = 3
        config["field_n"], config["pooled_n"], config["annual_n"] = 50_000, 20_000, 5_000

    # ---------- load: per field, percentile within field-year; keep a main sample and per-year samples ----------
    meas = (pl.read_parquet(config["measures_path"])
            .select("wid", "cd5", "fang_f", "fang_g", "l_surprise", "l_prescience", "l_emergence", "novel_pair_frac",
                    "cites5", log_citers5=(pl.col("cites5").fill_null(0) + 1).log(),
                    log_refs=(pl.col("nrefs") + 1).log()))
    main_x, main_raw, annual = {}, {}, {}
    for f in fields:
        d = (pl.scan_parquet(config["fields_path"]).filter((pl.col("field") == f) & pl.col("yr").is_between(y0, y1))
             .select("wid", "yr", "size_H0", "size_H1").collect().join(meas, on="wid", how="inner").drop_nulls(cols))
        raw = d.select("yr", "cites5", *cols)
        r = rank_within(raw, cols, ["yr"])
        s = r.sample(min(r.height, config["field_n"]), seed=config["seed"])
        main_x[f] = s.select(cols).to_numpy()
        main_raw[f] = raw.sample(min(raw.height, config["field_n"]), seed=config["seed"])
        sub = (r.with_columns(_u=pl.int_range(pl.len()).shuffle(seed=config["seed"]).over("yr"))
               .filter(pl.col("_u") < config["annual_n"]))
        annual[f] = {int(yr): g.select(cols).to_numpy() for (yr,), g in sub.partition_by("yr", as_dict=True).items()}
        print(f"loaded {f:22s} n={d.height:>10,}  sample {len(main_x[f]):,}", flush=True)
    del meas

    pooled = np.vstack([x[rng.choice(len(x), min(len(x), config["pooled_n"]), replace=False)] for x in main_x.values()])
    P = align(cs_ref, solve(pooled, k))[0]     # pooled target, columns in the paper's order and sign
    pl.DataFrame({"measure": cols, **{n: P[:, j] for j, n in enumerate(names)}}).write_csv(out / "pooled_loadings.csv")
    print("pooled vs CS (v9):", np.round(np.diag(congruence(cs_ref, P)), 3))

    # ---------- 1-2: field vs pooled, CIs, split-half ceiling, chance floor, field vs CS ----------
    rows, aligned = [], {}
    for f in fields:
        x = main_x[f]
        sol = solve(x, k)
        aligned[f], cong = align(P, sol)
        bc = boot_cong(x, P, k, config["n_boot"], rng)
        split = []
        for _ in range(config["n_split"]):
            perm = rng.permutation(len(x))
            a, b = perm[: len(x) // 2], perm[len(x) // 2:]
            split.append(np.abs(np.diag(congruence(align(P, solve(x[a], k))[0], align(P, solve(x[b], k))[0]))))
        floor = [align(P, solve(np.column_stack([rng.permutation(c) for c in x.T]), k))[1]
                 for _ in range(config["n_floor"])]
        cs_cong = align(cs_ref, sol)[1]
        r = {"field": f, "n": len(x)}
        for j, nme in enumerate(names):
            r |= {f"{nme}": cong[j], f"{nme}_lo": np.quantile(bc[:, j], .025), f"{nme}_hi": np.quantile(bc[:, j], .975),
                  f"{nme}_ceiling": float(np.median(np.array(split)[:, j])),
                  f"{nme}_floor95": float(np.quantile(np.array(floor)[:, j], .95)), f"{nme}_vsCS": cs_cong[j]}
        rows.append(r)
        print(f"{f:22s} " + "  ".join(f"{nme[:4]} {cong[j]:.3f} [{r[nme + '_lo']:.3f},{r[nme + '_hi']:.3f}] "
                                      f"ceil {r[nme + '_ceiling']:.3f} floor {r[nme + '_floor95']:.2f}"
                                      for j, nme in enumerate(names)), flush=True)
    FS = pl.DataFrame(rows)
    FS.write_csv(out / "field_summary.csv")
    prow = []
    for f in fields:
        for g in fields:
            c = np.abs(np.diag(congruence(aligned[f], aligned[g])))
            prow.append({"field_a": f, "field_b": g, **{n: c[j] for j, n in enumerate(names)}})
    PW = pl.DataFrame(prow)
    PW.write_csv(out / "pairwise.csv")

    # ---------- 3: annual ----------
    arows = []
    for f in fields:
        for yr in sorted(annual[f]):
            x = annual[f][yr]
            if len(x) < config["annual_min_n"] or (x.std(0) == 0).any():
                print(f"annual {f} {yr}: n={len(x)}, constant: {[c for c, v in zip(cols, x.std(0)) if v == 0]}, skipped")
                continue
            cong = align(P, solve(x, k))[1]
            bc = boot_cong(x, P, k, config["n_boot_annual"], rng)
            arows.append({"field": f, "year": yr, "n": len(x),
                          **{n: cong[j] for j, n in enumerate(names)},
                          **{f"{n}_lo": np.quantile(bc[:, j], .025) for j, n in enumerate(names)},
                          **{f"{n}_hi": np.quantile(bc[:, j], .975) for j, n in enumerate(names)}})
        print(f"annual {f} done", flush=True)
    AN = pl.DataFrame(arows)
    AN.write_csv(out / "annual.csv")

    # ---------- 4: multi-group CFA ----------
    pattern = np.abs(P) >= config["cfa_threshold"]
    for i in range(p):
        pattern[i, np.argmax(np.abs(P[i]))] = True
    S_list, ns = [], []
    for f in fields:
        x = main_x[f][: config["cfa_n"]]
        S_list.append(np.corrcoef(x, rowvar=False))
        ns.append(len(x))
    G, ref = len(fields), fields.index(config["cfa_reference"])
    chi0 = sum((n - 1) * -np.linalg.slogdet(S)[1] for S, n in zip(S_list, ns))
    df0 = G * p * (p - 1) // 2
    inv = []
    full = np.ones_like(pattern)
    for fam, pat in [("CFA", pattern), ("ESEM", full)]:
        for step, metric in [("configural", False), ("metric", True)]:
            chi, df = fit_cfa(S_list, ns, pat, P, metric, ref)
            inv.append({"family": fam, "model": step, "groups": "all fields",
                        **fit_indices(chi, df, chi0, df0, sum(ns), G)})
            print(inv[-1], flush=True)
    # metric invariance without the four fields whose Convergence matches least
    low = FS.sort("Convergence")["field"].to_list()[:4]
    keep = [i for i, f in enumerate(fields) if f not in low]
    Sk, nk = [S_list[i] for i in keep], [ns[i] for i in keep]
    chi0k = sum((n - 1) * -np.linalg.slogdet(S)[1] for S, n in zip(Sk, nk))
    for step, metric in [("configural", False), ("metric", True)]:
        chi, df = fit_cfa(Sk, nk, full, P, metric, [fields[i] for i in keep].index(config["cfa_reference"]))
        inv.append({"family": "ESEM", "model": step, "groups": "excluding " + ", ".join(low),
                    **fit_indices(chi, df, chi0k, len(keep) * p * (p - 1) // 2, sum(nk), len(keep))})
        print(inv[-1], flush=True)
    pl.DataFrame(inv).write_csv(out / "invariance.csv")
    pl.DataFrame({"measure": cols, **{n: pattern[:, j] for j, n in enumerate(names)}}).write_csv(out / "cfa_pattern.csv")

    # ---------- 5: leave one measure out; correlation differences ----------
    lrows = []
    Rp = np.corrcoef(pooled, rowvar=False)
    crow = []
    for f in fields:
        x = main_x[f]
        for i, m in enumerate(cols):
            keepc = [c for c in range(p) if c != i]
            Pm = align(np.delete(P, i, 0), solve(pooled[:, keepc], k))[0]
            cong = align(Pm, solve(x[:, keepc], k))[1]
            lrows.append({"field": f, "dropped": m, **{n: cong[j] for j, n in enumerate(names)}})
        D = np.corrcoef(x, rowvar=False) - Rp
        for a in range(p):
            for b in range(p):
                crow.append({"field": f, "a": cols[a], "b": cols[b], "diff": D[a, b]})
    pl.DataFrame(lrows).write_csv(out / "leave_one_out.csv")
    pl.DataFrame(crow).write_csv(out / "corr_diff.csv")

    # ---------- 7: robustness ----------
    rrows = []
    def add(variant, sols, target):
        for f, s in sols.items():
            rrows.append({"variant": variant, "field": f, **{n: c for n, c in zip(names, align(target, s)[1])}})
    add("baseline (varimax, 4)", {f: solve(main_x[f], k) for f in fields}, P)
    Pp = align(P, solve(pooled, k, "promax"))[0]
    add("promax", {f: solve(main_x[f], k, "promax") for f in fields}, Pp)
    five = {f: solve(main_x[f], k + 1) for f in fields}
    add("five factors", five, P)
    frows = []
    for f, s5 in five.items():           # five-factor loadings: four matched to the pooled factors, plus the extra one
        idx, _ = match(P, s5)
        extra = [j for j in range(k + 1) if j not in idx][0]
        a5 = np.column_stack([s5[:, idx], s5[:, extra]])
        a5[:, :k] *= np.sign(np.diag(congruence(P, a5[:, :k])))
        a5[:, k] *= np.sign(a5[np.argmax(np.abs(a5[:, k])), k])   # largest loading positive
        for i, m in enumerate(cols):
            frows.append({"field": f, "measure": m, **{n: a5[i, j] for j, n in enumerate(names + ["Fifth"])}})
    pl.DataFrame(frows).write_csv(out / "five_factor_loadings.csv")
    allraw = pl.concat([main_raw[f].with_columns(field=pl.lit(f)) for f in fields])
    g = rank_within(allraw, cols, ["yr"])
    gx = {f: g.filter(pl.col("field") == f).select(cols).to_numpy() for f in fields}
    Pg = align(P, solve(np.vstack([v[: config["pooled_n"]] for v in gx.values()]), k))[0]
    add("percentile within year only", {f: solve(v, k) for f, v in gx.items()}, Pg)
    c5 = {f: rank_within(main_raw[f].filter(pl.col("cites5") >= 5), cols, ["yr"]).select(cols).to_numpy()
          for f in fields}
    Pc = align(P, solve(np.vstack([v[: config["pooled_n"]] for v in c5.values()]), k))[0]
    add("cited 5+ times in 5 years", {f: solve(v, k) for f, v in c5.items() if len(v) > 5000}, Pc)
    RB = pl.DataFrame(rrows)
    RB.write_csv(out / "robustness.csv")
    print(RB.group_by("variant", maintain_order=True).agg([pl.col(n).min().alias(f"{n}_min") for n in names]
                                                         + [pl.col("Convergence").median().alias("Conv_median")]))

    # ---------- diagnostic figures ----------
    plt.rcParams.update({"font.family": "Arial", "font.size": 6, "pdf.fonttype": 42, "axes.linewidth": 0.5})
    order = FS.sort("Convergence", descending=True)["field"].to_list()
    fig, axes = plt.subplots(4, 5, figsize=(183 / 25.4, 140 / 25.4), sharex=True, sharey=True)
    for ax, f in zip(axes.flat, order):
        d = AN.filter(pl.col("field") == f)
        for n, c in zip(names, ["#8a8984", "#d9822b", "#5b5a56", "#2a78d6"]):
            ax.fill_between(d["year"], d[f"{n}_lo"], d[f"{n}_hi"], color=c, alpha=0.2, lw=0)
            ax.plot(d["year"], d[n], color=c, lw=0.8, label=n)
        ax.axhline(0.95, color=MUTED, lw=0.4, ls=(0, (2, 2)))
        ax.set_title(labels[f], fontsize=6, pad=2)
        ax.set_ylim(0.4, 1.01)
        for s in ["top", "right"]:
            ax.spines[s].set_visible(False)
    axes.flat[-1].axis("off")
    axes.flat[0].legend(frameon=False, fontsize=5, loc="lower left")
    fig.supylabel("Congruence with pooled solution", fontsize=6)
    fig.tight_layout()
    base = figure_path(out, "annual")
    fig.savefig(base.with_suffix(".png"), dpi=300)
    fig.savefig(base.with_suffix(".pdf"))
    plt.close(fig)

    fig, axes = plt.subplots(1, 4, figsize=(183 / 25.4, 55 / 25.4))
    cmap = LinearSegmentedColormap.from_list("c", ["#f7f6f3", "#b9d3f0", "#2a78d6", "#123f7a"])
    for ax, n in zip(axes, names):
        M = np.array([[PW.filter((pl.col("field_a") == a) & (pl.col("field_b") == b))[n][0] for b in order]
                      for a in order])
        im = ax.imshow(M, cmap=cmap, vmin=0.6, vmax=1)
        ax.set_title(n, fontsize=6)
        ax.set_xticks(range(len(order)), [labels[f] for f in order], rotation=90, fontsize=4)
        ax.set_yticks(range(len(order)), [labels[f] for f in order] if n == names[0] else [], fontsize=4)
    fig.colorbar(im, ax=axes, shrink=0.7, label="Congruence")
    base = figure_path(out, "pairwise")
    fig.savefig(base.with_suffix(".png"), dpi=300)
    fig.savefig(base.with_suffix(".pdf"))
    plt.close(fig)
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
