import random

import pytest

from app.schemas import Experience, SkillResult
from app.uncertainty.bayes import (
    BayesTable,
    exp_match,
    load_table,
    must_have_all,
    pass_probability,
    table_from,
)
from tests.knowledge.cases import CASES, fixture_report

TABLE = BayesTable(
    exp_match_prior=0.5,
    pass_given={(True, True): 0.6, (True, False): 0.35, (False, True): 0.1, (False, False): 0.03},
)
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


def test_the_proposal_docker_example() -> None:
    skills = [skill("matched", 0.98), skill("matched", 0.95), skill("uncertain", 0.62)]
    probability = pass_probability(skills, MATCHES, TABLE)
    assert probability.must_have_all == pytest.approx(0.98 * 0.95 * 0.62)
    assert probability.must_have_all == pytest.approx(0.577, abs=0.001)
    assert probability.pass_screening == pytest.approx(0.389, abs=0.001)
    assert probability.exp_match == 1


def test_a_missing_skill_makes_must_have_all_zero() -> None:
    assert must_have_all([skill("matched", 0.98), skill("missing", 0.0)]) == 0


def test_a_requirement_read_with_low_ocr_confidence_lowers_the_chance_only_partly() -> None:
    assert must_have_all([skill("uncertain", 0.0, requirement_confidence=0.4)]) == pytest.approx(
        0.6
    )


def test_unknown_and_preferred_skills_are_left_out() -> None:
    skills = [
        skill("matched", 0.9),
        skill("unknown", None, requirement_confidence=1.0),
        skill("missing", 0.0, must_have=False),
    ]
    assert must_have_all(skills) == pytest.approx(0.9)


@pytest.mark.parametrize(("match", "expected"), [(True, 1.0), (False, 0.0), (None, 0.5)])
def test_experience_match_is_one_zero_or_the_prior(match: bool | None, expected: float) -> None:
    experience = Experience(
        match=match,
        source="unknown" if match is None else "extracted",
        required_years=2,
        found_years=None if match is None else 1,
    )
    assert exp_match(experience, TABLE) == expected


def test_exact_enumeration_matches_the_hand_calculation() -> None:
    generator = random.Random(7)
    for _ in range(200):
        confidences = [generator.random() for _ in range(generator.randint(1, 6))]
        experience_chance = generator.choice([0.0, 0.5, 1.0])
        match = {0.0: False, 0.5: None, 1.0: True}[experience_chance]
        experience = Experience(
            match=match,
            source="unknown" if match is None else "extracted",
            required_years=1,
            found_years=None,
        )
        probability = pass_probability(
            [skill("matched", value) for value in confidences], experience, TABLE
        )
        m = 1.0
        for value in confidences:
            m *= value
        e = experience_chance
        by_hand = m * e * 0.6 + m * (1 - e) * 0.35 + (1 - m) * e * 0.1 + (1 - m) * (1 - e) * 0.03
        assert probability.pass_screening == pytest.approx(by_hand, abs=1e-12)
        assert 0 <= probability.pass_screening <= 1


def test_the_shared_table_is_the_one_in_bayes_json() -> None:
    assert load_table() == TABLE


def test_a_table_with_a_missing_row_is_rejected() -> None:
    data = {
        "priors": {"expMatch": 0.5},
        "passScreening": [{"mustHaveAll": True, "expMatch": True, "probability": 0.6}],
    }
    with pytest.raises(ValueError):
        table_from(data)


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_fixture_reports_hold_the_computed_probability(name: str) -> None:
    report = fixture_report(name)
    skills = [SkillResult.model_validate(entry) for entry in report["skills"]]
    probability = pass_probability(skills, CASES[name].experience)
    assert probability.pass_screening == pytest.approx(report["probability"]["pass"], abs=1e-5)
    assert probability.must_have_all == pytest.approx(
        report["probability"]["mustHaveAll"], abs=1e-5
    )
    assert probability.exp_match == report["probability"]["expMatch"]
