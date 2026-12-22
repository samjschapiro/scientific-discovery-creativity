"""3-D figure of award-winning papers on convergence, surprise and disruption (14-metric, five-dimension model).

Replaces the landmark 3-D figure: points are award-winning papers (CS best paper, CS test of time, Cozzarelli,
Nobel), coloured by award set, over a grey sample of all papers. Writes an Evans-style static figure to
camera_ready/ and, next to it, an interactive plotly page and a report fragment (<!-- embed: ... --> in the report)
whose hover shows each paper's title, award and four percentiles.

    uv run python src/shaky_foundations/scripts/award_3d.py configs/shaky_foundations/award_3d.yaml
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
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

from src.shaky_foundations.evans_style import (DIM_ORDER, GREY_TEXT, INK, MM, evans_style, save_camera_ready)
from src.shaky_foundations.figures import figure_path
from src.utils import init_directory, load_config

REQUIRED = ["output_dir", "award_papers_path", "background_path", "sets", "labels", "context_n", "view", "camera_eye",
            "plotly_cdn", "seed"]
CONTEXT = "#c9c8c2"
AX = {"x": "Convergence", "y": "Surprise", "z": "Disruption"}
AWARD = {"best_paper": "best paper", "test_of_time": "test of time", "cozzarelli": "Cozzarelli Prize", "nobel": "Nobel Prize"}


def load(config: dict) -> tuple[pl.DataFrame, pl.DataFrame]:
    aw = pl.read_parquet(config["award_papers_path"]).drop_nulls("Disruption").unique("wid", keep="first")
    aw = aw.with_columns(pl.concat_str(["set", "award_type"], separator="/").alias("key"),
                         pl.when(pl.col("set") == "cs").then(pl.concat_str([pl.col("venue"), pl.lit(" "),
                                                                            pl.col("award_type").replace(AWARD)]))
                         .otherwise(pl.col("award_type").replace(AWARD)).alias("award_label"))
    for tp in config.get("title_paths", []):   # titles for award sets whose source gives only ids (Nobel)
        t = pl.read_csv(tp, schema_overrides={"wid": pl.Int64}).rename({"title": "_t"})
        aw = aw.join(t, on="wid", how="left").with_columns(pl.coalesce("title", "_t").alias("title")).drop("_t")
    bg = pl.read_parquet(config["background_path"])
    bg = bg.sample(min(bg.height, config["context_n"]), seed=config["seed"])
    return aw, bg


def labelled(aw: pl.DataFrame, config: dict) -> list[dict]:
    rows = []
    for lab in config["labels"]:
        r = aw.filter(pl.col("title") == lab["title"])
        if r.is_empty():
            raise ValueError(f"FATAL: label not found: {lab['title']}")
        rows.append({**r.head(1).to_dicts()[0], "text": lab["text"], "offset": lab.get("offset", [0, 0, 0.08])})
    return rows


def static_figure(aw, bg, labs, config, out):
    evans_style(config.get("font", "Gill Sans"))
    fig = plt.figure(figsize=(120 * MM, 110 * MM))
    ax = fig.add_axes([-0.04, -0.06, 1.08, 1.06], projection="3d", computed_zorder=False)
    ax.scatter(bg[AX["x"]], bg[AX["y"]], bg[AX["z"]], s=0.6, c=CONTEXT, alpha=0.35, depthshade=False, lw=0)
    for s in config["sets"]:
        d = aw.filter(pl.col("key") == s["key"])
        ax.scatter(d[AX["x"]], d[AX["y"]], d[AX["z"]], s=s["size"], c=s["color"], edgecolors="white", linewidths=0.3,
                   depthshade=False, alpha=0.95)
    for r in labs:
        x, y, z = r[AX["x"]], r[AX["y"]], r[AX["z"]]
        dx, dy, dz = r["offset"]
        ax.plot([x, x + dx], [y, y + dy], [z, z + dz], color=INK, lw=0.4, zorder=9)
        ax.scatter([x], [y], [z], s=14, facecolor="none", edgecolors=INK, linewidths=0.6, zorder=9, depthshade=False)
        ax.text(x + dx, y + dy, z + dz, r["text"], fontsize=6, color=INK, ha="center", va="bottom", zorder=10,
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    for a, setter in [("x", ax.set_xlabel), ("y", ax.set_ylabel), ("z", ax.set_zlabel)]:
        setter(f"{AX[a]}, percentile", labelpad=-4)
    for lim in [ax.set_xlim, ax.set_ylim, ax.set_zlim]:
        lim(0, 1)
    ticks = [0, 0.5, 1]
    ax.set_xticks(ticks, ["0", "50", "100"])
    ax.set_yticks(ticks, ["0", "50", "100"])
    ax.set_zticks(ticks, ["0", "50", "100"])
    ax.tick_params(pad=-2, labelsize=6)
    for axis in [ax.xaxis, ax.yaxis, ax.zaxis]:
        axis.pane.set_facecolor("white")
        axis.pane.set_edgecolor("#d0d0d0")
        axis._axinfo["grid"]["color"] = "#ececec"
        axis._axinfo["grid"]["linewidth"] = 0.4
    ax.view_init(elev=config["view"]["elev"], azim=config["view"]["azim"])
    handles = [Line2D([], [], ls="none", marker="o", ms=4, mfc=s["color"], mec="white", mew=0.3, label=s["label"])
               for s in config["sets"]]
    handles.append(Line2D([], [], ls="none", marker="o", ms=3, mfc=CONTEXT, mec="none", label="all papers (sample)"))
    fig.legend(handles=handles, loc="upper center", ncol=5, frameon=False, fontsize=6, handletextpad=0.2,
               columnspacing=0.9, bbox_to_anchor=(0.5, 0.995))
    save_camera_ready(fig, out, "award_3d")


def plotly_spec(aw, bg, labs, config):
    r4 = lambda s: [round(float(v), 4) for v in s.to_list()]
    years = [bg["yr"].cast(pl.Int64).to_list()]
    traces = [{"type": "scatter3d", "mode": "markers", "name": "all papers (sample)", "hoverinfo": "skip",
               "x": r4(bg[AX["x"]]), "y": r4(bg[AX["y"]]), "z": r4(bg[AX["z"]]),
               "marker": {"size": 2.2, "color": CONTEXT, "opacity": 0.4}}]
    hover = ("<b>%{customdata[0]}</b><br>%{customdata[1]}, %{customdata[2]}<br>"
             "Disruption %{customdata[3]} · Surprise %{customdata[4]} · Impact %{customdata[5]} · "
             "Convergence %{customdata[6]}<extra></extra>")
    for s in config["sets"]:
        d = aw.filter(pl.col("key") == s["key"])
        cd = [[(t or "untitled")[:90] + ("…" if len(t or "") > 90 else ""), a, int(y),
               *[int(round(r[k] * 100)) for k in DIM_ORDER]]
              for t, a, y, r in zip(d["title"], d["award_label"], d["yr"], d.select(DIM_ORDER).iter_rows(named=True))]
        years.append(d["yr"].cast(pl.Int64).to_list())
        traces.append({"type": "scatter3d", "mode": "markers", "name": s["label"],
                       "x": r4(d[AX["x"]]), "y": r4(d[AX["y"]]), "z": r4(d[AX["z"]]), "customdata": cd,
                       "hovertemplate": hover,
                       "marker": {"size": s["size"] / 1.4 + 2, "color": s["color"], "line": {"color": "white", "width": 0.8}}})
    # labels as scene annotations: drawn over the points, with a white box and an arrow to the paper
    notes = [{"x": r[AX["x"]], "y": r[AX["y"]], "z": r[AX["z"]], "text": r["text"], "showarrow": True,
              "arrowhead": 0, "arrowwidth": 1.2, "arrowcolor": INK, "ax": 0, "ay": -int(r["offset"][2] * 450),
              "font": {"size": 21, "color": INK}, "bgcolor": "rgba(255,255,255,0.88)", "borderpad": 3}
             for r in labs]
    axis = lambda a: {"title": {"text": f"{AX[a]}, percentile", "font": {"size": 22}}, "range": [0, 1],
                      "tickvals": [0, 0.5, 1], "ticktext": ["0", "50", "100"], "gridcolor": "#e4e4e4",
                      "backgroundcolor": "white", "showbackground": True, "zeroline": False,
                      "tickfont": {"color": GREY_TEXT, "size": 17}}
    font = "'Gill Sans', 'Gill Sans MT', Calibri, sans-serif"
    layout = {"scene": {"xaxis": axis("x"), "yaxis": axis("y"), "zaxis": axis("z"), "aspectmode": "cube",
                        "camera": {"eye": config["camera_eye"], "center": {"x": 0, "y": 0, "z": -0.1}}, "annotations": notes},
              "margin": {"l": 0, "r": 0, "t": 0, "b": 0}, "paper_bgcolor": "white",
              "hoverlabel": {"font": {"family": font, "size": 17}, "align": "left"},
              "legend": {"orientation": "h", "y": 1.0, "x": 0.5, "xanchor": "center", "font": {"size": 19},
                         "itemsizing": "constant"},
              "font": {"family": font, "color": INK, "size": 17}}
    return traces, layout, years, [int(r["yr"]) for r in labs]


# Year filter: two sliders; each change redraws with only papers published in [from, to], keeping the camera.
FILTER_JS = """
function awardYearFilter(el, D, L, Y, A, cfg) {
  var lo = Math.min.apply(null, Y.map(function (y) { return Math.min.apply(null, y); }));
  var hi = Math.max.apply(null, Y.map(function (y) { return Math.max.apply(null, y); }));
  var box = document.createElement("div");
  box.style.cssText = "display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:10px 22px;" +
                      "font-size:16px;margin:28px 0 0 calc(50% - var(--xwide, 100%) / 2);width:var(--xwide, 100%);" +
                      "color:rgba(0,0,0,0.75)";
  box.innerHTML = '<span style="font-weight:600">Publication years</span>' +
    '<label>From <input type="range" min="' + lo + '" max="' + hi + '" value="' + lo + '" step="1" style="vertical-align:middle;width:180px"> <b class="v0">' + lo + '</b></label>' +
    '<label>To <input type="range" min="' + lo + '" max="' + hi + '" value="' + hi + '" step="1" style="vertical-align:middle;width:180px"> <b class="v1">' + hi + '</b></label>' +
    '<span class="n" style="color:rgba(0,0,0,0.5)"></span>' +
    '<button type="button" style="font:inherit;font-size:14px;padding:3px 10px;border:1px solid rgba(0,0,0,0.2);border-radius:4px;background:white;cursor:pointer">Reset</button>';
  el.parentNode.insertBefore(box, el);
  var r = box.querySelectorAll("input"), v0 = box.querySelector(".v0"), v1 = box.querySelector(".v1"),
      n = box.querySelector(".n"), total = 0;
  for (var i = 1; i < Y.length; i++) total += Y[i].length;
  function draw(arg) {
    var first = arg === true, a = +r[0].value, b = +r[1].value;
    if (a > b) { if (this === r[0]) { r[1].value = a; b = a; } else { r[0].value = b; a = b; } }
    v0.textContent = a; v1.textContent = b;
    var shown = 0;
    var traces = D.map(function (t, i) {
      var keep = []; Y[i].forEach(function (y, j) { if (y >= a && y <= b) keep.push(j); });
      if (i > 0) shown += keep.length;
      var c = Object.assign({}, t);
      ["x", "y", "z", "customdata"].forEach(function (k) { if (t[k]) c[k] = keep.map(function (j) { return t[k][j]; }); });
      return c;
    });
    var lay = JSON.parse(JSON.stringify(L));
    lay.scene.annotations = L.scene.annotations.filter(function (x, j) { return A[j] >= a && A[j] <= b; });
    if (!first && el.layout && el.layout.scene && el.layout.scene.camera) lay.scene.camera = el.layout.scene.camera;
    n.textContent = shown + " of " + total + " award papers";
    if (first) Plotly.newPlot(el, traces, lay, cfg); else Plotly.react(el, traces, lay, cfg);
  }
  r[0].addEventListener("input", draw); r[1].addEventListener("input", draw);
  box.querySelector("button").addEventListener("click", function () { r[0].value = lo; r[1].value = hi; draw.call(null, false); });
  draw.call(null, true);
}
"""


def write_interactive(traces, layout, years, ann_years, config, base: Path) -> None:
    data, lay, yrs, ay = json.dumps(traces), json.dumps(layout), json.dumps(years), json.dumps(ann_years)
    cfg = json.dumps({"responsive": True, "displaylogo": False})
    base.with_suffix(".html").write_text(f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Award-winning papers in 3-D</title>
<script src="{config['plotly_cdn']}"></script>
<style>html,body{{margin:0;height:100%;background:white;font-family:'Gill Sans',sans-serif}}body{{padding:0 16px}}#fig{{width:100%;height:calc(100% - 70px)}}</style></head>
<body><div id="fig"></div>
<script>{FILTER_JS}
awardYearFilter(document.getElementById("fig"), {data}, {lay}, {yrs}, {ay}, {cfg});</script>
</body></html>
""")
    fid = f"{base.name}_interactive"
    (base.parent / f"{base.name}_embed.html").write_text(f"""<div id="{fid}" style="display:none;width:100%;height:max(760px, 88vh);margin:24px 0 4px"></div>
<p id="{fid}_hint" style="display:none;color:#5f5e5a;font-size:15px;margin:0 0 8px">Drag to rotate, scroll to zoom, hover over a point for the paper and its scores; click a legend entry to hide it; use the sliders to choose publication years.</p>
<script src="{config['plotly_cdn']}"></script>
<script>{FILTER_JS}
(function () {{
  if (!window.Plotly) return;
  var el = document.getElementById("{fid}"), img = el.previousElementSibling;
  if (img && img.querySelector("img")) img.style.display = "none";
  el.style.display = "block"; document.getElementById("{fid}_hint").style.display = "block";
  awardYearFilter(el, {data}, {lay}, {yrs}, {ay}, {cfg});
}})();</script>
""")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("config")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config)
    for key in REQUIRED:
        if key not in config:
            raise ValueError(f"FATAL: '{key}' is required in config")
    for k in ["award_papers_path", "background_path"]:
        if not Path(config[k]).exists():
            raise FileNotFoundError(f"FATAL: {config[k]} missing")
    out = Path(config["output_dir"])
    init_directory(out, overwrite=args.overwrite)
    shutil.copy(args.config, out / "config.yaml")
    aw, bg = load(config)
    labs = labelled(aw, config)
    print(aw.group_by("key").len().sort("key").rows(), f"context {bg.height}")
    static_figure(aw, bg, labs, config, out)
    traces, layout, years, ann_years = plotly_spec(aw, bg, labs, config)
    base = figure_path(out, "award_3d", camera_ready=True)
    write_interactive(traces, layout, years, ann_years, config, base)
    print(f"  {base}.html, {base.name}_embed.html")
    print(f"done -> {out}")


if __name__ == "__main__":
    main()
