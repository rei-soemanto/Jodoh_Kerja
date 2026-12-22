import json
from pathlib import Path

from app.knowledge.chaining import decide, explain, qualifies
from app.knowledge.facts import FactBase, build_facts, forward_chain
from app.knowledge.graph import load_graph
from app.normalise.lexicon import shared_lexicon, split_phrase
from app.normalise.normalise import SkillMention
from app.schemas import SkillResult
from app.search.astar import suggest
from tests.knowledge.cases import mention

DATA = Path(__file__).resolve().parents[4] / "data" / "skills"
THRESHOLD = 0.7


def facts_for(
    cv: list[SkillMention], posting: list[SkillMention], practice: str | None
) -> FactBase:
    return forward_chain(build_facts(cv, posting, load_graph(), THRESHOLD, practice=practice))


def by_name(facts: FactBase) -> dict[str, SkillResult]:
    return {result.name: result for result in explain(facts)}


def test_soft_skill_ids_are_kebab_case_and_apart_from_the_graph() -> None:
    soft = json.loads((DATA / "soft-skills.json").read_text(encoding="utf-8"))["skills"]
    graph = load_graph()
    for entry in soft:
        assert entry["id"] not in graph
        assert graph.is_soft(entry["id"])
        assert entry["name"] and entry["aliases"]


def test_a_soft_skill_is_shown_by_work_or_project_experience() -> None:
    facts = facts_for([mention("python")], [mention("python"), mention("teamwork")], "PROYEK")
    teamwork = by_name(facts)["Teamwork"]
    assert teamwork.status == "matched"
    assert teamwork.source == "derived"
    assert teamwork.confidence == 0.9
    assert [entry.rule for entry in teamwork.trace] == ["R8"]
    assert teamwork.trace[0].step == (
        "softSkill(teamwork) ∧ hasExperience(user) → covered(user, teamwork)"
    )
    assert "PROYEK" in teamwork.explanation
    assert qualifies(facts)
    decision = decide(explain(facts))
    assert decision.verdict == "qualified"
    assert "R8" in decision.rules_used


def test_without_experience_a_soft_skill_is_missing_and_never_a_learning_step() -> None:
    facts = facts_for([mention("python")], [mention("willingness-to-learn")], None)
    learning = by_name(facts)["Willingness to learn"]
    assert learning.status == "missing"
    assert [entry.rule for entry in learning.trace] == ["R8", "R4"]
    assert "project" in learning.explanation
    assert not qualifies(facts)
    assert suggest(facts).steps == []


def test_a_soft_skill_written_in_the_cv_is_covered_directly() -> None:
    facts = facts_for([mention("communication", 0.9)], [mention("communication")], None)
    communication = by_name(facts)["Communication"]
    assert communication.status == "matched"
    assert communication.source == "cv"
    assert [entry.rule for entry in communication.trace] == ["R2"]


def test_soft_skill_phrases_in_both_languages_are_recognised() -> None:
    lexicon = shared_lexicon()

    def ids(text: str) -> list[str | None]:
        return [piece.skill_id for piece in split_phrase(lexicon, text)]

    assert ids("Mampu bekerja sama dalam tim") == ["teamwork"]
    assert ids("Collaborative") == ["teamwork"]
    assert ids("Learning") == ["willingness-to-learn"]
    assert ids("deep learning") == ["machine-learning"]


def test_web_development_is_implied_by_web_frameworks() -> None:
    facts = facts_for([mention("react", 0.9)], [mention("web-development")], None)
    web = by_name(facts)["Web development"]
    assert web.status == "matched"
    assert [entry.rule for entry in web.trace] == ["R1", "R2"]
    lexicon = shared_lexicon()
    for text in ("Web Development", "pengembangan web", "pemrograman web"):
        assert [piece.skill_id for piece in split_phrase(lexicon, text)] == ["web-development"]


def test_web_development_is_reached_by_the_cheapest_framework() -> None:
    facts = facts_for([mention("javascript", 0.9)], [mention("web-development")], None)
    suggestions = suggest(facts)
    assert [(step.skill_id, step.hours) for step in suggestions.steps] == [("vue", 4)]
    assert suggestions.steps[0].covers == ["web-development"]
    assert (
        sum(
            step.hours
            for step in suggest(
                facts_for([mention("excel", 0.9)], [mention("web-development")], None)
            ).steps
        )
        == 30
    )
