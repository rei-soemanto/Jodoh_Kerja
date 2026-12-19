from itertools import product

from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
from pgmpy.models import DiscreteBayesianNetwork

from app.uncertainty.bayes import BayesTable


def yes_no(name: str, chance: float) -> TabularCPD:
    return TabularCPD(name, 2, [[1 - chance], [chance]])


def all_skills(names: list[str]) -> TabularCPD:
    if not names:
        return yes_no("MustHaveAll", 1.0)
    met = [float(all(values)) for values in product((0, 1), repeat=len(names))]
    return TabularCPD(
        "MustHaveAll",
        2,
        [[1 - value for value in met], met],
        evidence=names,
        evidence_card=[2] * len(names),
    )


def pgmpy_pass(skill_chances: list[float], experience: float, table: BayesTable) -> float:
    names = [f"Skill{number}" for number in range(1, len(skill_chances) + 1)]
    given = [table.pass_given[(bool(m), bool(e))] for m, e in product((0, 1), repeat=2)]
    network = DiscreteBayesianNetwork(
        [
            *((name, "MustHaveAll") for name in names),
            ("MustHaveAll", "PassScreening"),
            ("ExpMatch", "PassScreening"),
        ]
    )
    network.add_cpds(
        *(yes_no(name, chance) for name, chance in zip(names, skill_chances, strict=True)),
        all_skills(names),
        yes_no("ExpMatch", experience),
        TabularCPD(
            "PassScreening",
            2,
            [[1 - value for value in given], given],
            evidence=["MustHaveAll", "ExpMatch"],
            evidence_card=[2, 2],
        ),
    )
    network.check_model()
    answer = VariableElimination(network).query(["PassScreening"], show_progress=False)
    return float(answer.values[1])
