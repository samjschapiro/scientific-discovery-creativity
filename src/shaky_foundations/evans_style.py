"""Shared Evans-lab house style for the paper's camera-ready figures (cf. Fang & Evans 2026, arXiv 2510.03240).

Gill Sans, large lowercase panel letters, a title over each panel, continuous lines without markers, saturated
red / gold / blue (+ green), thin grey baselines, open axes, outward ticks, no grid, frameless legends. Every
camera-ready figure is saved to data/shaky_foundations/figures/camera_ready/ as PDF + 600 dpi PNG.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.shaky_foundations.figures import figure_path

MM = 1 / 25.4
INK = "#0b0b0b"
GREY_LINE = "#9a9a9a"
GREY_TEXT = "#555555"
RED, GOLD, BLUE, GREEN = "#d62728", "#e8a317", "#1f3fbf", "#2e8b57"
DIM_COLORS = {"Impact": RED, "Surprise": GOLD, "Disruption": BLUE, "Convergence": GREEN}
DIM_ORDER = ["Disruption", "Surprise", "Impact", "Convergence"]
METRIC_LABELS = {  # short names for the fourteen metrics (names used in the paper's metrics table)
    "cd5": "CD index", "fang_g": "Standalone-citation share", "log_refs": "Reference count",
    "novel_pair_frac": "First-time topic pairs", "l_surprise": "Improbable topic mix",
    "l_emergence": "Closeness to emerging topics", "expert_coverage": "Expert coverage of topic pairs",
    "fang_f": "Lineage-citation share", "log_citers5": "5-year citations", "uzzi_novelty": "Atypical journal pairings",
    "delayed_recognition": "Delayed recognition", "size_H0": "Joins separate topic clusters",
    "size_H1": "Fills a hole in topic space", "context_surprise": "Improbable cited-journal mix"}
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


def save_camera_ready(fig, output_dir: str | Path, name: str) -> None:
    base = figure_path(output_dir, name, camera_ready=True)
    fig.savefig(base.with_suffix(".pdf"))
    fig.savefig(base.with_suffix(".png"), dpi=600)
    plt.close(fig)
    print(f"  {base}.{{pdf,png}}")
