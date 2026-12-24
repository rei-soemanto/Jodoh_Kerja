import json
import random
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from app.knowledge.chaining import covers
from app.knowledge.graph import SkillGraph
from app.search.problem import LearningProblem, closure, problem_for

SETTINGS_FILE = Path(__file__).with_name("settings.json")


@dataclass(frozen=True)
class BenchmarkSettings:
    seed: int
    problems: int
    owned_skills: tuple[int, int]
    targets: tuple[int, int]
    brute_force_maximum_skills: int
    networkx_maximum_skills: int


@cache
def load_settings() -> BenchmarkSettings:
    data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    return BenchmarkSettings(
        seed=data["seed"],
        problems=data["problems"],
        owned_skills=tuple(data["ownedSkills"]),
        targets=tuple(data["targets"]),
        brute_force_maximum_skills=data["bruteForceMaximumSkills"],
        networkx_maximum_skills=data["networkxMaximumSkills"],
    )


def random_problem(
    graph: SkillGraph, generator: random.Random, settings: BenchmarkSettings
) -> LearningProblem:
    ids = graph.ids()
    owned: set[str] = set()
    for skill_id in generator.sample(ids, generator.randint(*settings.owned_skills)):
        owned |= closure(graph, skill_id)
    uncovered = [skill_id for skill_id in ids if not covers(graph, owned, skill_id)]
    targets = generator.sample(uncovered, generator.randint(*settings.targets))
    return problem_for(graph, sorted(owned), targets)


def random_problems(graph: SkillGraph, settings: BenchmarkSettings) -> list[LearningProblem]:
    generator = random.Random(settings.seed)
    return [random_problem(graph, generator, settings) for _ in range(settings.problems)]
