"""Camera-ready figure style for Nature-family journals, shared by the track's figure scripts.

Nature specifications: widths of 89 mm (single column), 120-136 mm (1.5 column) or 183 mm (double column);
height at most 170 mm; sans-serif type (Arial/Helvetica) at 5-7 pt; panel labels as bold lower-case letters
(8 pt); lines at least 0.25 pt; editable vector output (PDF with embedded TrueType fonts); RGB colour; no titles
inside the figure (the legend carries them).

Factor colours were checked with the dataviz palette validator (light surface, all pairs): every pair passes the
colour-vision-deficiency and normal-vision separation checks and has at least 3:1 contrast against white. Each
factor also has its own marker, so identity never rests on colour alone.
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

from src.shaky_foundations.figures import figure_path

MM = 1 / 25.4
SINGLE, ONE_HALF, DOUBLE, MAX_HEIGHT = 89 * MM, 120 * MM, 183 * MM, 170 * MM
INK, MUTED, GRID, CONTEXT = "#191919", "#666666", "#e6e5e1", "#c9c8c2"
FACTOR_COLORS = {"Selection": "#257de0", "Variation": "#d55e00", "Dispersal": "#00a888", "Consolidation": "#7a5195"}
FACTOR_MARKERS = {"Selection": "o", "Variation": "s", "Dispersal": "^", "Consolidation": "D"}
DIVERGING = ["#2a78d6", "#f0efec", "#d0453a"]
DASH = (0, (3, 2))   # reference lines at a meaningful zero or baseline


def apply() -> None:
    """Set matplotlib defaults for Nature figures (call once per script, before creating figures)."""
    matplotlib.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 6, "axes.labelsize": 6, "axes.titlesize": 6, "xtick.labelsize": 5.5, "ytick.labelsize": 5.5,
        "legend.fontsize": 6, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2, "ytick.major.size": 2, "xtick.major.pad": 1.5, "ytick.major.pad": 1.5,
        "axes.labelpad": 2, "lines.linewidth": 1.0, "lines.markersize": 2.5, "axes.spines.top": False,
        "axes.spines.right": False, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK,
        "ytick.color": INK, "text.color": INK, "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "figure.facecolor": "white", "savefig.facecolor": "white", "legend.frameon": False,
    })


def panel_label(ax, letter: str, dx_pt: float = 20, dy_pt: float = 4) -> None:
    """Bold lower-case panel letter at the top left of the axes, offset outward in points (clears the y label)."""
    ax.annotate(letter, xy=(0, 1), xycoords="axes fraction", xytext=(-dx_pt, dy_pt), textcoords="offset points",
                fontsize=8, fontweight="bold", va="bottom", ha="left", annotation_clip=False)


def decile_axis(ax, label: str = "Factor decile") -> None:
    """x axis for decile plots: deciles 1-10 at positions 1..10."""
    ax.set_xlim(0.5, 10.5)
    ax.set_xticks([1, 5, 10])
    ax.set_xlabel(label)


def factor_legend(fig, names, y: float = 1.0, ncol: int | None = None) -> None:
    """One-row legend of factor colours and markers across the top of the figure."""
    handles = [plt.Line2D([], [], color=FACTOR_COLORS[n], marker=FACTOR_MARKERS[n], lw=1.0, ms=3) for n in names]
    fig.legend(handles, names, loc="upper center", bbox_to_anchor=(0.5, y), ncol=ncol or len(names),
               handlelength=1.8, columnspacing=1.2, borderaxespad=0.2)


def save(fig, out: str | Path, name: str, png_dpi: int = 300) -> Path:
    """Vector PDF (for print) and PNG (for the HTML report) in the track figures folder."""
    b = figure_path(out, name)
    fig.savefig(b.with_suffix(".pdf"))
    fig.savefig(b.with_suffix(".png"), dpi=png_dpi)
    plt.close(fig)
    return b
