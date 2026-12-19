from collections import deque

from app.search.outcome import NodeLimitReached, Outcome, walk_back
from app.search.problem import LearningProblem, State


def breadth_first(problem: LearningProblem, limit: int | None = None) -> Outcome:
    start = problem.start
    frontier = deque([start])
    reached = {start}
    parents: dict[State, tuple[State, str]] = {}
    expanded = 0
    while frontier:
        state = frontier.popleft()
        if problem.is_goal(state):
            return Outcome(path=walk_back(parents, state), nodes_expanded=expanded)
        if limit is not None and expanded >= limit:
            raise NodeLimitReached
        expanded += 1
        for skill_id in problem.actions(state):
            child = problem.result(state, skill_id)
            if child not in reached:
                reached.add(child)
                parents[child] = (state, skill_id)
                frontier.append(child)
    raise ValueError("no plan covers every target")
