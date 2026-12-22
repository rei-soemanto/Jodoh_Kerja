from pathlib import Path

import pandas as pd
from matplotlib.axes import Axes

from charts import INK, SERIES, label_axes, new_chart, save

BAR_WIDTH = 0.16
GAP = 0.02


def label_bars(axes: Axes, bars: object) -> None:
    axes.bar_label(bars, fmt="%.2f", color=INK, fontsize=10, padding=3)


def draw_extraction(scores: pd.DataFrame, path: Path) -> None:
    with_nerskill = scores["data"].str.startswith("NERSkill").any()
    figure, axes = new_chart(
        "Skill extraction: keyword baseline and Jodoh Kerja",
        "F1 on the labelled postings (skill IDs) and on NERSkill.Id (text spans)"
        if with_nerskill
        else "F1 on the labelled postings (skill IDs)",
    )
    groups = list(dict.fromkeys(zip(scores["data"], scores["compared"], strict=True)))
    names = (("baseline", "Keyword baseline"), ("jodoh-kerja", "Jodoh Kerja"))
    for position, (method, name) in enumerate(names):
        rows = scores[scores["method"] == method]
        shift = (position - 0.5) * (BAR_WIDTH + GAP)
        bars = axes.bar(
            [index + shift for index in range(len(groups))],
            rows["f1"],
            width=BAR_WIDTH,
            color=SERIES[position],
            label=name,
        )
        label_bars(axes, bars)
    axes.set_xticks(range(len(groups)), [f"{data}\n{compared}" for data, compared in groups])
    axes.set_xlim(-0.6, len(groups) - 0.4)
    axes.set_ylim(0, 1.18)
    axes.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1])
    label_axes(axes, "", "F1")
    axes.legend(frameon=False, labelcolor=INK, loc="upper right", ncols=2)
    figure.subplots_adjust(left=0.08, right=0.98, top=0.83, bottom=0.14)
    save(figure, path)


def draw_ocr(rows: pd.DataFrame, path: Path) -> None:
    rows = rows[rows["gold"] != ""]
    figure, axes = new_chart(
        "Reading a posting as text and as an image",
        "F1 for each Indonesian posting with a labelled skill; the gap is what OCR cost",
    )
    postings = list(dict.fromkeys(rows["posting"]))
    text = rows[rows["method"] == "text"]["f1"].to_list()
    image = rows[rows["method"] == "image"]["f1"].to_list()
    places = range(len(postings))
    axes.vlines(places, image, text, color="#b5b5b5", linewidth=2)
    axes.plot(places, text, "o", markersize=12, color=SERIES[0], label="Text")
    axes.plot(places, image, "D", markersize=7, color=SERIES[1], label="Image")
    axes.set_xticks(places, postings)
    axes.set_ylim(-0.05, 1.18)
    axes.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1])
    label_axes(axes, "Posting", "F1")
    axes.legend(frameon=False, labelcolor=INK, loc="upper right", ncols=2)
    figure.subplots_adjust(left=0.08, right=0.98, top=0.83, bottom=0.13)
    save(figure, path)
