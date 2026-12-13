from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

Verdict = Literal["qualified", "not_qualified", "undetermined"]
SkillStatus = Literal["matched", "missing", "uncertain", "unknown"]
SkillSource = Literal["cv", "posting", "derived", "user"]
ExperienceSource = Literal["extracted", "user", "unknown"]
RuleId = Literal["R1", "R2", "R3", "R4", "R5"]
Algorithm = Literal["astar", "ucs", "bfs", "greedy"]
WarningCode = Literal[
    "scanned_pdf",
    "few_skills_found",
    "low_ocr_confidence",
    "unknown_requirement",
    "experience_unclear",
    "path_not_optimal",
]

Chance = Annotated[float, Field(ge=0, le=1)]
NonNegative = Annotated[float, Field(ge=0)]
Positive = Annotated[float, Field(gt=0)]
Count = Annotated[int, Field(ge=0)]
Text = Annotated[str, Field(min_length=1)]
SkillId = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]


class Contract(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
        extra="forbid",
    )


class TraceStep(Contract):
    step: Text
    rule: RuleId


class SkillResult(Contract):
    id: SkillId
    name: Text
    status: SkillStatus
    source: SkillSource
    must_have: bool
    confidence: Chance | None
    requirement_confidence: Chance
    explanation: Text
    trace: list[TraceStep]


class Experience(Contract):
    match: bool | None
    source: ExperienceSource
    required_years: NonNegative | None
    found_years: NonNegative | None


class Probability(Contract):
    pass_screening: Annotated[float, Field(ge=0, le=1, alias="pass")]
    must_have_all: Chance
    exp_match: Chance


class Question(Contract):
    skill_id: SkillId
    text: Text
    gain: NonNegative


class PathStep(Contract):
    skill_id: SkillId
    name: Text
    hours: Positive


class LearningPath(Contract):
    steps: list[PathStep]
    total_hours: NonNegative
    algorithm: Algorithm
    nodes_expanded: Count
    optimal: bool


class ReportWarning(Contract):
    code: WarningCode
    message: Text


class MatchReport(Contract):
    session_id: Text
    verdict: Verdict
    rules_used: list[RuleId]
    skills: list[SkillResult]
    experience: Experience
    probability: Probability
    question: Question | None
    learning_path: LearningPath
    warnings: list[ReportWarning]
