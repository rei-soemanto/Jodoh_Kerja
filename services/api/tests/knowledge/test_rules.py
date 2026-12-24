from collections.abc import Sequence
from dataclasses import replace

import pytest

from app.knowledge.chaining import decide, explain, learnable, qualifies
from app.knowledge.facts import FactBase, build_facts, forward_chain
from app.knowledge.graph import load_graph
from app.normalise.normalise import UNKNOWN, SkillMention
from app.perception.results import Phrase
from app.schemas import SkillResult
from tests.knowledge.cases import CASES, fixture_report, mention

THRESHOLD = 0.7


def listed(name: str, confidence: float = 0.98) -> Phrase:
    return Phrase(text=name, label="listed", confidence=confidence, source="cv")


def facts_for(
    cv: list[SkillMention], posting: list[SkillMention], names: Sequence[Phrase] = ()
) -> FactBase:
    return forward_chain(build_facts(cv, posting, load_graph(), THRESHOLD, names=names))


def results_for(
    cv: list[SkillMention], posting: list[SkillMention], names: Sequence[Phrase] = ()
) -> dict[str, SkillResult]:
    return {result.name: result for result in explain(facts_for(cv, posting, names))}


@pytest.mark.parametrize("written", ["Grafana", "grafana", "Grafana 10", "dashboard Grafana"])
def test_a_tool_outside_the_graph_is_matched_by_name(written: str) -> None:
    facts = facts_for([], [mention(UNKNOWN, text="Grafana")], [listed(written)])
    grafana = explain(facts)[0]
    assert (grafana.id, grafana.status, grafana.source) == (UNKNOWN, "matched", "cv")
    assert grafana.confidence == 0.98
    assert rules(grafana) == ["R9"]
    assert "named(user" in grafana.trace[0].step
    assert qualifies(facts)
    assert decide([grafana]).verdict == "qualified"


def test_a_tool_mentioned_outside_the_skills_list_is_uncertain() -> None:
    facts = facts_for([], [mention(UNKNOWN, text="Grafana")], [listed("Grafana", 0.6)])
    grafana = explain(facts)[0]
    assert (grafana.status, grafana.confidence) == ("uncertain", 0.6)
    assert rules(grafana) == ["R9", "R6"]
    assert not qualifies(facts)
    assert decide([grafana]).verdict == "undetermined"


def test_a_tool_the_cv_never_names_stays_unknown() -> None:
    facts = facts_for(
        [], [mention(UNKNOWN, text="Grafana")], [listed("Prometheus"), listed("Grafanalytics")]
    )
    assert explain(facts)[0].status == "unknown"
    assert not qualifies(facts)


def test_a_part_of_a_shown_name_is_not_listed_again() -> None:
    asked = [
        mention(UNKNOWN, text="After Effects"),
        replace(mention(UNKNOWN, text="Effects"), named=False),
        replace(mention(UNKNOWN, text="kebutuhan"), named=False),
    ]
    assert facts_for([], asked).other_phrases == ("kebutuhan",)


def test_a_name_never_replaces_the_rules_for_a_skill_in_the_graph() -> None:
    results = results_for([], [mention("python")], [listed("Python")])
    assert results["Python"].status == "missing"


def test_a_phrase_that_names_no_tool_is_not_a_requirement() -> None:
    noise = replace(mention(UNKNOWN, text="kebutuhan"), named=False)
    facts = facts_for([mention("python")], [mention("python"), noise, noise])
    assert [requirement.name for requirement in facts.requirements] == ["Python"]
    assert facts.other_phrases == ("kebutuhan",)
    assert decide(explain(facts)).verdict == "qualified"


def rules(result: SkillResult) -> list[str]:
    return [entry.rule for entry in result.trace]


def test_django_implies_python() -> None:
    facts = facts_for([mention("django", 0.97)], [mention("python")])
    assert facts.has["python"].rule == "R1"
    assert facts.has["python"].premise == "django"
    python = results_for([mention("django", 0.97)], [mention("python")])["Python"]
    assert python.status == "matched"
    assert python.source == "derived"
    assert python.confidence == 0.97
    assert [entry.step for entry in python.trace] == [
        "has(user, django) ∧ implies(django, python) → has(user, python)",
        "has(user, python) → covered(user, python)",
    ]


def test_forward_chaining_reaches_a_fixed_point() -> None:
    facts = facts_for([mention("nextjs", 0.9)], [])
    assert {"nextjs", "react", "javascript"} <= facts.has.keys()
    assert facts.has["javascript"].premise == "react"
    assert forward_chain(facts) == facts


def test_a_written_skill_is_not_replaced_by_a_derived_one() -> None:
    facts = facts_for([mention("django", 0.99), mention("python", 0.8)], [])
    assert facts.has["python"].rule is None
    assert facts.has["python"].confidence == 0.8


def test_r1_applies_to_possible_facts_but_never_over_a_has_fact() -> None:
    facts = facts_for([mention("django", 0.5)], [])
    assert facts.possible["python"].rule == "R1"
    facts = facts_for([mention("django", 0.5), mention("python", 0.9)], [])
    assert "python" in facts.has
    assert "python" not in facts.possible


def test_an_equivalent_skill_covers_the_requirement() -> None:
    sql = results_for([mention("postgresql", 0.96)], [mention("sql")])["SQL"]
    assert sql.status == "matched"
    assert sql.source == "derived"
    assert sql.confidence == 0.96
    assert sql.explanation == "The SQL requirement is met because your CV mentions PostgreSQL."
    assert [entry.step for entry in sql.trace] == [
        "has(user, postgresql) ∧ equivalent(postgresql, sql) → covered(user, sql)"
    ]


def test_equivalent_is_read_in_one_direction() -> None:
    mysql = results_for([mention("sql", 0.9)], [mention("mysql")])["MySQL"]
    assert mysql.status == "missing"


def test_r3_qualifies_only_when_every_must_have_is_covered() -> None:
    assert qualifies(facts_for([mention("python")], [mention("python")]))
    assert not qualifies(facts_for([mention("python")], [mention("python"), mention("sql")]))
    assert qualifies(
        facts_for([mention("python")], [mention("python"), mention("sql", must_have=False)])
    )


def test_r4_marks_a_known_skill_missing_by_negation_as_failure() -> None:
    sql = results_for([mention("python")], [mention("sql")])["SQL"]
    assert sql.status == "missing"
    assert sql.source == "posting"
    assert sql.confidence == 0
    assert rules(sql) == ["R2", "R4"]
    assert sql.trace[-1].step == (
        "mustHave(job, sql) ∧ known(sql) ∧ ¬covered(user, sql)"
        " ∧ ¬uncertain(user, job, sql) → missing(user, job, sql)"
    )
    assert sql.explanation == "The job asks for SQL, but SQL does not appear in your CV yet."


def test_r5_learnable_needs_every_prerequisite_covered() -> None:
    assert not learnable(facts_for([mention("excel")], []), "pandas")
    assert learnable(facts_for([mention("python")], []), "pandas")
    assert learnable(facts_for([mention("postgresql")], []), "mysql")
    assert learnable(facts_for([], []), "sql")


def test_r6_a_low_confidence_cv_skill_is_uncertain() -> None:
    docker = results_for([mention("docker", 0.62)], [mention("docker")])["Docker"]
    assert docker.status == "uncertain"
    assert docker.source == "cv"
    assert docker.confidence == 0.62
    assert rules(docker) == ["R2", "R6"]
    assert docker.explanation == "Docker was read in your CV, but the system is only 62% sure."


def test_r6_a_requirement_read_with_low_ocr_confidence_is_uncertain() -> None:
    docker = results_for([mention("python")], [mention("docker", ocr=0.4)])["Docker"]
    assert docker.status == "uncertain"
    assert docker.source == "posting"
    assert docker.confidence == 0
    assert docker.requirement_confidence == 0.4
    assert "unsureReq(job, docker)" in docker.trace[-1].step


def test_r6_does_not_apply_when_the_cv_covers_the_requirement() -> None:
    docker = results_for([mention("docker", 0.9)], [mention("docker", ocr=0.4)])["Docker"]
    assert docker.status == "matched"


def test_r6_uses_r1_on_a_possible_fact() -> None:
    python = results_for([mention("django", 0.5)], [mention("python")])["Python"]
    assert python.status == "uncertain"
    assert python.source == "derived"
    assert rules(python) == ["R2", "R1", "R6"]


def test_r7_a_requirement_outside_the_graph_is_unknown_never_missing() -> None:
    posting = [mention(UNKNOWN, text="Grafana")]
    grafana = results_for([], posting)["Grafana"]
    assert grafana.status == "unknown"
    assert grafana.id == UNKNOWN
    assert grafana.confidence is None
    assert rules(grafana) == ["R7"]


def test_a_skill_below_the_threshold_is_never_matched() -> None:
    for confidence in (0.1, 0.5, 0.69):
        result = results_for([mention("git", confidence)], [mention("git")])["Git"]
        assert result.status == "uncertain"


def test_preferred_skills_never_change_the_verdict() -> None:
    results = explain(
        facts_for([mention("python")], [mention("python"), mention("docker", must_have=False)])
    )
    decision = decide(results)
    assert decision.verdict == "qualified"
    assert decision.rules_used == ["R2", "R3"]
    docker = next(result for result in results if result.name == "Docker")
    assert docker.status == "missing"
    assert docker.trace[-1].step.startswith("preferred(job, docker)")


@pytest.mark.parametrize(
    ("statuses", "verdict"),
    [
        (["matched", "missing", "uncertain"], "not_qualified"),
        (["matched", "uncertain"], "undetermined"),
        (["matched", "unknown"], "undetermined"),
        (["matched", "matched"], "qualified"),
    ],
)
def test_the_verdict_follows_the_must_have_statuses(statuses: list[str], verdict: str) -> None:
    skills = {
        "matched": mention("python"),
        "missing": mention("sql"),
        "uncertain": mention("docker"),
        "unknown": mention(UNKNOWN, text="Grafana"),
    }
    cv = [mention("python"), mention("docker", 0.5)]
    posting = [skills[status] for status in statuses]
    assert decide(explain(facts_for(cv, posting))).verdict == verdict


@pytest.mark.parametrize("name", sorted(CASES))
def test_the_rule_engine_gives_the_fixture_reports(name: str) -> None:
    case = CASES[name]
    report = fixture_report(name)
    results = explain(facts_for(case.cv, case.posting))
    decision = decide(results)
    assert [result.model_dump(mode="json", by_alias=True) for result in results] == report["skills"]
    assert decision.verdict == report["verdict"]
    assert decision.rules_used == report["rulesUsed"]
