import random

import pytest

from app.knowledge.graph import load_graph
from app.search.astar import plan_path, search
from app.search.problem import LearningProblem, problem_for
from tests.knowledge.cases import CASES, mention
from tests.search.test_astar import TOY, brute_force_cost, facts_for


def path_cost(problem: LearningProblem, path: list[str]) -> float:
    return sum(problem.cost(skill_id) for skill_id in path)


def random_problem(seed: int) -> LearningProblem:
    graph = load_graph()
    generator = random.Random(seed)
    ids = graph.ids()
    owned = generator.sample(ids, generator.randint(0, 5))
    targets = generator.sample(ids, generator.randint(1, 4))
    facts = facts_for([mention(skill_id) for skill_id in owned], [], graph)
    return problem_for(graph, list(facts.has), targets)


@pytest.mark.parametrize("seed", range(40))
def test_ucs_finds_the_brute_force_optimum_on_small_graphs(seed: int) -> None:
    generator = random.Random(seed)
    ids = TOY.ids()
    owned = generator.sample(ids, generator.randint(0, 2))
    targets = generator.sample(ids, generator.randint(1, 3))
    facts = facts_for([mention(skill_id) for skill_id in owned], [], TOY)
    problem = problem_for(TOY, list(facts.has), targets)
    outcome = search(problem, "ucs")
    assert path_cost(problem, outcome.path) == pytest.approx(brute_force_cost(problem))


@pytest.mark.parametrize("seed", range(40))
def test_astar_costs_the_same_as_ucs_with_no_more_nodes(seed: int) -> None:
    problem = random_problem(seed)
    astar = search(problem, "astar")
    ucs = search(problem, "ucs")
    assert path_cost(problem, astar.path) == pytest.approx(path_cost(problem, ucs.path))
    assert astar.nodes_expanded <= ucs.nodes_expanded


@pytest.mark.parametrize("seed", range(40))
def test_bfs_finds_the_fewest_steps_but_never_a_cheaper_path(seed: int) -> None:
    problem = random_problem(seed)
    bfs = search(problem, "bfs")
    astar = search(problem, "astar")
    assert len(bfs.path) <= len(astar.path)
    assert path_cost(problem, bfs.path) >= path_cost(problem, astar.path) - 1e-9


def test_bfs_can_cost_more_than_ucs() -> None:
    problem = problem_for(TOY, ["base"], ["c", "a"])
    assert path_cost(problem, search(problem, "bfs").path) == 7
    assert path_cost(problem, search(problem, "ucs").path) == 6


@pytest.mark.parametrize("algorithm", ["ucs", "bfs"])
def test_the_baselines_solve_the_junior_data_analyst_example(algorithm: str) -> None:
    case = CASES["junior-data-analyst"]
    facts = facts_for(case.cv, case.posting)
    suggestions = plan_path(facts, ["sql", "pandas", "tableau"], facts.graph, algorithm)
    assert suggestions.algorithm == algorithm
    assert suggestions.total_hours == 24
    assert suggestions.optimal == (algorithm == "ucs")
    assert suggestions.nodes_expanded > 3


@pytest.mark.parametrize("algorithm", ["ucs", "bfs"])
def test_the_baselines_also_stop_at_the_node_limit(algorithm: str) -> None:
    facts = facts_for([], [])
    suggestions = plan_path(facts, ["pandas"], facts.graph, algorithm, limit=0)
    assert suggestions.algorithm == "greedy"
    assert not suggestions.optimal
