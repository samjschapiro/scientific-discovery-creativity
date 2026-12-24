"""Shared Evans-lab house style for the paper's camera-ready figures (cf. Fang & Evans 2026, arXiv 2510.03240).

Gill Sans, large lowercase panel letters, a title over each panel, continuous lines without markers, saturated
red / gold / blue (+ green), thin grey baselines, open axes, outward ticks, no grid, frameless legends. Every
camera-ready figure is saved to data/big_four/figures/camera_ready/ as PDF + 600 dpi PNG.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.big_four.figures import figure_path

MM = 1 / 25.4
INK = "#0b0b0b"
GREY_LINE = "#9a9a9a"
GREY_TEXT = "#555555"
RED, GOLD, BLUE, GREEN = "#d62728", "#e8a317", "#1f3fbf", "#2e8b57"
DIM_COLORS = {"Impact": RED, "Surprise": GOLD, "Disruption": BLUE, "Convergence": GREEN}
DIM_ORDER = ["Disruption", "Surprise", "Impact", "Convergence"]
# Display names. The factor loading on the CD index and generalization share is stored as "Disruption" in the data
# and named Portability in the paper (2026-12-24): how far a paper is used in contexts beyond the one it was written
# in. relabel() applies this to every piece of text when a camera-ready figure is saved.
DISPLAY_NAMES = {"Disruption": "Portability", "disruption": "portability", "DISRUPTION": "PORTABILITY",
                 "Disruptive": "Portable", "disruptive": "portable"}


def display_name(name: str) -> str:
    return DISPLAY_NAMES.get(name, name)


def _swap(s: str) -> str:
    for k, v in DISPLAY_NAMES.items():
        s = s.replace(k, v)
    return s


def relabel(fig) -> None:
    """Replace stored factor names with their display names in every text object of the figure, including tick
    labels (which are redrawn from the axis formatter, so fixed formatters are rewritten too)."""
    from matplotlib.ticker import FuncFormatter
    for t in fig.findobj(lambda o: hasattr(o, "get_text") and hasattr(o, "set_text")):
        s = t.get_text()
        if isinstance(s, str) and any(k in s for k in DISPLAY_NAMES):
            t.set_text(_swap(s))
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            fmt = axis.get_major_formatter()
            labels = [str(x) for x in fmt.format_ticks(axis.get_majorticklocs())]
            if any(k in lab for lab in labels for k in DISPLAY_NAMES):
                axis.set_major_formatter(FuncFormatter(lambda x, pos, f=fmt: _swap(f(x, pos))))
METRIC_LABELS = {  # the fourteen metrics under their published names
    "cd5": "CD index", "fang_g": "Generalization share", "log_refs": "Reference count",
    "novel_pair_frac": "New concept pairs", "l_surprise": "Content surprise", "l_emergence": "Emergence",
    "expert_coverage": "Human-aware accessibility", "fang_f": "Foundation share", "log_citers5": "5-year citations",
    "uzzi_novelty": "Atypical combinations", "delayed_recognition": "Sleeping beauty coefficient",
    "size_H0": "Gap closing", "size_H1": "Loop closing", "context_surprise": "Context surprise"}
FIELD_LABELS = {
    "art": "Art", "biology": "Biology", "business": "Business", "chemistry": "Chemistry",
    "computer_science": "Computer science", "economics": "Economics", "engineering": "Engineering",
    "environmental_science": "Environmental sci.", "geography": "Geography", "geology": "Geology",
    "history": "History", "materials_science": "Materials sci.", "mathematics": "Mathematics", "medicine": "Medicine",
    "philosophy": "Philosophy", "physics": "Physics", "political_science": "Political sci.", "psychology": "Psychology",
    "sociology": "Sociology"}


def evans_style(font: str = "Gill Sans") -> None:
    plt.rcParams.update({
        "font.family": font, "font.size": 7, "axes.labelsize": 7.5, "axes.titlesize": 8.5, "xtick.labelsize": 6.5,
        "ytick.labelsize": 6.5, "legend.fontsize": 6.2, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
        "ytick.major.width": 0.6, "xtick.major.size": 2.5, "ytick.major.size": 2.5, "xtick.direction": "out",
        "ytick.direction": "out", "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
        "pdf.fonttype": 42, "ps.fonttype": 42, "savefig.facecolor": "white", "figure.facecolor": "white",
        "legend.frameon": False})


def panel_letter(fig_or_ax, x: float, y: float, letter: str, transform=None) -> None:
    """Large lowercase panel letter; (x, y) in figure coordinates unless a transform is given."""
    tr = transform if transform is not None else fig_or_ax.transFigure
    fig_or_ax.text(x, y, letter, transform=tr, fontsize=14, va="top", ha="left")


def scale_fonts(fig, k: float) -> None:
    """Multiply the size of every piece of text in the figure (titles, labels, ticks, legends, annotations) by k."""
    for t in fig.findobj(lambda o: hasattr(o, "get_fontsize") and hasattr(o, "set_fontsize")):
        t.set_fontsize(t.get_fontsize() * k)


def save_camera_ready(fig, output_dir: str | Path, name: str, font_scale: float = 1.0,
                      paper_figure: str | None = None) -> None:
    """paper_figure (e.g. "fig1") names the file by its place in the paper (fig1_<name>) instead of by run name."""
    relabel(fig)
    if font_scale != 1.0:
        scale_fonts(fig, font_scale)
    base = figure_path(paper_figure or output_dir, name, camera_ready=True)
    fig.savefig(base.with_suffix(".pdf"))
    fig.savefig(base.with_suffix(".png"), dpi=600)
    plt.close(fig)
    print(f"  {base}.{{pdf,png}}")
