"""Every figure for this track goes in ONE folder: data/shaky_foundations/figures/.

Filenames are prefixed with the run's output-dir name so provenance stays visible, e.g.
figure_path("data/shaky_foundations/factors_v2", "factors.png")
    -> data/shaky_foundations/figures/factors_v2_factors.png
Never save figures inside a run's output directory.

Camera-ready figures in the Evans-lab house style go in one subfolder, data/shaky_foundations/figures/camera_ready/
(figure_path(..., camera_ready=True)), so the paper's figures are separate from exploratory ones.
"""

from pathlib import Path

FIGURES_DIR = Path("data/shaky_foundations/figures")


CAMERA_READY_DIR = FIGURES_DIR / "camera_ready"


def figure_path(output_dir: str | Path, name: str, camera_ready: bool = False) -> Path:
    d = CAMERA_READY_DIR if camera_ready else FIGURES_DIR
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{Path(output_dir).name}_{name}"
