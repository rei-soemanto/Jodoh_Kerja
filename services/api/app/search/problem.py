from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from functools import cached_property

from app.knowledge.chaining import covers, learnable_from
from app.knowledge.graph import SkillGraph

State = frozenset[str]


def closure(graph: SkillGraph, skill_id: str) -> frozenset[str]:
    found = {skill_id}
    frontier = [skill_id]
    while frontier:
        for implied in graph[frontier.pop()].implies:
            if implied not in found:
                found.add(implied)
                frontier.append(implied)
    return frozenset(found)


@dataclass(frozen=True)
class LearningProblem:
    graph: SkillGraph
    start: State
    targets: tuple[str, ...]

    @cached_property
    def gains(self) -> dict[str, frozenset[str]]:
        return {skill_id: closure(self.graph, skill_id) for skill_id in self.graph.ids()}

    @cached_property
    def reach(self) -> dict[str, frozenset[str]]:
        return {
            skill_id: frozenset(
                target
                for target in self.targets
                if covers(self.graph, gained, target) and target not in self.graph[skill_id].prereq
            )
            for skill_id, gained in self.gains.items()
        }

    @cached_property
    def coverers(self) -> dict[str, tuple[str, ...]]:
        return {
            target: tuple(skill_id for skill_id, reached in self.reach.items() if target in reached)
            for target in self.targets
        }

    @cached_property
    def relevant(self) -> frozenset[str]:
        needed = set(self.targets)
        while True:
            useful = {
                skill_id
                for skill_id, gained in self.gains.items()
                if any(covers(self.graph, gained, wanted) for wanted in needed)
            }
            grown = set(self.targets) | {
                prereq for skill_id in useful for prereq in self.graph[skill_id].prereq
            }
            if grown == needed:
                return frozenset(useful)
            needed = grown

    @cached_property
    def action_order(self) -> list[str]:
        rank = {target: index for index, target in enumerate(self.targets)}
        ids = self.graph.ids()
        return sorted(
            (skill_id for skill_id in ids if skill_id in self.relevant),
            key=lambda skill_id: (rank.get(skill_id, len(rank)), ids.index(skill_id)),
        )

    def uncovered(self, state: State) -> list[str]:
        return [target for target in self.targets if not covers(self.graph, state, target)]

    def is_goal(self, state: State) -> bool:
        return not self.uncovered(state)

    def cost(self, skill_id: str) -> float:
        return self.graph[skill_id].hours

    def actions(self, state: State) -> Iterator[str]:
        for skill_id in self.action_order:
            if skill_id not in state and learnable_from(self.graph, state, skill_id):
                yield skill_id

    def result(self, state: State, skill_id: str) -> State:
        return state | self.gains[skill_id]

    def heuristic(self, state: State) -> float:
        open_targets = self.uncovered(state)
        if not open_targets:
            return 0.0
        remaining = set(open_targets)
        total = 0.0
        for target in open_targets:
            total += min(
                self.cost(skill_id) / len(self.reach[skill_id] & remaining)
                for skill_id in self.coverers[target]
                if skill_id not in state
            )
        return total

    def newly_covered(self, before: State, after: State) -> list[str]:
        return [
            target
            for target in self.targets
            if covers(self.graph, after, target) and not covers(self.graph, before, target)
        ]


def problem_for(graph: SkillGraph, owned: Sequence[str], targets: Sequence[str]) -> LearningProblem:
    return LearningProblem(graph=graph, start=frozenset(owned), targets=tuple(targets))
