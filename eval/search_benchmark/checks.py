import itertools
from collections.abc import Sequence

import networkx as nx

from app.knowledge.chaining import learnable_from
from app.search.problem import LearningProblem

GOAL = "goal"


def learnable_together(problem: LearningProblem, chosen: Sequence[str]) -> bool:
    state = problem.start
    waiting = list(chosen)
    while waiting:
        ready = [skill for skill in waiting if learnable_from(problem.graph, state, skill)]
        if not ready:
            return False
        for skill_id in ready:
            state = problem.result(state, skill_id)
        waiting = [skill for skill in waiting if skill not in ready]
    return problem.is_goal(state)


def brute_force_cost(problem: LearningProblem) -> float:
    candidates = [skill_id for skill_id in problem.action_order if skill_id not in problem.start]
    best = float("inf")
    for size in range(len(candidates) + 1):
        for chosen in itertools.combinations(candidates, size):
            cost = sum(problem.cost(skill_id) for skill_id in chosen)
            if cost < best and learnable_together(problem, chosen):
                best = cost
    return best


def networkx_cost(problem: LearningProblem) -> float:
    states = nx.DiGraph()
    states.add_node(problem.start)
    frontier = [problem.start]
    while frontier:
        state = frontier.pop()
        if problem.is_goal(state):
            states.add_edge(state, GOAL, weight=0)
            continue
        for skill_id in problem.actions(state):
            child = problem.result(state, skill_id)
            if child not in states:
                frontier.append(child)
            states.add_edge(state, child, weight=problem.cost(skill_id))
    return nx.dijkstra_path_length(states, problem.start, GOAL)
