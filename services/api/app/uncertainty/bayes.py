import json
from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from itertools import product
from pathlib import Path

from app.schemas import Experience, Probability, SkillResult

BAYES_FILE = Path(__file__).resolve().parents[4] / "shared" / "bayes.json"


@dataclass(frozen=True)
class BayesTable:
    exp_match_prior: float
    pass_given: dict[tuple[bool, bool], float]


def table_from(data: dict) -> BayesTable:
    rows = {
        (row["mustHaveAll"], row["expMatch"]): row["probability"] for row in data["passScreening"]
    }
    if set(rows) != set(product((True, False), repeat=2)):
        raise ValueError("passScreening needs one row for every pair of parent values")
    return BayesTable(exp_match_prior=data["priors"]["expMatch"], pass_given=rows)


@cache
def load_table(path: Path = BAYES_FILE) -> BayesTable:
    return table_from(json.loads(path.read_text(encoding="utf-8")))


def covered_chance(skill: SkillResult) -> float:
    return skill.confidence or 0.0


def must_have_all(skills: Sequence[SkillResult]) -> float:
    chance = 1.0
    for skill in skills:
        if not skill.must_have or skill.status == "unknown":
            continue
        chance *= 1 - skill.requirement_confidence * (1 - covered_chance(skill))
    return chance


def exp_match(experience: Experience, table: BayesTable) -> float:
    if experience.match is None:
        return table.exp_match_prior
    return 1.0 if experience.match else 0.0


def chance(value: bool, probability: float) -> float:
    return probability if value else 1 - probability


def pass_screening(must_have: float, experience: float, table: BayesTable) -> float:
    return sum(
        chance(skills_met, must_have)
        * chance(years_met, experience)
        * table.pass_given[(skills_met, years_met)]
        for skills_met, years_met in product((True, False), repeat=2)
    )


def pass_probability(
    skill_results: Sequence[SkillResult],
    experience: Experience,
    table: BayesTable | None = None,
) -> Probability:
    rows = table or load_table()
    must_have = must_have_all(skill_results)
    experience_chance = exp_match(experience, rows)
    return Probability(
        pass_screening=pass_screening(must_have, experience_chance, rows),
        must_have_all=must_have,
        exp_match=experience_chance,
    )
