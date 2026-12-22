"""Figure style and location for the peer_review track.

Every figure goes in ONE folder, data/peer_review/figures/, prefixed with the run's output-dir name. Style follows
Nature specifications (89 / 120 / 183 mm widths, Arial 5.5-8 pt, vector PDF with embedded fonts) and uses the same
factor colours and markers as the shaky_foundations taxonomy report, so figures can sit side by side. (Tracks do not
import each other's code, hence the copy of the constants.)
"""

from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt

FIGURES_DIR = Path("data/peer_review/figures")
MM = 1 / 25.4
SINGLE, ONE_HALF, DOUBLE = 89 * MM, 120 * MM, 183 * MM
INK, MUTED, CONTEXT = "#191919", "#666666", "#c9c8c2"
FACTOR_COLORS = {"Selection": "#257de0", "Variation": "#d55e00", "Dispersal": "#00a888", "Consolidation": "#7a5195"}
FACTOR_MARKERS = {"Selection": "o", "Variation": "s", "Dispersal": "^", "Consolidation": "D"}
DASH = (0, (3, 2))


def figure_path(output_dir: str | Path, name: str) -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    return FIGURES_DIR / f"{Path(output_dir).name}_{name}"


def apply() -> None:
    matplotlib.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 6, "axes.labelsize": 6, "axes.titlesize": 6, "xtick.labelsize": 5.5, "ytick.labelsize": 5.5,
        "legend.fontsize": 6, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2, "ytick.major.size": 2, "axes.labelpad": 2, "lines.linewidth": 1.0,
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": INK, "axes.labelcolor": INK,
        "xtick.color": INK, "ytick.color": INK, "text.color": INK, "pdf.fonttype": 42, "ps.fonttype": 42,
        "figure.facecolor": "white", "savefig.facecolor": "white", "legend.frameon": False,
    })


def panel_label(ax, letter: str, dx_pt: float = 20, dy_pt: float = 4) -> None:
    ax.annotate(letter, xy=(0, 1), xycoords="axes fraction", xytext=(-dx_pt, dy_pt), textcoords="offset points",
                fontsize=8, fontweight="bold", va="bottom", ha="left", annotation_clip=False)


def save(fig, out: str | Path, name: str, png_dpi: int = 300) -> Path:
    b = figure_path(out, name)
    fig.savefig(b.with_suffix(".pdf"))
    fig.savefig(b.with_suffix(".png"), dpi=png_dpi)
    plt.close(fig)
    return b
