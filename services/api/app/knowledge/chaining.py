from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from app.knowledge.facts import JOB, USER, Belief, FactBase, Requirement
from app.knowledge.graph import SkillGraph
from app.normalise.normalise import UNKNOWN
from app.schemas import RuleId, SkillResult, SkillSource, TraceStep, Verdict

VERDICT_RULE: RuleId = "R3"


@dataclass(frozen=True)
class Support:
    skill_id: str
    via: str
    belief: Belief
    steps: tuple[TraceStep, ...]


@dataclass(frozen=True)
class Decision:
    verdict: Verdict
    rules_used: list[RuleId]


def step(text: str, rule: RuleId) -> TraceStep:
    return TraceStep(step=text, rule=rule)


def derivation(predicate: str, table: Mapping[str, Belief], skill_id: str) -> tuple[TraceStep, ...]:
    belief = table[skill_id]
    if belief.rule != "R1" or belief.premise is None:
        return ()
    premise = belief.premise
    return (
        *derivation(predicate, table, premise),
        step(
            f"{predicate}({USER}, {premise}) ∧ implies({premise}, {skill_id})"
            f" → {predicate}({USER}, {skill_id})",
            "R1",
        ),
    )


def root_of(table: Mapping[str, Belief], skill_id: str) -> str:
    belief = table[skill_id]
    if belief.rule == "R1" and belief.premise is not None:
        return root_of(table, belief.premise)
    return skill_id


def support(
    predicate: str, conclusion: str, table: Mapping[str, Belief], graph: SkillGraph, skill_id: str
) -> Support | None:
    options: list[Support] = []
    if skill_id in table:
        closing = (
            (step(f"{predicate}({USER}, {skill_id}) → {conclusion}({USER}, {skill_id})", "R2"),)
            if conclusion != predicate
            else ()
        )
        options.append(
            Support(
                skill_id,
                skill_id,
                table[skill_id],
                derivation(predicate, table, skill_id) + closing,
            )
        )
    for other in graph.substitutes(skill_id):
        if other in table:
            options.append(
                Support(
                    skill_id,
                    other,
                    table[other],
                    derivation(predicate, table, other)
                    + (
                        step(
                            f"{predicate}({USER}, {other}) ∧ equivalent({other}, {skill_id})"
                            f" → {conclusion}({USER}, {skill_id})",
                            "R2",
                        ),
                    ),
                )
            )
    if not options:
        return None
    return max(options, key=lambda option: (option.belief.confidence, option.via == skill_id))


def prove_covered(facts: FactBase, skill_id: str) -> Support | None:
    return support("has", "covered", facts.has, facts.graph, skill_id)


def prove_possible(facts: FactBase, skill_id: str) -> Support | None:
    return support("possible", "possible", facts.possible, facts.graph, skill_id)


def not_covered(skill_id: str) -> TraceStep:
    return step(
        f"¬has({USER}, {skill_id}) ∧ ¬∃t (has({USER}, t) ∧ equivalent(t, {skill_id}))"
        f" → ¬covered({USER}, {skill_id})",
        "R2",
    )


def relation(requirement: Requirement) -> str:
    return "mustHave" if requirement.must_have else "preferred"


def unmet(requirement: Requirement) -> str:
    skill_id = requirement.skill_id
    return (
        f"{relation(requirement)}({JOB}, {skill_id}) ∧ known({skill_id})"
        f" ∧ ¬covered({USER}, {skill_id})"
    )


def source_of(found: Support) -> SkillSource:
    if found.via == found.skill_id and found.belief.rule is None:
        return "cv"
    return "derived"


def percent(confidence: float) -> int:
    return round(confidence * 100)


def matched(facts: FactBase, requirement: Requirement, found: Support) -> SkillResult:
    name = requirement.name
    table = facts.has
    root = facts.graph.name(root_of(table, found.via))
    if found.via != requirement.skill_id:
        explanation = f"The {name} requirement is met because your CV mentions {root}."
    elif found.belief.rule is None:
        explanation = f"{name} is written in your CV."
    else:
        explanation = f"{name} counts as covered because your CV mentions {root}."
    return result(
        requirement,
        "matched",
        source_of(found),
        found.belief.confidence,
        list(found.steps),
        explanation,
    )


def uncertain(facts: FactBase, requirement: Requirement, maybe: Support | None) -> SkillResult:
    skill_id = requirement.skill_id
    name = requirement.name
    reasons = []
    if maybe is not None:
        reasons.append(f"possible({USER}, {skill_id})")
    if requirement.unsure:
        reasons.append(f"unsureReq({JOB}, {skill_id})")
    closing = step(
        f"{unmet(requirement)} ∧ {' ∧ '.join(reasons)} → uncertain({USER}, {JOB}, {skill_id})",
        "R6",
    )
    trace = [not_covered(skill_id), *(maybe.steps if maybe else ()), closing]
    if maybe is None:
        explanation = (
            f"The word {name} in the job image is unclear,"
            f" and {name} does not appear in your CV yet."
        )
        return result(requirement, "uncertain", "posting", 0.0, trace, explanation)
    sure = percent(maybe.belief.confidence)
    if maybe.via == skill_id and maybe.belief.rule is None:
        explanation = f"{name} was read in your CV, but the system is only {sure}% sure."
    else:
        root = facts.graph.name(root_of(facts.possible, maybe.via))
        explanation = (
            f"{name} may be covered because your CV mentions {root},"
            f" but the system is only {sure}% sure."
        )
    return result(
        requirement, "uncertain", source_of(maybe), maybe.belief.confidence, trace, explanation
    )


def practice_step(skill_id: str) -> TraceStep:
    return step(
        f"softSkill({skill_id}) ∧ hasExperience({USER}) → covered({USER}, {skill_id})", "R8"
    )


def shown_by_practice(facts: FactBase, requirement: Requirement) -> SkillResult:
    name = requirement.name
    explanation = (
        f"{name} counts as shown because your CV lists work or project experience"
        f" under {facts.practice}."
    )
    return result(
        requirement,
        "matched",
        "derived",
        facts.practice_confidence,
        [practice_step(requirement.skill_id)],
        explanation,
    )


def no_practice_step(skill_id: str) -> TraceStep:
    return step(
        f"softSkill({skill_id}) ∧ ¬hasExperience({USER}) ∧ ¬has({USER}, {skill_id})"
        f" → ¬covered({USER}, {skill_id})",
        "R8",
    )


def missing(requirement: Requirement, soft: bool = False) -> SkillResult:
    skill_id = requirement.skill_id
    name = requirement.name
    closing = step(
        f"{unmet(requirement)} ∧ ¬uncertain({USER}, {JOB}, {skill_id})"
        f" → missing({USER}, {JOB}, {skill_id})",
        "R4",
    )
    if soft:
        ask = "The job asks for" if requirement.must_have else "The job would like"
        explanation = (
            f"{ask} {name}. Add a job, internship or project to your CV"
            f" to show it, or write {name} in your skills."
        )
        return result(
            requirement,
            "missing",
            "posting",
            0.0,
            [no_practice_step(skill_id), closing],
            explanation,
        )
    if requirement.must_have:
        explanation = f"The job asks for {name}, but {name} does not appear in your CV yet."
    else:
        explanation = f"{name} is a plus for this job and does not appear in your CV yet."
    return result(
        requirement, "missing", "posting", 0.0, [not_covered(skill_id), closing], explanation
    )


def quoted(requirement: Requirement) -> str:
    return f'"{requirement.name}"'


def named_confidence(facts: FactBase, requirement: Requirement) -> float | None:
    if facts.known(requirement.skill_id):
        return None
    return facts.named_confidence(requirement.name)


def covered_by_name(facts: FactBase, requirement: Requirement) -> bool:
    confidence = named_confidence(facts, requirement)
    return confidence is not None and confidence >= facts.threshold


def matched_by_name(requirement: Requirement, confidence: float) -> SkillResult:
    term = quoted(requirement)
    closing = step(
        f"{relation(requirement)}({JOB}, {term}) ∧ ¬known({term}) ∧ named({USER}, {term})"
        f" → covered({USER}, {term})",
        "R9",
    )
    explanation = (
        f"{requirement.name} is written in your CV. It is not in the Jodoh Kerja skill list,"
        " so it is matched by name only."
    )
    return result(requirement, "matched", "cv", confidence, [closing], explanation)


def uncertain_by_name(requirement: Requirement, confidence: float) -> SkillResult:
    term = quoted(requirement)
    trace = [
        step(f"¬known({term}) ∧ mentioned({USER}, {term}) → possible({USER}, {term})", "R9"),
        step(
            f"{relation(requirement)}({JOB}, {term}) ∧ ¬covered({USER}, {term})"
            f" ∧ possible({USER}, {term}) → uncertain({USER}, {JOB}, {term})",
            "R6",
        ),
    ]
    explanation = (
        f"Your CV mentions {requirement.name}, but not in a skills list,"
        f" so the system is only {percent(confidence)}% sure."
    )
    return result(requirement, "uncertain", "cv", confidence, trace, explanation)


def unknown(requirement: Requirement) -> SkillResult:
    term = quoted(requirement)
    closing = step(
        f"{relation(requirement)}({JOB}, {term}) ∧ ¬known({term}) → unknown({JOB}, {term})", "R7"
    )
    explanation = (
        f"Jodoh Kerja does not know “{requirement.name}” yet, so it cannot check this requirement."
    )
    return result(requirement, "unknown", "posting", None, [closing], explanation)


def result(
    requirement: Requirement,
    status: str,
    source: SkillSource,
    confidence: float | None,
    trace: list[TraceStep],
    explanation: str,
) -> SkillResult:
    return SkillResult.model_validate(
        {
            "id": requirement.skill_id,
            "name": requirement.name,
            "status": status,
            "source": source,
            "must_have": requirement.must_have,
            "confidence": confidence,
            "requirement_confidence": requirement.requirement_confidence,
            "explanation": explanation,
            "trace": trace,
        }
    )


def explain_requirement(facts: FactBase, requirement: Requirement) -> SkillResult:
    if requirement.skill_id == UNKNOWN or not facts.known(requirement.skill_id):
        confidence = named_confidence(facts, requirement)
        if confidence is None:
            return unknown(requirement)
        if covered_by_name(facts, requirement):
            return matched_by_name(requirement, confidence)
        return uncertain_by_name(requirement, confidence)
    found = prove_covered(facts, requirement.skill_id)
    if found is not None:
        return matched(facts, requirement, found)
    soft = facts.graph.is_soft(requirement.skill_id)
    if covered_by_practice(facts, requirement.skill_id):
        return shown_by_practice(facts, requirement)
    maybe = prove_possible(facts, requirement.skill_id)
    if maybe is not None or requirement.unsure:
        return uncertain(facts, requirement, maybe)
    return missing(requirement, soft)


def explain(facts: FactBase) -> list[SkillResult]:
    return [explain_requirement(facts, requirement) for requirement in facts.requirements]


def covered_by_practice(facts: FactBase, skill_id: str) -> bool:
    return facts.graph.is_soft(skill_id) and facts.practice is not None


def qualifies(facts: FactBase) -> bool:
    return all(
        prove_covered(facts, requirement.skill_id) is not None
        or covered_by_practice(facts, requirement.skill_id)
        or covered_by_name(facts, requirement)
        for requirement in facts.requirements
        if requirement.must_have
    )


def decide(skill_results: Sequence[SkillResult]) -> Decision:
    must_haves = [skill for skill in skill_results if skill.must_have]
    statuses = {skill.status for skill in must_haves}
    if "missing" in statuses:
        verdict: Verdict = "not_qualified"
    elif statuses & {"uncertain", "unknown"}:
        verdict = "undetermined"
    else:
        verdict = "qualified"
    rules = {VERDICT_RULE} | {entry.rule for skill in must_haves for entry in skill.trace}
    return Decision(verdict=verdict, rules_used=sorted(rules))


def covers(graph: SkillGraph, owned: Collection[str], skill_id: str) -> bool:
    return skill_id in owned or any(other in owned for other in graph.substitutes(skill_id))


def learnable_from(graph: SkillGraph, owned: Collection[str], skill_id: str) -> bool:
    return all(covers(graph, owned, prereq) for prereq in graph[skill_id].prereq)


def learnable(facts: FactBase, skill_id: str) -> bool:
    return learnable_from(facts.graph, facts.has.keys(), skill_id)
