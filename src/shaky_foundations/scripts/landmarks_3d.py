"""4-D view of landmark papers: variation, selection and dispersal on the axes, and (optional `color`) a fourth
factor, consolidation, as marker colour on a one-hue ramp.

The floor of the cube is the selection x variation plane of Figure 2; height is dispersal, drawn as a stem from
the floor so depth can be read. The other notable papers (top 1% of 2025 citations within year, from a
factor_case_studies run) are shown faintly for context. All values are percentiles across the factor sample, as
computed by taxonomy_figures.py (landmarks) and factor_case_studies.py (notable papers).

Outputs (track figures folder):
  <run>_landmarks_3d.{png,pdf}     static, for print
  <run>_landmarks_3d.html          interactive standalone page (rotate, zoom, hover; plotly.js from its CDN)
  <run>_landmarks_3d_embed.html    the same figure as a fragment for render_report.py's `<!-- embed: ... -->`;
                                   it hides the static image just before it once plotly loads
Output dir: config.yaml, summary.txt.

    uv run python src/shaky_foundations/scripts/landmarks_3d.py configs/shaky_foundations/landmarks_3d.yaml
"""

import argparse
import json
import shutil
import sys
from pathlib import Path

import matplotlib
import polars as pl

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import colormaps
from matplotlib.colors import LinearSegmentedColormap, to_hex

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.figures import figure_path
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "landmark_scores_path", "notable_scores_path", "axes", "view", "label_offsets",
            "plotly_cdn", "camera_eye"]
INK, MUTED, GRID, BLUE, CONTEXT = "#0b0b0b", "#52514e", "#e6e5e1", "#257de0", "#c9c8c2"
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"


def colour_map(col: dict):
    """A named matplotlib colormap (`cmap`, e.g. RdBu: red low, blue high) or a ramp through the listed colours."""
    return colormaps[col["cmap"]] if "cmap" in col else LinearSegmentedColormap.from_list("ramp", col["ramp"])


def validate_config(config: dict) -> None:
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for p in [config["landmark_scores_path"], config["notable_scores_path"]]:
        if not Path(p).exists():
            raise FileNotFoundError(f"FATAL: {p} missing")
    if "color" in config and not ({"landmark_col", "label", "range"} <= set(config["color"])
                                  and ("ramp" in config["color"]) != ("cmap" in config["color"])):
        raise ValueError("FATAL: color needs landmark_col, label, range [lo, hi] and one of ramp [colours] or cmap")
    if set(config["axes"]) != {"x", "y", "z"}:
        raise ValueError("FATAL: axes needs x, y and z, each {landmark_col, notable_col, label}")


def static_figure(land: pl.DataFrame, notable: pl.DataFrame, config: dict, path: Path) -> None:
    ax_cfg = config["axes"]
    X, Y, Z = (ax_cfg[a]["landmark_col"] for a in "xyz")
    fig = plt.figure(figsize=(6.4, 5.6), facecolor="white")
    ax = fig.add_subplot(projection="3d", computed_zorder=False)
    acc = config.get("accent", {})   # optional: {landmark_scale, context_opacity, bold_labels} to make landmarks stand out
    ax.scatter(*(notable[ax_cfg[a]["notable_col"]] for a in "xyz"), s=3, color=CONTEXT,
               alpha=acc.get("context_opacity", 0.35), linewidth=0,
               depthshade=False, label="other top-1% cited papers")
    for r in land.iter_rows(named=True):
        ax.plot([r[X]] * 2, [r[Y]] * 2, [0, r[Z]], color=MUTED, lw=0.5, alpha=0.6)
        ax.scatter(r[X], r[Y], 0, s=4, color=MUTED, alpha=0.6, linewidth=0, depthshade=False)
    col = config.get("color")
    if col:
        cmap = colour_map(col)
        sc = ax.scatter(land[X], land[Y], land[Z], s=30 * acc.get("landmark_scale", 1) ** 2, c=land[col["landmark_col"]], cmap=cmap, vmin=col["range"][0],
                        vmax=col["range"][1], edgecolor=MUTED if "cmap" in col else "white",
                        linewidth=0.4 if "cmap" in col else 0.8, depthshade=False,
                        label=config.get("landmark_legend", "landmark paper"), zorder=5)
        cb = fig.colorbar(sc, ax=ax, shrink=0.35, aspect=14, pad=0.0, location="left", anchor=(1.0, 0.25),
                          extend="min" if col["range"][0] > 0 else "neither")
        if "ticks" in col:   # optional tick positions for the colour bar
            cb.set_ticks(col["ticks"])
        cb.set_label(col["label"], fontsize=7, color=INK)
        cb.ax.tick_params(labelsize=6.5, colors=MUTED, length=0)
        cb.outline.set_visible(False)
    else:
        ax.scatter(land[X], land[Y], land[Z], s=30, color=BLUE, edgecolor="white", linewidth=0.8, depthshade=False,
                   label=config.get("landmark_legend", "landmark paper"), zorder=5)
    offs = config["label_offsets"]
    for r in land.iter_rows(named=True):
        if not r["label"]:
            continue
        dx, dy, dz = offs.get(r["label"], [0.0, 0.0, 0.035])
        ax.text(r[X] + dx, r[Y] + dy, r[Z] + dz, r["label"], fontsize=6.5 if acc else 6, color=INK, zorder=6,
                fontweight="bold" if acc.get("bold_labels") else "normal",
                ha="right" if dx < 0 else ("left" if dx > 0 else "center"), va="bottom")
    for setlim in [ax.set_xlim, ax.set_ylim, ax.set_zlim]:
        setlim(0, 1)
    ax.set_xlabel(ax_cfg["x"]["label"], fontsize=7.5, color=INK, labelpad=2)
    ax.set_ylabel(ax_cfg["y"]["label"], fontsize=7.5, color=INK, labelpad=2)
    ax.set_zlabel(ax_cfg["z"]["label"], fontsize=7.5, color=INK, labelpad=0)
    ticks = [0, 0.5, 1]
    ax.set_xticks(ticks), ax.set_yticks(ticks), ax.set_zticks(ticks)
    ax.tick_params(labelsize=6.5, colors=MUTED, pad=0)
    for axis in [ax.xaxis, ax.yaxis, ax.zaxis]:
        axis.set_pane_color((1, 1, 1, 0))
        axis._axinfo["grid"].update(color=GRID, linewidth=0.6)
        axis.line.set_color(GRID)
    ax.view_init(elev=config["view"]["elev"], azim=config["view"]["azim"])
    ax.set_box_aspect(None, zoom=1.0)
    ax.legend(loc="upper left", bbox_to_anchor=(0.06, 0.96), fontsize=6.5, frameon=False, ncol=2, handletextpad=0.3,
              markerscale=1.2)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
    for ext, dpi in [("pdf", None), ("png", 300)]:
        fig.savefig(path.with_suffix(f".{ext}"), dpi=dpi, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)


def plotly_spec(land: pl.DataFrame, notable: pl.DataFrame, config: dict) -> tuple[list, dict]:
    ax_cfg = config["axes"]
    lc = {a: ax_cfg[a]["landmark_col"] for a in "xyz"}
    nc = {a: ax_cfg[a]["notable_col"] for a in "xyz"}
    names = {a: ax_cfg[a]["label"] for a in "xyz"}
    hover = (f"<b>%{{customdata}}</b><br>{names['x']}: %{{x:.2f}}<br>{names['y']}: %{{y:.2f}}<br>"
             f"{names['z']}: %{{z:.2f}}<extra></extra>")
    col = config.get("color")
    lhover = hover.replace("<extra>", f"<br>{col['label']}: %{{marker.color:.2f}}<extra>") if col else hover
    acc = config.get("accent", {})
    lmarker = ({"size": 6 * acc.get("landmark_scale", 1), "color": [round(v, 4) for v in land[col["landmark_col"]].to_list()],
                "colorscale": [[i / 10, to_hex(colour_map(col)(i / 10))] for i in range(11)], "cmin": col["range"][0],
                "cmax": col["range"][1], "line": {"color": MUTED if "cmap" in col else "white", "width": 1},
                "colorbar": {"title": {"text": col["label"], "side": "right"}, "thickness": 12, "len": 0.45,
                             "x": 0.02, "xanchor": "left", "y": 0.35, "outlinewidth": 0, "tickfont": {"color": MUTED},
                             **({"tickvals": col["ticks"]} if "ticks" in col else {})}}
               if col else {"size": 5.5, "color": BLUE, "line": {"color": "white", "width": 1}})
    r4 = lambda s: [round(v, 4) for v in s.to_list()]
    traces = [{"type": "scatter3d", "mode": "markers", "name": "other top-1% cited papers",
               "x": r4(notable[nc["x"]]), "y": r4(notable[nc["y"]]), "z": r4(notable[nc["z"]]),
               **({"hovertemplate": hover,
                   "customdata": [f"{(t or 'untitled')[:80]}{'…' if len(t or '') > 80 else ''} ({y})"
                                  for t, y in zip(notable["title"], notable["year"])]}
                  if config.get("context_hover", True) else {"hoverinfo": "skip"}),
               "marker": {"size": 2.5, "color": CONTEXT, "opacity": acc.get("context_opacity", 0.6)}}]
    stems = {"x": [], "y": [], "z": []}
    for r in land.iter_rows(named=True):
        stems["x"] += [r[lc["x"]], r[lc["x"]], None]
        stems["y"] += [r[lc["y"]], r[lc["y"]], None]
        stems["z"] += [0, r[lc["z"]], None]
    traces.append({"type": "scatter3d", "mode": "lines", "name": "stem to floor", "hoverinfo": "skip",
                   "showlegend": False, "line": {"color": MUTED, "width": 3 if acc else 2}, "opacity": 0.7 if acc else 0.45, **stems})
    traces.append({"type": "scatter3d", "mode": "markers+text", "name": config.get("landmark_legend", "landmark paper"),
                   "x": r4(land[lc["x"]]), "y": r4(land[lc["y"]]), "z": r4(land[lc["z"]]),
                   "text": land["label"].to_list(),
                   "customdata": [f"{l or (t[:80] + ('…' if len(t) > 80 else ''))} ({y})"
                                  for l, t, y in zip(land["label"], land["title"] if "title" in land.columns
                                                     else land["label"], land["year"])],
                   "textposition": "top center",
                   "textfont": {"size": 12 if acc else 11, "color": INK, "weight": "bold" if acc.get("bold_labels") else "normal"}, "hovertemplate": lhover,
                   "marker": lmarker})
    axis = lambda a: {"title": {"text": names[a]}, "range": [0, 1], "tickvals": [0, 0.5, 1], "gridcolor": GRID,
                      "backgroundcolor": "white", "showbackground": True, "zeroline": False,
                      "tickfont": {"color": MUTED}}
    layout = {"scene": {"xaxis": axis("x"), "yaxis": axis("y"), "zaxis": axis("z"), "aspectmode": "cube",
                        "camera": {"eye": config["camera_eye"]}},
              "margin": {"l": 0, "r": 0, "t": 10, "b": 0}, "paper_bgcolor": "white", "hoverlabel": {"font": {"family": FONT}},
              "legend": {"orientation": "h", "y": 1.0, "x": 0.0, "font": {"size": 12}},
              "font": {"family": FONT, "color": INK}}
    return traces, layout


def write_interactive(traces: list, layout: dict, config: dict, path: Path) -> None:
    data, lay = json.dumps(traces), json.dumps(layout)
    cfg = json.dumps({"responsive": True, "displaylogo": False})
    path.with_suffix(".html").write_text(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Landmark papers in 3-D factor space</title>
<script src="{config['plotly_cdn']}"></script>
<style>html,body{{margin:0;height:100%;background:white}}#fig{{width:100%;height:100%}}</style></head>
<body><div id="fig"></div>
<script>Plotly.newPlot("fig", {data}, {lay}, {cfg});</script>
</body></html>
""")
    # Report fragment: shown, and the static image before it hidden, only once plotly has loaded.
    fid = f"{path.name}_interactive"
    (path.parent / f"{path.name}_embed.html").write_text(f"""<div id="{fid}" style="display:none;width:100%;height:620px;margin:24px 0 4px"></div>
<p id="{fid}_hint" style="display:none;color:#5f5e5a;font-size:13px;margin:0 0 8px">Drag to rotate, scroll to zoom, hover for values; click a legend entry to hide it.</p>
<script src="{config['plotly_cdn']}"></script>
<script>(function () {{
  if (!window.Plotly) return;
  var el = document.getElementById("{fid}"), img = el.previousElementSibling;
  if (img && img.querySelector("img")) img.style.display = "none";
  el.style.display = "block"; document.getElementById("{fid}_hint").style.display = "block";
  Plotly.newPlot(el, {data}, {lay}, {cfg});
}})();</script>
""")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config_path")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = load_config(args.config_path)
    validate_config(config)
    out = init_directory(config["output_dir"], overwrite=args.overwrite)
    shutil.copy(args.config_path, out / "config.yaml")

    land = pl.read_csv(config["landmark_scores_path"]).with_columns(pl.col("label").fill_null(""))   # unlabelled landmarks: ""
    if config.get("named_only"):   # many landmarks (full corpus): draw the named ones; the rest are in the grey context
        land = land.filter(pl.col("label") != "")
    notable = pl.read_parquet(config["notable_scores_path"])
    # Landmarks are drawn separately; drop them from the context cloud (match on rounded factor percentiles).
    key = lambda df, cols: df.with_columns(_k=pl.concat_str([pl.col(c).round(6).cast(pl.Utf8) for c in cols], separator="|"))
    lk = key(land, [config["axes"][a]["landmark_col"] for a in "xyz"])["_k"].to_list()
    notable = key(notable, [config["axes"][a]["notable_col"] for a in "xyz"]).filter(~pl.col("_k").is_in(lk)).drop("_k")

    base = figure_path(out, "landmarks_3d")
    static_figure(land, notable, config, base)
    traces, layout = plotly_spec(land, notable, config)
    write_interactive(traces, layout, config, base)

    summ = f"landmarks: {land.height}; context papers: {notable.height}\nfigures: {base}.{{png,pdf,html}}, {base}_embed.html\n"
    (out / "summary.txt").write_text(summ)
    print(summ + f"done -> {out}")


if __name__ == "__main__":
    main()
