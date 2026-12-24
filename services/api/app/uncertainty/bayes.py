import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from functools import cache
from itertools import pairwise, product
from pathlib import Path
from typing import Literal, get_args

from app.schemas import Experience, Probability, SkillResult, SkillsMet

BAYES_FILE = Path(__file__).resolve().parents[4] / "shared" / "bayes.json"

Level = Literal["all", "most", "some", "few"]
LEVELS: tuple[Level, ...] = get_args(Level)


@dataclass(frozen=True)
class BayesTable:
    exp_match_prior: float
    unknown_skill_prior: float
    minimum_share: Mapping[Level, Fraction]
    pass_given: Mapping[tuple[Level, bool], float]


def table_from(data: dict) -> BayesTable:
    shares = {row["level"]: Fraction(row["minimumShare"]) for row in data["skillsMet"]}
    if tuple(shares) != LEVELS or shares["all"] != 1 or shares["few"] != 0:
        raise ValueError("skillsMet needs the levels all, most, some and few, from 1 down to 0")
    if any(after >= before for before, after in pairwise(shares.values())):
        raise ValueError("every skillsMet level needs a smaller share than the one before it")
    rows = {
        (row["skillsMet"], row["expMatch"]): row["probability"] for row in data["passScreening"]
    }
    if set(rows) != set(product(LEVELS, (True, False))):
        raise ValueError("passScreening needs one row for every pair of parent values")
    return BayesTable(
        exp_match_prior=data["priors"]["expMatch"],
        unknown_skill_prior=data["priors"]["unknownSkill"],
        minimum_share=shares,
        pass_given=rows,
    )


@cache
def load_table(path: Path = BAYES_FILE) -> BayesTable:
    return table_from(json.loads(path.read_text(encoding="utf-8")))


def covered_chance(skill: SkillResult, table: BayesTable) -> float:
    if skill.status == "unknown":
        return table.unknown_skill_prior
    return skill.confidence or 0.0


def met_chance(skill: SkillResult, table: BayesTable) -> float:
    return 1 - skill.requirement_confidence * (1 - covered_chance(skill, table))


def number_met(chances: Sequence[float]) -> list[float]:
    spread = [1.0]
    for chance_met in chances:
        spread = [
            stays * (1 - chance_met) + grows * chance_met
            for stays, grows in zip([*spread, 0.0], [0.0, *spread], strict=True)
        ]
    return spread


def level_of(met: int, asked: int, table: BayesTable) -> Level:
    share = Fraction(met, asked) if asked else Fraction(1)
    return next(level for level in LEVELS if share >= table.minimum_share[level])


def skills_met(skills: Sequence[SkillResult], table: BayesTable) -> dict[Level, float]:
    chances = [met_chance(skill, table) for skill in skills if skill.must_have]
    levels = dict.fromkeys(LEVELS, 0.0)
    for met, probability in enumerate(number_met(chances)):
        levels[level_of(met, len(chances), table)] += probability
    return {level: min(1.0, probability) for level, probability in levels.items()}


def exp_match(experience: Experience, table: BayesTable) -> float:
    if experience.match is None:
        return table.exp_match_prior
    return 1.0 if experience.match else 0.0


def pass_screening(levels: Mapping[Level, float], experience: float, table: BayesTable) -> float:
    return sum(
        levels[level]
        * (experience if years_met else 1 - experience)
        * table.pass_given[(level, years_met)]
        for level, years_met in product(LEVELS, (True, False))
    )


def pass_probability(
    skill_results: Sequence[SkillResult],
    experience: Experience,
    table: BayesTable | None = None,
) -> Probability:
    rows = table or load_table()
    levels = skills_met(skill_results, rows)
    experience_chance = exp_match(experience, rows)
    return Probability(
        pass_screening=pass_screening(levels, experience_chance, rows),
        skills_met=SkillsMet.model_validate(levels),
        exp_match=experience_chance,
    )
