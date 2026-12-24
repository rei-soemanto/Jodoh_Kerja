from itertools import product

from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.models import DiscreteBayesianNetwork

from app.uncertainty.bayes import LEVELS, BayesTable


def yes_no(name: str, chance: float) -> TabularCPD:
    return TabularCPD(name, 2, [[1 - chance], [chance]])


def level_index(values: tuple[int, ...], table: BayesTable) -> int:
    met, asked = sum(values), len(values)
    for index, level in enumerate(LEVELS):
        edge = table.minimum_share[level]
        if met * edge.denominator >= asked * edge.numerator:
            return index
    raise ValueError("the last level must start at a share of 0")


def skills_met(names: list[str], table: BayesTable) -> TabularCPD:
    if not names:
        return TabularCPD("SkillsMet", len(LEVELS), [[1.0], [0.0], [0.0], [0.0]])
    chosen = [level_index(values, table) for values in product((0, 1), repeat=len(names))]
    return TabularCPD(
        "SkillsMet",
        len(LEVELS),
        [[float(index == row) for index in chosen] for row in range(len(LEVELS))],
        evidence=names,
        evidence_card=[2] * len(names),
    )


def pgmpy_pass(skill_chances: list[float], experience: float, table: BayesTable) -> float:
    names = [f"Skill{number}" for number in range(1, len(skill_chances) + 1)]
    given = [table.pass_given[(level, match)] for level, match in product(LEVELS, (False, True))]
    network = DiscreteBayesianNetwork(
        [
            *((name, "SkillsMet") for name in names),
            ("SkillsMet", "PassScreening"),
            ("ExpMatch", "PassScreening"),
        ]
    )
    network.add_cpds(
        *(yes_no(name, chance) for name, chance in zip(names, skill_chances, strict=True)),
        skills_met(names, table),
        yes_no("ExpMatch", experience),
        TabularCPD(
            "PassScreening",
            2,
            [[1 - value for value in given], given],
            evidence=["SkillsMet", "ExpMatch"],
            evidence_card=[len(LEVELS), 2],
        ),
    )
    network.check_model()
    answer = VariableElimination(network).query(["PassScreening"], show_progress=False)
    return float(answer.values[1])
