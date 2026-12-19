from dataclasses import dataclass

from app.search.problem import State


@dataclass(frozen=True)
class Outcome:
    path: list[str]
    nodes_expanded: int


class NodeLimitReached(Exception):
    pass


def walk_back(parents: dict[State, tuple[State, str]], state: State) -> list[str]:
    path: list[str] = []
    while state in parents:
        state, skill_id = parents[state]
        path.append(skill_id)
    return path[::-1]
