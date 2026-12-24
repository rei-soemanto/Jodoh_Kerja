import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from app.schemas import MatchReport

SHARED = Path(__file__).resolve().parents[4] / "shared"
REPORTS = sorted((SHARED / "fixtures" / "reports").glob("*.json"))


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def without_titles(node: object) -> object:
    if isinstance(node, dict):
        return {
            key: without_titles(value)
            for key, value in node.items()
            if not (key == "title" and isinstance(value, str))
        }
    if isinstance(node, list):
        return [without_titles(value) for value in node]
    return node


def chance_of_passing(skills_met: dict[str, float], exp_match: float) -> float:
    table = read_json(SHARED / "bayes.json")["passScreening"]
    total = 0.0
    for row in table:
        parent = skills_met[row["skillsMet"]]
        experience = exp_match if row["expMatch"] else 1 - exp_match
        total += parent * experience * row["probability"]
    return total


def test_models_match_the_json_schema() -> None:
    contract = read_json(SHARED / "schemas" / "match-report.schema.json")
    contract.pop("$schema")
    assert without_titles(MatchReport.model_json_schema(by_alias=True)) == without_titles(contract)


@pytest.mark.parametrize("path", REPORTS, ids=lambda path: path.stem)
def test_fixture_report_round_trips(path: Path) -> None:
    data = read_json(path)
    assert MatchReport.model_validate(data).model_dump(mode="json", by_alias=True) == data


@pytest.mark.parametrize("path", REPORTS, ids=lambda path: path.stem)
def test_fixture_report_is_consistent(path: Path) -> None:
    report = MatchReport.model_validate(read_json(path))
    threshold = read_json(SHARED / "config.json")["uncertainThreshold"]
    must_haves = [skill for skill in report.skills if skill.must_have]
    statuses = {skill.status for skill in must_haves}

    if "missing" in statuses:
        assert report.verdict == "not_qualified"
    elif statuses & {"uncertain", "unknown"}:
        assert report.verdict == "undetermined"
    else:
        assert report.verdict == "qualified"

    all_met = 1.0
    prior = read_json(SHARED / "bayes.json")["priors"]["unknownSkill"]
    for skill in must_haves:
        assert skill.trace
        assert {step.rule for step in skill.trace} <= set(report.rules_used)
        if skill.status == "unknown":
            all_met *= 1 - skill.requirement_confidence * (1 - prior)
            continue
        assert skill.confidence is not None
        all_met *= 1 - skill.requirement_confidence * (1 - skill.confidence)
        if skill.status == "matched":
            assert skill.confidence >= threshold
        if skill.status == "uncertain":
            assert min(skill.confidence, skill.requirement_confidence) < threshold

    probability = report.probability
    levels = probability.skills_met.model_dump()
    assert levels["all"] == pytest.approx(all_met, abs=1e-5)
    assert sum(levels.values()) == pytest.approx(1, abs=1e-5)
    assert probability.pass_screening == pytest.approx(
        chance_of_passing(levels, probability.exp_match), abs=1e-5
    )
    assert report.learning_suggestions.total_hours == sum(
        step.hours for step in report.learning_suggestions.steps
    )


@pytest.mark.parametrize(
    ("name", "verdict", "chance", "path", "hours"),
    [
        (
            "junior-data-analyst",
            "not_qualified",
            0.08,
            ["sql", "pandas", "tableau"],
            24,
        ),
        ("backend-developer", "qualified", 0.814, [], 0),
        ("junior-backend-docker", "undetermined", 0.715, ["docker"], 10),
    ],
)
def test_fixtures_hold_the_worked_examples(
    name: str, verdict: str, chance: float, path: list[str], hours: float
) -> None:
    report = MatchReport.model_validate(read_json(SHARED / "fixtures" / "reports" / f"{name}.json"))
    assert report.verdict == verdict
    assert report.probability.pass_screening == pytest.approx(chance, abs=0.001)
    assert [step.skill_id for step in report.learning_suggestions.steps] == path
    assert report.learning_suggestions.total_hours == hours


def test_every_case_has_a_cv_and_a_posting() -> None:
    cvs = {path.stem for path in (SHARED / "fixtures" / "cvs").glob("*.txt")}
    postings = {path.stem for path in (SHARED / "fixtures" / "postings").glob("*.txt")}
    cases = {path.stem for path in REPORTS}
    assert cvs == postings == cases


def test_unexpected_fields_are_rejected() -> None:
    data = read_json(SHARED / "fixtures" / "reports" / "backend-developer.json")
    with pytest.raises(ValidationError):
        MatchReport.model_validate({**data, "score": 1})
