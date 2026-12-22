from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace

from app.knowledge.graph import SkillGraph
from app.normalise.normalise import UNKNOWN, SkillMention
from app.perception.config import load_settings
from app.schemas import RuleId

USER = "user"
JOB = "job"


@dataclass(frozen=True)
class Belief:
    confidence: float
    rule: RuleId | None = None
    premise: str | None = None


@dataclass(frozen=True)
class Requirement:
    skill_id: str
    name: str
    must_have: bool
    requirement_confidence: float
    unsure: bool


@dataclass(frozen=True)
class FactBase:
    graph: SkillGraph
    threshold: float
    has: Mapping[str, Belief]
    possible: Mapping[str, Belief]
    requirements: tuple[Requirement, ...]
    practice: str | None
    practice_confidence: float

    def known(self, skill_id: str) -> bool:
        return self.graph.knows(skill_id)


def stronger(current: Belief | None, candidate: Belief) -> bool:
    if current is None:
        return True
    if current.rule is None:
        return False
    return candidate.rule is None or candidate.confidence > current.confidence


def cv_beliefs(
    mentions: Sequence[SkillMention], graph: SkillGraph, threshold: float
) -> tuple[dict[str, Belief], dict[str, Belief]]:
    has: dict[str, Belief] = {}
    possible: dict[str, Belief] = {}
    for mention in mentions:
        if not graph.knows(mention.skill_id):
            continue
        table = has if mention.confidence >= threshold else possible
        current = table.get(mention.skill_id)
        if current is None or mention.confidence > current.confidence:
            table[mention.skill_id] = Belief(mention.confidence)
    return has, {key: value for key, value in possible.items() if key not in has}


def posting_requirements(
    mentions: Sequence[SkillMention], graph: SkillGraph, threshold: float
) -> tuple[Requirement, ...]:
    kept: dict[str, Requirement] = {}
    for mention in mentions:
        known = graph.knows(mention.skill_id)
        key = mention.skill_id if known else f"{UNKNOWN}:{mention.text.casefold()}"
        requirement = Requirement(
            skill_id=mention.skill_id if known else UNKNOWN,
            name=graph.name(mention.skill_id) if known else mention.text,
            must_have=mention.must_have,
            requirement_confidence=mention.ocr_confidence,
            unsure=mention.ocr_confidence < threshold,
        )
        if key in kept:
            first = kept[key]
            confidence = max(first.requirement_confidence, requirement.requirement_confidence)
            requirement = replace(
                first,
                must_have=first.must_have or requirement.must_have,
                requirement_confidence=confidence,
                unsure=confidence < threshold,
            )
        kept[key] = requirement
    return tuple(kept.values())


def build_facts(
    cv_mentions: Sequence[SkillMention],
    posting_mentions: Sequence[SkillMention],
    graph: SkillGraph,
    threshold: float | None = None,
    practice: str | None = None,
) -> FactBase:
    settings = load_settings()
    limit = settings.uncertain_threshold if threshold is None else threshold
    has, possible = cv_beliefs(cv_mentions, graph, limit)
    return FactBase(
        graph=graph,
        threshold=limit,
        has=has,
        possible=possible,
        requirements=posting_requirements(posting_mentions, graph, limit),
        practice=practice,
        practice_confidence=settings.soft_skill_confidence,
    )


def implied_beliefs(
    table: dict[str, Belief], graph: SkillGraph, blocked: Mapping[str, Belief]
) -> bool:
    changed = False
    for skill_id, belief in list(table.items()):
        if skill_id not in graph:
            continue
        for target in graph[skill_id].implies:
            if target in blocked:
                continue
            candidate = Belief(belief.confidence, "R1", skill_id)
            if stronger(table.get(target), candidate):
                table[target] = candidate
                changed = True
    return changed


def forward_chain(facts: FactBase) -> FactBase:
    has = dict(facts.has)
    possible = dict(facts.possible)
    while implied_beliefs(has, facts.graph, {}):
        pass
    possible = {key: value for key, value in possible.items() if key not in has}
    while implied_beliefs(possible, facts.graph, has):
        pass
    return replace(facts, has=has, possible=possible)
