from collections.abc import Sequence
from pathlib import Path

import pandas as pd
from matplotlib.ticker import FuncFormatter, NullLocator

from app.schemas import Algorithm
from app.search.astar import search
from app.search.problem import LearningProblem
from charts import INK, SERIES, SURFACE, label_axes, new_chart, save
from search_benchmark.checks import brute_force_cost, networkx_cost

ALGORITHMS: dict[Algorithm, str] = {"astar": "A*", "ucs": "UCS", "bfs": "BFS"}
TOLERANCE = 1e-9


def measure(
    problems: Sequence[LearningProblem], brute_force_maximum: int, networkx_maximum: int
) -> pd.DataFrame:
    rows = []
    for number, problem in enumerate(problems, start=1):
        row: dict[str, object] = {
            "problem": number,
            "owned": " ".join(sorted(problem.start)),
            "targets": " ".join(problem.targets),
        }
        for algorithm in ALGORITHMS:
            outcome = search(problem, algorithm)
            row[f"{algorithm}_hours"] = sum(problem.cost(skill) for skill in outcome.path)
            row[f"{algorithm}_nodes"] = outcome.nodes_expanded
        size = len(problem.relevant - problem.start)
        row["networkx_hours"] = networkx_cost(problem) if size <= networkx_maximum else None
        row["brute_force_hours"] = (
            brute_force_cost(problem) if size <= brute_force_maximum else None
        )
        rows.append(row)
    return pd.DataFrame(rows)


def same(left: pd.Series, right: pd.Series) -> pd.Series:
    return (left - right).abs() <= TOLERANCE


def summary(results: pd.DataFrame) -> dict[str, float]:
    checked = results[results["brute_force_hours"].notna()]
    in_library = results[results["networkx_hours"].notna()]
    return {
        "problems": len(results),
        "astar_equals_ucs": int(same(results["astar_hours"], results["ucs_hours"]).sum()),
        "networkx_problems": len(in_library),
        "astar_equals_networkx": int(
            same(in_library["astar_hours"], in_library["networkx_hours"]).sum()
        ),
        "brute_force_problems": len(checked),
        "astar_equals_brute_force": int(
            same(checked["astar_hours"], checked["brute_force_hours"]).sum()
        ),
        "bfs_costs_more": int((results["bfs_hours"] > results["ucs_hours"] + TOLERANCE).sum()),
        "astar_fewer_nodes_than_ucs": int((results["astar_nodes"] < results["ucs_nodes"]).sum()),
        "astar_more_nodes_than_ucs": int((results["astar_nodes"] > results["ucs_nodes"]).sum()),
        **{
            f"{algorithm}_{name}_nodes": float(value)
            for algorithm in ALGORITHMS
            for name, value in (
                ("median", results[f"{algorithm}_nodes"].median()),
                ("total", results[f"{algorithm}_nodes"].sum()),
            )
        },
    }


def target_met(totals: dict[str, float]) -> bool:
    return (
        totals["astar_equals_ucs"] == totals["problems"]
        and totals["astar_equals_networkx"] == totals["networkx_problems"]
        and totals["astar_equals_brute_force"] == totals["brute_force_problems"]
        and totals["astar_more_nodes_than_ucs"] == 0
        and totals["astar_total_nodes"] < totals["ucs_total_nodes"]
    )


def draw(results: pd.DataFrame, path: Path) -> None:
    ordered = results.sort_values(["ucs_nodes", "bfs_nodes", "astar_nodes"])
    positions = range(1, len(ordered) + 1)
    figure, axes = new_chart(
        "Search effort of A*, UCS and BFS",
        f"Nodes expanded on {len(ordered)} random learning problems, sorted by UCS, log scale",
    )
    for colour, (algorithm, name) in zip(SERIES, ALGORITHMS.items(), strict=True):
        axes.plot(
            positions,
            ordered[f"{algorithm}_nodes"],
            color=colour,
            linewidth=2,
            marker="o",
            markersize=6,
            markeredgecolor=SURFACE,
            markeredgewidth=1,
            label=name,
        )
    axes.set_yscale("log")
    axes.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:,.0f}"))
    axes.yaxis.set_minor_locator(NullLocator())
    axes.set_xlim(0, len(ordered) + 1)
    label_axes(axes, "Problem", "Nodes expanded")
    axes.legend(frameon=False, labelcolor=INK, loc="upper left")
    figure.subplots_adjust(left=0.09, right=0.98, top=0.83, bottom=0.12)
    save(figure, path)
