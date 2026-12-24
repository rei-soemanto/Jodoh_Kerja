import heapq
import itertools
import json
from collections.abc import Callable, Sequence
from functools import cache
from pathlib import Path

from app.knowledge.chaining import explain, learnable_from, step
from app.knowledge.facts import USER, FactBase
from app.knowledge.graph import SkillGraph
from app.schemas import Algorithm, LearningSuggestions, PathStep, TraceStep
from app.search.breadth import breadth_first
from app.search.outcome import NodeLimitReached, Outcome, walk_back
from app.search.problem import LearningProblem, State, problem_for

CONFIG_FILE = Path(__file__).resolve().parents[4] / "shared" / "config.json"

Priority = Callable[[LearningProblem, float, State], float]
PRIORITIES: dict[Algorithm, Priority] = {
    "astar": lambda problem, cost, state: cost + problem.heuristic(state),
    "greedy": lambda problem, cost, state: problem.heuristic(state),
    "ucs": lambda problem, cost, state: cost,
}
OPTIMAL: frozenset[Algorithm] = frozenset({"astar", "ucs"})


@cache
def node_limit() -> int:
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))["searchNodeLimit"]


def best_first(problem: LearningProblem, priority: Priority, limit: int | None) -> Outcome:
    counter = itertools.count()
    start = problem.start
    frontier: list[tuple[float, int, int, State]] = [
        (priority(problem, 0.0, start), 0, next(counter), start)
    ]
    best_cost = {start: 0.0}
    parents: dict[State, tuple[State, str]] = {}
    closed: set[State] = set()
    expanded = 0
    while frontier:
        _, negative_depth, _, state = heapq.heappop(frontier)
        if state in closed:
            continue
        if problem.is_goal(state):
            return Outcome(path=walk_back(parents, state), nodes_expanded=expanded)
        if limit is not None and expanded >= limit:
            raise NodeLimitReached
        closed.add(state)
        expanded += 1
        for skill_id in problem.actions(state):
            child = problem.result(state, skill_id)
            if child in closed:
                continue
            cost = best_cost[state] + problem.cost(skill_id)
            if cost >= best_cost.get(child, float("inf")):
                continue
            best_cost[child] = cost
            parents[child] = (state, skill_id)
            heapq.heappush(
                frontier,
                (
                    priority(problem, cost, child),
                    negative_depth - 1,
                    next(counter),
                    child,
                ),
            )
    raise ValueError("no plan covers every target")


def search(problem: LearningProblem, algorithm: Algorithm, limit: int | None = None) -> Outcome:
    if algorithm == "bfs":
        return breadth_first(problem, limit)
    return best_first(problem, PRIORITIES[algorithm], limit)


def learnable_step(graph: SkillGraph, skill_id: str) -> TraceStep:
    prereqs = graph[skill_id].prereq
    if not prereqs:
        return step(f"¬∃p prereq(p, {skill_id}) → learnable({USER}, {skill_id})", "R5")
    premises = " ∧ ".join(f"covered({USER}, {prereq})" for prereq in prereqs)
    return step(f"{premises} → learnable({USER}, {skill_id})", "R5")


def cover_steps(graph: SkillGraph, learned: str, target: str) -> list[TraceStep]:
    if target == learned:
        return [step(f"has({USER}, {target}) → covered({USER}, {target})", "R2")]
    chain = implication_chain(graph, learned, target)
    if chain is not None:
        steps = [
            step(
                f"has({USER}, {source}) ∧ implies({source}, {implied}) → has({USER}, {implied})",
                "R1",
            )
            for source, implied in zip(chain, chain[1:], strict=False)
        ]
        return [*steps, step(f"has({USER}, {target}) → covered({USER}, {target})", "R2")]
    for source in graph.substitutes(target):
        chain = implication_chain(graph, learned, source)
        if chain is not None:
            steps = [
                step(
                    f"has({USER}, {a}) ∧ implies({a}, {b}) → has({USER}, {b})",
                    "R1",
                )
                for a, b in zip(chain, chain[1:], strict=False)
            ]
            closing = step(
                f"has({USER}, {source}) ∧ equivalent({source}, {target})"
                f" → covered({USER}, {target})",
                "R2",
            )
            return [*steps, closing]
    return []


def implication_chain(graph: SkillGraph, start: str, goal: str) -> list[str] | None:
    if start == goal:
        return [start]
    for implied in graph[start].implies:
        rest = implication_chain(graph, implied, goal)
        if rest is not None:
            return [start, *rest]
    return None


def suggestions_from(
    problem: LearningProblem,
    outcome: Outcome,
    algorithm: Algorithm,
    optimal: bool,
    uncertain_targets: frozenset[str],
) -> LearningSuggestions:
    steps: list[PathStep] = []
    state = problem.start
    for skill_id in outcome.path:
        after = problem.result(state, skill_id)
        covered = problem.newly_covered(state, after)
        trace = [learnable_step(problem.graph, skill_id)]
        for target in covered:
            trace.extend(cover_steps(problem.graph, skill_id, target))
        steps.append(
            PathStep(
                skill_id=skill_id,
                name=problem.graph.name(skill_id),
                hours=problem.cost(skill_id),
                covers=covered,
                uncertain=bool(covered) and all(target in uncertain_targets for target in covered),
                trace=trace,
            )
        )
        state = after
    return LearningSuggestions(
        steps=steps,
        total_hours=sum(entry.hours for entry in steps),
        algorithm=algorithm,
        nodes_expanded=outcome.nodes_expanded,
        optimal=optimal,
    )


def plan_path(
    facts: FactBase,
    targets: Sequence[str],
    graph: SkillGraph,
    algorithm: Algorithm = "astar",
    uncertain_targets: frozenset[str] = frozenset(),
    limit: int | None = None,
) -> LearningSuggestions:
    problem = problem_for(graph, list(facts.has), targets)
    for target in targets:
        if target not in graph or not learnable_from(graph, graph.ids(), target):
            raise ValueError(f"{target} cannot be learned")
    cap = node_limit() if limit is None else limit
    try:
        outcome = search(problem, algorithm, cap)
        return suggestions_from(
            problem, outcome, algorithm, algorithm in OPTIMAL, uncertain_targets
        )
    except NodeLimitReached:
        outcome = search(problem, "greedy")
        return suggestions_from(problem, outcome, "greedy", False, uncertain_targets)


def suggest(facts: FactBase, limit: int | None = None) -> LearningSuggestions:
    results = explain(facts)
    targets = [
        result.id
        for result in results
        if result.must_have
        and result.status in {"missing", "uncertain"}
        and result.id in facts.graph
    ]
    uncertain = frozenset(
        result.id
        for result in results
        if result.must_have and result.status == "uncertain" and result.id in facts.graph
    )
    return plan_path(facts, targets, facts.graph, uncertain_targets=uncertain, limit=limit)
