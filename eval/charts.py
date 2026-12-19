from pathlib import Path

import matplotlib
from matplotlib.axes import Axes
from matplotlib.figure import Figure

matplotlib.use("Agg")

from matplotlib import pyplot as plt  # noqa: E402

SURFACE = "#ffffff"
INK = "#191919"
INK_SOFT = "#666666"
GRID = "#e6e6e6"
SERIES = ("#257de0", "#f47230", "#00b894")


def new_chart(title: str, subtitle: str, width: float = 9.0, height: float = 5.0) -> tuple:
    figure, axes = plt.subplots(figsize=(width, height), facecolor=SURFACE)
    axes.set_facecolor(SURFACE)
    for side in ("top", "right", "left"):
        axes.spines[side].set_visible(False)
    axes.spines["bottom"].set_color(GRID)
    axes.tick_params(colors=INK_SOFT, length=0, labelsize=10)
    axes.grid(axis="y", color=GRID, linewidth=1)
    axes.set_axisbelow(True)
    figure.text(0.02, 0.965, title, color=INK, fontsize=14, fontweight="bold", va="top")
    figure.text(0.02, 0.905, subtitle, color=INK_SOFT, fontsize=10, va="top")
    return figure, axes


def label_axes(axes: Axes, x: str, y: str) -> None:
    axes.set_xlabel(x, color=INK_SOFT, fontsize=10)
    axes.set_ylabel(y, color=INK_SOFT, fontsize=10)


def save(figure: Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, dpi=160, facecolor=SURFACE, metadata={"Software": None})
    plt.close(figure)
