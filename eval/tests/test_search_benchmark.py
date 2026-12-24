from dataclasses import replace

import pytest

from app.knowledge.graph import load_graph
from search_benchmark.benchmark import measure, summary, target_met
from search_benchmark.problems import load_settings, random_problems


def test_the_problems_are_the_same_on_every_run() -> None:
    graph = load_graph()
    settings = load_settings()
    first = random_problems(graph, settings)
    second = random_problems(graph, settings)
    assert len(first) == settings.problems == 50
    assert [(p.start, p.targets) for p in first] == [(p.start, p.targets) for p in second]


def test_no_problem_starts_solved() -> None:
    for problem in random_problems(load_graph(), load_settings()):
        assert problem.uncovered(problem.start) == list(problem.targets)


def test_the_first_problems_meet_the_target() -> None:
    settings = replace(load_settings(), problems=8)
    results = measure(
        random_problems(load_graph(), settings), brute_force_maximum=12, networkx_maximum=14
    )
    totals = summary(results)
    assert totals["problems"] == 8
    assert totals["brute_force_problems"] > 0
    assert target_met(totals)


@pytest.mark.parametrize("column", ["ucs_hours", "networkx_hours"])
def test_a_different_cost_misses_the_target(column: str) -> None:
    settings = replace(load_settings(), problems=3)
    results = measure(
        random_problems(load_graph(), settings), brute_force_maximum=0, networkx_maximum=16
    )
    results.loc[0, column] -= 1
    assert not target_met(summary(results))
