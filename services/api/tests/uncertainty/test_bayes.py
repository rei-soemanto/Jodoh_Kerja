import random
from itertools import product

import pytest

from app.schemas import Experience, SkillResult
from app.uncertainty.bayes import (
    BAYES_FILE,
    LEVELS,
    BayesTable,
    exp_match,
    level_of,
    load_table,
    number_met,
    pass_probability,
    skills_met,
    table_from,
)
from tests.knowledge.cases import CASES, fixture_report

SHARES = [
    {"level": "all", "minimumShare": "1"},
    {"level": "most", "minimumShare": "2/3"},
    {"level": "some", "minimumShare": "1/3"},
    {"level": "few", "minimumShare": "0"},
]
CHANCES = {
    ("all", True): 0.85,
    ("all", False): 0.55,
    ("most", True): 0.55,
    ("most", False): 0.35,
    ("some", True): 0.25,
    ("some", False): 0.15,
    ("few", True): 0.08,
    ("few", False): 0.04,
}
ROWS = [
    {"skillsMet": level, "expMatch": match, "probability": value}
    for (level, match), value in CHANCES.items()
]
PRIORS = {"expMatch": 0.5, "unknownSkill": 0.5}
TABLE = table_from({"priors": PRIORS, "skillsMet": SHARES, "passScreening": ROWS})
MATCHES = Experience(match=True, source="extracted", required_years=1, found_years=2)


def skill(
    status: str,
    confidence: float | None,
    requirement_confidence: float = 1.0,
    must_have: bool = True,
) -> SkillResult:
    return SkillResult.model_validate(
        {
            "id": "unknown" if status == "unknown" else "python",
            "name": "Python",
            "status": status,
            "source": "cv",
            "must_have": must_have,
            "confidence": confidence,
            "requirement_confidence": requirement_confidence,
            "explanation": "Python is written in your CV.",
            "trace": [{"step": "has(user, python) → covered(user, python)", "rule": "R2"}],
        }
    )


MATCHED = skill("matched", 0.98)
UNCERTAIN = skill("uncertain", 0.6)
UNKNOWN = skill("unknown", None)
MISSING = skill("missing", 0.0)


def chance_of(*skills: SkillResult) -> float:
    return pass_probability(list(skills), MATCHES, TABLE).pass_screening


def test_two_skills_by_hand() -> None:
    probability = pass_probability([skill("matched", 0.9), skill("uncertain", 0.6)], MATCHES, TABLE)
    met = probability.skills_met
    assert met.all == pytest.approx(0.54)
    assert met.most == 0
    assert met.some == pytest.approx(0.9 * 0.4 + 0.1 * 0.6)
    assert met.few == pytest.approx(0.04)
    assert probability.pass_screening == pytest.approx(0.54 * 0.85 + 0.42 * 0.25 + 0.04 * 0.08)
    assert probability.exp_match == 1


def test_the_chance_falls_as_the_skills_get_worse() -> None:
    ladder = [
        chance_of(MATCHED, MATCHED, MATCHED, MATCHED),
        chance_of(MATCHED, MATCHED, MATCHED, UNCERTAIN),
        chance_of(MATCHED, MATCHED, MATCHED, UNKNOWN),
        chance_of(MATCHED, MATCHED, MATCHED, MISSING),
        chance_of(MATCHED, MATCHED, MISSING, MISSING),
        chance_of(MATCHED, MISSING, MISSING, MISSING),
        chance_of(MISSING, MISSING, MISSING, MISSING),
    ]
    assert ladder == sorted(ladder, reverse=True)
    assert len({round(chance, 2) for chance in ladder}) >= len(ladder) - 1
    assert ladder[0] == pytest.approx(0.826, abs=0.001)
    assert ladder[-1] == pytest.approx(0.08)


def test_a_qualified_cv_does_not_share_its_chance_with_an_uncertain_one() -> None:
    for asked in range(1, 11):
        rest = [MATCHED] * (asked - 1)
        qualified = chance_of(*rest, MATCHED)
        assert qualified - chance_of(*rest, UNCERTAIN) > 0.05
        assert qualified - chance_of(*rest, UNKNOWN) > 0.05


def test_the_chance_barely_depends_on_how_many_skills_a_job_lists() -> None:
    chances = [chance_of(*[MATCHED] * asked) for asked in range(1, 13)]
    assert max(chances) - min(chances) < 0.07


@pytest.mark.parametrize(
    ("met", "asked", "level"),
    [
        (0, 0, "all"),
        (3, 3, "all"),
        (2, 3, "most"),
        (1, 3, "some"),
        (0, 3, "few"),
        (1, 2, "some"),
        (0, 1, "few"),
        (6, 9, "most"),
        (5, 9, "some"),
        (3, 9, "some"),
        (2, 9, "few"),
    ],
)
def test_the_level_edges_are_exact(met: int, asked: int, level: str) -> None:
    assert level_of(met, asked, TABLE) == level


def test_a_job_with_no_required_skills_counts_as_all_met() -> None:
    levels = skills_met([skill("missing", 0.0, must_have=False)], TABLE)
    assert levels == {"all": 1.0, "most": 0.0, "some": 0.0, "few": 0.0}


def test_a_requirement_read_with_low_ocr_confidence_lowers_the_chance_only_partly() -> None:
    levels = skills_met([skill("uncertain", 0.0, requirement_confidence=0.4)], TABLE)
    assert levels["all"] == pytest.approx(0.6)


def test_an_unknown_skill_counts_with_its_prior_and_a_preferred_one_does_not_count() -> None:
    levels = skills_met([UNKNOWN, skill("missing", 0.0, must_have=False)], TABLE)
    assert levels["all"] == pytest.approx(0.5)
    assert levels["few"] == pytest.approx(0.5)


@pytest.mark.parametrize(("match", "expected"), [(True, 1.0), (False, 0.0), (None, 0.5)])
def test_experience_match_is_one_zero_or_the_prior(match: bool | None, expected: float) -> None:
    experience = Experience(
        match=match,
        source="unknown" if match is None else "extracted",
        required_years=2,
        found_years=None if match is None else 1,
    )
    assert exp_match(experience, TABLE) == expected


def by_enumeration(chances: list[float], experience: float) -> float:
    total = 0.0
    for values in product((True, False), repeat=len(chances)):
        weight = 1.0
        for value, chance in zip(values, chances, strict=True):
            weight *= chance if value else 1 - chance
        level = level_of(sum(values), len(chances), TABLE)
        total += weight * (
            experience * CHANCES[(level, True)] + (1 - experience) * CHANCES[(level, False)]
        )
    return total


def test_the_count_matches_a_full_enumeration() -> None:
    generator = random.Random(7)
    for _ in range(200):
        confidences = [generator.random() for _ in range(generator.randint(1, 7))]
        match, expected = generator.choice([(False, 0.0), (None, 0.5), (True, 1.0)])
        experience = Experience(
            match=match,
            source="unknown" if match is None else "extracted",
            required_years=1,
            found_years=None,
        )
        probability = pass_probability(
            [skill("matched", value) for value in confidences], experience, TABLE
        )
        assert probability.pass_screening == pytest.approx(
            by_enumeration(confidences, expected), abs=1e-12
        )
        assert sum(probability.skills_met.model_dump().values()) == pytest.approx(1)
        assert sum(number_met(confidences)) == pytest.approx(1)


def test_the_shared_table_is_the_one_in_bayes_json() -> None:
    assert BAYES_FILE.is_file()
    assert load_table() == TABLE
    assert isinstance(TABLE, BayesTable)


@pytest.mark.parametrize(
    "broken",
    [
        {"passScreening": ROWS[:-1]},
        {"skillsMet": SHARES[:-1]},
        {"skillsMet": [SHARES[0], SHARES[2] | {"level": "most"}, SHARES[2], SHARES[3]]},
        {"skillsMet": [SHARES[0] | {"minimumShare": "9/10"}, *SHARES[1:]]},
    ],
)
def test_a_broken_table_is_rejected(broken: dict[str, object]) -> None:
    data = {"priors": PRIORS, "skillsMet": SHARES, "passScreening": ROWS, **broken}
    with pytest.raises(ValueError):
        table_from(data)


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_fixture_reports_hold_the_computed_probability(name: str) -> None:
    report = fixture_report(name)
    skills = [SkillResult.model_validate(entry) for entry in report["skills"]]
    probability = pass_probability(skills, CASES[name].experience)
    assert probability.pass_screening == pytest.approx(report["probability"]["pass"], abs=1e-5)
    for level in LEVELS:
        assert getattr(probability.skills_met, level) == pytest.approx(
            report["probability"]["skillsMet"][level], abs=1e-5
        )
    assert probability.exp_match == report["probability"]["expMatch"]
