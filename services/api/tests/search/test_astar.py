import itertools
import random

import pytest

from app.knowledge.facts import FactBase, build_facts, forward_chain
from app.knowledge.graph import SkillGraph, graph_from, load_graph
from app.normalise.normalise import UNKNOWN, SkillMention
from app.perception.results import Phrase
from app.search.astar import plan_path, suggest
from app.search.problem import LearningProblem, problem_for
from tests.knowledge.cases import CASES, mention


def facts_for(
    cv: list[SkillMention], posting: list[SkillMention], graph: SkillGraph | None = None
) -> FactBase:
    return forward_chain(build_facts(cv, posting, graph or load_graph(), 0.7))


def skill(
    skill_id: str,
    hours: float,
    implies: tuple[str, ...] = (),
    equivalent: tuple[str, ...] = (),
    prereq: tuple[str, ...] = (),
) -> dict:
    return {
        "id": skill_id,
        "name": skill_id.title(),
        "hours": hours,
        "implies": list(implies),
        "equivalent": list(equivalent),
        "prereq": list(prereq),
    }


TOY = graph_from(
    {
        "skills": [
            skill("base", 5),
            skill("a", 4, prereq=("base",)),
            skill("b", 6),
            skill("c", 3),
            skill("combo", 8, implies=("a", "b"), prereq=("base",)),
            skill("alt-c", 2, equivalent=("c",)),
            skill("deep", 7, implies=("c",), prereq=("a",)),
        ]
    }
)


def brute_force_cost(problem: LearningProblem) -> float:
    ids = problem.graph.ids()
    best = float("inf")
    for size in range(len(ids) + 1):
        for chosen in itertools.combinations(ids, size):
            state = problem.start
            left = [skill_id for skill_id in chosen if skill_id not in state]
            progress = True
            while left and progress:
                progress = False
                for skill_id in list(left):
                    if any(
                        prereq not in state
                        and not any(sub in state for sub in problem.graph.substitutes(prereq))
                        for prereq in problem.graph[skill_id].prereq
                    ):
                        continue
                    state = problem.result(state, skill_id)
                    left.remove(skill_id)
                    progress = True
            if not left and problem.is_goal(state):
                best = min(best, sum(problem.cost(skill_id) for skill_id in chosen))
    return best


def test_the_junior_data_analyst_example() -> None:
    case = CASES["junior-data-analyst"]
    suggestions = suggest(facts_for(case.cv, case.posting))
    assert [entry.skill_id for entry in suggestions.steps] == ["sql", "pandas", "tableau"]
    assert suggestions.total_hours == 24
    assert suggestions.nodes_expanded == 3
    assert suggestions.algorithm == "astar"
    assert suggestions.optimal
    pandas = suggestions.steps[1]
    assert pandas.covers == ["pandas"]
    assert not pandas.uncertain
    assert [entry.rule for entry in pandas.trace] == ["R5", "R2"]
    assert pandas.trace[0].step == "covered(user, python) → learnable(user, pandas)"


def test_an_uncertain_skill_is_suggested_and_marked() -> None:
    case = CASES["junior-backend-docker"]
    suggestions = suggest(facts_for(case.cv, case.posting))
    assert [entry.skill_id for entry in suggestions.steps] == ["docker"]
    assert suggestions.steps[0].uncertain
    assert suggestions.steps[0].covers == ["docker"]


def test_nothing_to_learn_gives_an_empty_plan() -> None:
    case = CASES["backend-developer"]
    suggestions = suggest(facts_for(case.cv, case.posting))
    assert suggestions.steps == []
    assert suggestions.total_hours == 0
    assert suggestions.nodes_expanded == 0
    assert suggestions.optimal


def test_unknown_and_preferred_requirements_are_left_out() -> None:
    posting = [
        mention("python"),
        mention(UNKNOWN, text="Grafana"),
        mention("docker", must_have=False),
    ]
    assert suggest(facts_for([mention("python")], posting)).steps == []


def test_a_prerequisite_is_learned_first_and_counted() -> None:
    suggestions = suggest(facts_for([mention("excel")], [mention("pandas")]))
    assert [entry.skill_id for entry in suggestions.steps] == ["python", "pandas"]
    assert suggestions.total_hours == 66
    assert suggestions.steps[0].covers == []
    assert not suggestions.steps[0].uncertain


def test_an_uncertain_skill_does_not_count_as_a_prerequisite() -> None:
    suggestions = suggest(facts_for([mention("python", 0.5)], [mention("pandas")]))
    assert [entry.skill_id for entry in suggestions.steps] == ["python", "pandas"]


def test_one_skill_can_cover_several_requirements() -> None:
    facts = facts_for([mention("base")], [], TOY)
    suggestions = plan_path(facts, ["a", "b"], TOY)
    assert [entry.skill_id for entry in suggestions.steps] == ["combo"]
    assert suggestions.steps[0].covers == ["a", "b"]
    assert [entry.rule for entry in suggestions.steps[0].trace] == ["R5", "R1", "R2", "R1", "R2"]


def test_a_cheaper_equivalent_skill_is_chosen() -> None:
    suggestions = plan_path(facts_for([], [], TOY), ["c"], TOY)
    assert [entry.skill_id for entry in suggestions.steps] == ["alt-c"]
    assert suggestions.steps[0].trace[-1].step == (
        "has(user, alt-c) ∧ equivalent(alt-c, c) → covered(user, c)"
    )


def test_the_node_limit_falls_back_to_greedy_search() -> None:
    case = CASES["junior-data-analyst"]
    suggestions = suggest(facts_for(case.cv, case.posting), limit=0)
    assert suggestions.algorithm == "greedy"
    assert not suggestions.optimal
    assert {entry.skill_id for entry in suggestions.steps} >= {"sql", "pandas", "tableau"}


def test_a_tool_mentioned_by_name_only_never_becomes_a_target() -> None:
    names = [Phrase("Grafana", "tool", 0.6, "cv")]
    asked = [mention(UNKNOWN, text="Grafana"), mention("sql")]
    facts = forward_chain(build_facts([], asked, load_graph(), 0.7, names=names))
    assert [entry.skill_id for entry in suggest(facts).steps] == ["sql"]


def test_a_target_outside_the_graph_is_rejected() -> None:
    with pytest.raises(ValueError):
        plan_path(facts_for([], []), ["grafana"], load_graph())


@pytest.mark.parametrize("seed", range(40))
def test_astar_finds_the_brute_force_optimum_on_small_graphs(seed: int) -> None:
    generator = random.Random(seed)
    ids = TOY.ids()
    owned = generator.sample(ids, generator.randint(0, 2))
    targets = generator.sample(ids, generator.randint(1, 3))
    facts = facts_for([mention(skill_id) for skill_id in owned], [], TOY)
    problem = problem_for(TOY, list(facts.has), targets)
    suggestions = plan_path(facts, targets, TOY)
    assert suggestions.total_hours == pytest.approx(brute_force_cost(problem))
    assert problem.heuristic(problem.start) <= suggestions.total_hours + 1e-9


@pytest.mark.parametrize("seed", range(40))
def test_the_heuristic_is_consistent_on_the_skill_graph(seed: int) -> None:
    graph = load_graph()
    generator = random.Random(seed)
    ids = graph.ids()
    owned = generator.sample(ids, generator.randint(0, 6))
    targets = generator.sample(ids, generator.randint(1, 5))
    facts = facts_for([mention(skill_id) for skill_id in owned], [], graph)
    problem = problem_for(graph, list(facts.has), targets)
    state = problem.start
    for _ in range(6):
        actions = list(problem.actions(state))
        if not actions or problem.is_goal(state):
            break
        for skill_id in actions:
            child = problem.result(state, skill_id)
            assert (
                problem.heuristic(state) <= problem.cost(skill_id) + problem.heuristic(child) + 1e-9
            )
        state = problem.result(state, generator.choice(actions))
    suggestions = plan_path(facts, targets, graph)
    assert problem.heuristic(problem.start) <= suggestions.total_hours + 1e-9
    assert suggestions.total_hours == sum(entry.hours for entry in suggestions.steps)
