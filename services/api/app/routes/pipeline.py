from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache
from threading import Lock

from app.knowledge.chaining import decide, explain
from app.knowledge.facts import build_facts, forward_chain
from app.knowledge.graph import SkillGraph, load_graph
from app.normalise.normalise import SkillMention, normalise, shared_index
from app.perception.cache import document_key
from app.perception.experience import experience_warnings, match_experience
from app.perception.extract import extract_cv, extract_posting
from app.perception.models import load_models
from app.perception.notices import report_warning
from app.perception.results import Extraction, Phrase
from app.schemas import Experience, MatchReport, ReportWarning
from app.search.astar import suggest
from app.sessions.progress import Step
from app.uncertainty.bayes import pass_probability

Source = bytes | str
MODELS_IN_USE = Lock()


@dataclass(frozen=True)
class MatchResult:
    report: MatchReport
    documents: tuple[str, ...]


def ignore_step(_: Step) -> None:
    return None


def unique_warnings(warnings: Sequence[ReportWarning]) -> list[ReportWarning]:
    kept: dict[str, ReportWarning] = {}
    for warning in warnings:
        kept.setdefault(warning.code, warning)
    return list(kept.values())


@dataclass(frozen=True)
class Pipeline:
    read_cv: Callable[[Source], Extraction]
    read_posting: Callable[[Source], Extraction]
    normalise: Callable[[Sequence[Phrase]], list[SkillMention]]
    graph: Callable[[], SkillGraph]

    def run(
        self,
        session_id: str,
        cv_source: Source,
        posting_source: Source,
        on_step: Callable[[Step], None] = ignore_step,
    ) -> MatchResult:
        on_step("reading_cv")
        with MODELS_IN_USE:
            cv = self.read_cv(cv_source)
            on_step("reading_posting")
            posting = self.read_posting(posting_source)
            on_step("matching")
            cv_mentions = self.normalise(cv.phrases)
            posting_mentions = self.normalise(posting.phrases)
        facts = forward_chain(
            build_facts(
                cv_mentions,
                posting_mentions,
                self.graph(),
                practice=cv.practice,
                names=cv.names,
            )
        )
        skills = explain(facts)
        decision = decide(skills)
        on_step("chance")
        experience = match_experience(cv, posting)
        probability = pass_probability(skills, experience)
        on_step("suggestions")
        suggestions = suggest(facts)
        warnings = [*cv.warnings, *posting.warnings, *experience_warnings(experience)]
        if any(skill.status == "unknown" for skill in skills):
            warnings.append(report_warning("unknown_requirement"))
        if not suggestions.optimal:
            warnings.append(report_warning("path_not_optimal"))
        report = MatchReport(
            session_id=session_id,
            verdict=decision.verdict,
            rules_used=decision.rules_used,
            skills=skills,
            other_phrases=list(facts.other_phrases),
            experience=experience,
            probability=probability,
            learning_suggestions=suggestions,
            warnings=unique_warnings(warnings),
        )
        documents = (document_key("cv", cv_source), document_key("posting", posting_source))
        return MatchResult(report=report, documents=documents)


def with_experience(report: MatchReport, match: bool) -> MatchReport:
    experience = Experience(
        match=match,
        source="user",
        required_years=report.experience.required_years,
        found_years=report.experience.found_years,
    )
    return report.model_copy(
        update={
            "experience": experience,
            "probability": pass_probability(report.skills, experience),
            "warnings": [
                warning for warning in report.warnings if warning.code != "experience_unclear"
            ],
        }
    )


@cache
def default_pipeline() -> Pipeline:
    return Pipeline(
        read_cv=extract_cv,
        read_posting=extract_posting,
        normalise=normalise,
        graph=load_graph,
    )


def warm_up() -> None:
    load_models()
    shared_index()
    load_graph()
